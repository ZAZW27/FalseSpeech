import asyncio
import itertools
import logging
from typing import Optional, Tuple
import numpy as np
import torch

logger = logging.getLogger(__name__)

_model = None
_feature_extractor = None
_device = None
_backend_kind = "hf"  # "onnx" (W2V2-AASIST) | "hf" (transformers) | "legacy" (nii-yamagishilab)
_real_idx = 1
_fake_idx = 0
_onnx_input_name = None

# Optional secondary model for Dual-Model Ensemble
_secondary_entry = None
_primary_weight = 0.45

W2V2_AASIST_WIN_SAMPLES = 64600  # 4.0375s at 16 kHz (Tak et al. SSL Anti-Spoofing CM)
FORENSICS_WIN_SAMPLES = 80000    # 5.0s at 16 kHz (Eliya Forensics XLS-R + AASIST)

# RF-10.1: Tier-based AI Inference Priority Queue
# Lower integer = higher priority: Pro Max & Lifetime (0) > Pro (1) > Free (2)
TIER_PRIORITY = {
    "lifetime": 0,
    "pro_max": 0,
    "pro": 1,
    "free": 2,
}

_queue: Optional[asyncio.PriorityQueue] = None
_worker_task: Optional[asyncio.Task] = None
_seq = itertools.count()


def get_tier_priority(tier: str) -> int:
    return TIER_PRIORITY.get((tier or "free").lower(), 2)


def _resolve_label_indices(id2label: dict) -> Tuple[int, int]:
    """Determines (real_idx, fake_idx) dynamically from HuggingFace model config.id2label."""
    real_idx, fake_idx = None, None
    for raw_k, raw_v in (id2label or {}).items():
        idx = int(raw_k)
        label = str(raw_v).strip().lower()
        if any(tok in label for tok in ("fake", "spoof", "ai", "synth", "deepfake", "generated")):
            fake_idx = idx
        elif any(tok in label for tok in ("real", "bona", "human", "genuine", "authentic")):
            real_idx = idx
    if real_idx is not None and fake_idx is not None:
        return real_idx, fake_idx
    if fake_idx is not None:
        return (1 - fake_idx), fake_idx
    if real_idx is not None:
        return real_idx, (1 - real_idx)
    return 0, 1


def _pad_or_window_64600(audio_1d: np.ndarray) -> list:
    """Pads short clips by tiling (standard AASIST CM preprocessing) or slices long clips into 64,600-sample windows."""
    n = int(audio_1d.shape[0])
    if n == 0:
        return [np.zeros((1, W2V2_AASIST_WIN_SAMPLES), dtype=np.float32)]
    if n <= W2V2_AASIST_WIN_SAMPLES:
        reps = (W2V2_AASIST_WIN_SAMPLES // n) + 1
        padded = np.tile(audio_1d, reps)[:W2V2_AASIST_WIN_SAMPLES]
        return [padded.astype(np.float32)[np.newaxis, :]]

    windows = []
    step = W2V2_AASIST_WIN_SAMPLES
    for start in range(0, n, step):
        seg = audio_1d[start:start + W2V2_AASIST_WIN_SAMPLES]
        if seg.shape[0] < W2V2_AASIST_WIN_SAMPLES:
            # Skip tiny trailing sliver (< 0.5s) if we already have at least one full window
            if windows and seg.shape[0] < 8000:
                break
            reps = (W2V2_AASIST_WIN_SAMPLES // max(1, seg.shape[0])) + 1
            seg = np.tile(seg, reps)[:W2V2_AASIST_WIN_SAMPLES]
        windows.append(seg.astype(np.float32)[np.newaxis, :])
    return windows


def _load_single_model(model_id: str, target_device: torch.device) -> dict:
    """Loads Forensics XLS-R+AASIST, ONNX CM, legacy nii-yamagishilab, or standard HF transformers classifier."""
    logger.info(f"Loading AntiDeepfake CM model: {model_id} on {target_device}")

    low_id = model_id.lower()
    if "forensics_0.3b_xlsr" in low_id or "forensics_0.3b_base" in low_id:
        from huggingface_hub import hf_hub_download
        from safetensors.torch import load_file

        if "forensics_0.3b_base" in low_id:
            from app.models.forensics_wavlm_model import DeepfakeDetector
            ckpt_name = "checkpoint_epoch_5.safetensors"
        else:
            from app.models.forensics_model import DeepfakeDetector
            ckpt_name = "checkpoint_epoch_4.safetensors"

        hf_hub_download(model_id, "config.json")
        st_path = hf_hub_download(model_id, ckpt_name)
        model = DeepfakeDetector().to(target_device).eval()
        state = load_file(st_path)
        model.load_state_dict(state, strict=False)
        logger.info(f"Forensics ({model_id}) loaded on {target_device} from {st_path}")
        return {
            "model_id": model_id,
            "kind": "forensics",
            "model": model,
            "feature_extractor": None,
            "onnx_input_name": None,
            "real_idx": 1,
            "fake_idx": 0,
        }

    if "w2v2-aasist" in low_id or "xlsr-sls" in low_id or low_id.endswith(".onnx"):
        import onnxruntime as ort
        from huggingface_hub import hf_hub_download

        if low_id.endswith(".onnx"):
            onnx_path = model_id
        elif "xlsr-sls" in low_id:
            onnx_path = hf_hub_download(repo_id=model_id, filename="xlsr-sls.onnx")
        else:
            onnx_path = hf_hub_download(repo_id=model_id, filename="w2v2-aasist.onnx")
        avail = ort.get_available_providers()
        providers = (
            ["CUDAExecutionProvider", "CPUExecutionProvider"]
            if target_device.type == "cuda" and "CUDAExecutionProvider" in avail
            else ["CPUExecutionProvider"]
        )
        sess_opts = ort.SessionOptions()
        sess_opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        session = ort.InferenceSession(onnx_path, sess_options=sess_opts, providers=providers)
        input_name = session.get_inputs()[0].name
        logger.info(
            f"ONNX CM model ({model_id}) loaded: input={input_name} shape={session.get_inputs()[0].shape} "
            f"providers={session.get_providers()}"
        )
        # SpeechAntiSpoofingBenchmarks ONNX CM output: index 0 = spoof (fake), index 1 = bonafide (real)
        return {
            "model_id": model_id,
            "kind": "onnx",
            "model": session,
            "feature_extractor": None,
            "onnx_input_name": input_name,
            "real_idx": 1,
            "fake_idx": 0,
        }

    if model_id.startswith("nii-yamagishilab/"):
        from app.models.detector import detectorDeepfake, resolve_arch_from_model_id

        arch = resolve_arch_from_model_id(model_id)
        model = detectorDeepfake.from_pretrained(model_id, device=str(target_device), arch=arch)
        model.to(target_device)
        model.eval()
        return {
            "model_id": model_id,
            "kind": "legacy",
            "model": model,
            "feature_extractor": None,
            "onnx_input_name": None,
            "real_idx": 1,
            "fake_idx": 0,
        }

    from transformers import AutoFeatureExtractor, AutoModelForAudioClassification

    feature_extractor = AutoFeatureExtractor.from_pretrained(model_id)
    model = AutoModelForAudioClassification.from_pretrained(model_id)
    model.to(target_device)
    model.eval()
    real_idx, fake_idx = _resolve_label_indices(getattr(model.config, "id2label", {}))
    logger.info(
        f"HF id2label={getattr(model.config, 'id2label', {})} -> "
        f"real_idx={real_idx}, fake_idx={fake_idx}"
    )
    return {
        "model_id": model_id,
        "kind": "hf",
        "model": model,
        "feature_extractor": feature_extractor,
        "onnx_input_name": None,
        "real_idx": real_idx,
        "fake_idx": fake_idx,
    }


def loading_model(
    model_id: str,
    device_pref: str = "auto",
    secondary_model_id: Optional[str] = None,
    primary_weight: float = 0.45,
):
    global _model, _feature_extractor, _device, _backend_kind, _real_idx, _fake_idx
    global _onnx_input_name, _secondary_entry, _primary_weight

    if device_pref == "auto":
        _device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    else:
        _device = torch.device(device_pref)

    primary = _load_single_model(model_id, _device)
    _model = primary["model"]
    _feature_extractor = primary["feature_extractor"]
    _backend_kind = primary["kind"]
    _real_idx = primary["real_idx"]
    _fake_idx = primary["fake_idx"]
    _onnx_input_name = primary["onnx_input_name"]

    _primary_weight = max(0.0, min(1.0, float(primary_weight)))
    sec_id = (secondary_model_id or "").strip()
    if sec_id and sec_id != model_id:
        _secondary_entry = _load_single_model(sec_id, _device)
        logger.info(
            f"Dual-Model Ensemble ACTIVE: primary={model_id} (w={_primary_weight:.2f}) + "
            f"secondary={sec_id} (w={1.0 - _primary_weight:.2f})"
        )
    else:
        _secondary_entry = None
        logger.info(f"Single CM model loaded ({_backend_kind}) on {_device}")

    return _model, _device


def get_model():
    return _model, _device


def is_loaded() -> bool:
    return _model is not None


def _run_entry(entry: dict, wav_tensor) -> Tuple[float, float]:
    if entry["kind"] == "forensics":
        wav_1d = wav_tensor.detach().cpu().reshape(-1).float()
        if wav_1d.numel() == 0:
            wav_1d = torch.zeros(FORENSICS_WIN_SAMPLES, dtype=torch.float32)
        wav_1d = wav_1d / (wav_1d.abs().max() + 1e-8)
        n = int(wav_1d.shape[0])
        windows = []
        if n <= FORENSICS_WIN_SAMPLES:
            reps = (FORENSICS_WIN_SAMPLES + n - 1) // n
            windows.append(wav_1d.repeat(reps)[:FORENSICS_WIN_SAMPLES])
        else:
            for start in range(0, n, FORENSICS_WIN_SAMPLES):
                seg = wav_1d[start:start + FORENSICS_WIN_SAMPLES]
                if seg.shape[0] < FORENSICS_WIN_SAMPLES:
                    if windows and seg.shape[0] < 8000:
                        break
                    reps = (FORENSICS_WIN_SAMPLES + seg.shape[0] - 1) // seg.shape[0]
                    seg = seg.repeat(reps)[:FORENSICS_WIN_SAMPLES]
                windows.append(seg)
        batch = torch.stack(windows, dim=0).to(_device)
        logits = entry["model"](batch).float()
        bonafide = float(torch.sigmoid(logits.mean()).item())
        fake = 1.0 - bonafide
        return bonafide, fake

    if entry["kind"] == "onnx":
        audio_np = wav_tensor.detach().cpu().numpy().reshape(-1).astype(np.float32)
        windows = _pad_or_window_64600(audio_np)
        logits_list = []
        input_name = entry["onnx_input_name"]
        session = entry["model"]
        for win in windows:
            out = session.run(None, {input_name: win})[0]
            logits_list.append(out[0])
        mean_logits = np.mean(logits_list, axis=0)
        # Numerically stable softmax
        shifted = mean_logits - np.max(mean_logits)
        exps = np.exp(shifted)
        probs = exps / np.sum(exps)
        ril_prob = float(probs[entry["real_idx"]])
        fek_prob = float(probs[entry["fake_idx"]])
        return ril_prob, fek_prob

    if entry["kind"] == "legacy":
        logits = entry["model"](wav_tensor)
    else:
        audio_np = wav_tensor.squeeze(0).detach().cpu().numpy()
        inputs = entry["feature_extractor"](
            audio_np,
            sampling_rate=16000,
            return_tensors="pt",
            padding=True,
        )
        inputs = {k: v.to(_device) for k, v in inputs.items()}
        logits = entry["model"](**inputs).logits

    probs = torch.nn.functional.softmax(logits, dim=-1)
    ril_prob = float(probs[0][entry["real_idx"]].item())
    fek_prob = float(probs[0][entry["fake_idx"]].item())
    return ril_prob, fek_prob


def inferencing(wav_tensor) -> Tuple[float, float]:
    if _model is None:
        raise RuntimeError("Model ga ada woi")

    primary_entry = {
        "kind": _backend_kind,
        "model": _model,
        "feature_extractor": _feature_extractor,
        "onnx_input_name": _onnx_input_name,
        "real_idx": _real_idx,
        "fake_idx": _fake_idx,
    }

    with torch.no_grad():
        ril_1, fek_1 = _run_entry(primary_entry, wav_tensor)
        if _secondary_entry is None:
            return ril_1, fek_1

        ril_2, fek_2 = _run_entry(_secondary_entry, wav_tensor)
        fek_prob = (_primary_weight * fek_1) + ((1.0 - _primary_weight) * fek_2)
        ril_prob = 1.0 - fek_prob
        logger.info(
            f"Ensemble votes -> primary_fake={fek_1:.3f}, secondary_fake={fek_2:.3f} "
            f"=> combined_fake={fek_prob:.3f}, combined_real={ril_prob:.3f}"
        )
        return ril_prob, fek_prob


async def _priority_worker() -> None:
    assert _queue is not None
    logger.info("AI Priority Queue worker started (Pro Max/Lifetime > Pro > Free)")
    while True:
        priority, _seq_id, wav_tensor, future = await _queue.get()
        try:
            if not future.cancelled():
                result = await asyncio.to_thread(inferencing, wav_tensor)
                if not future.cancelled():
                    future.set_result(result)
        except Exception as exc:
            if not future.cancelled():
                future.set_exception(exc)
        finally:
            _queue.task_done()


def start_priority_worker() -> None:
    global _queue, _worker_task
    if _queue is None:
        _queue = asyncio.PriorityQueue()
    if _worker_task is None or _worker_task.done():
        _worker_task = asyncio.create_task(_priority_worker())


async def stop_priority_worker() -> None:
    global _worker_task
    if _worker_task and not _worker_task.done():
        _worker_task.cancel()
        try:
            await _worker_task
        except asyncio.CancelledError:
            pass
    _worker_task = None


async def enqueue_inference(wav_tensor, tier: str = "free") -> Tuple[float, float]:
    """Enqueues an audio tensor into the tier-prioritized AI inference queue."""
    start_priority_worker()
    assert _queue is not None

    loop = asyncio.get_running_loop()
    future: asyncio.Future = loop.create_future()
    priority = get_tier_priority(tier)
    await _queue.put((priority, next(_seq), wav_tensor, future))
    return await future
