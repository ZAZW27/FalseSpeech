import torch
from huggingface_hub import PyTorchModelHubMixin
from fairseq.models.wav2vec import Wav2Vec2Model, Wav2Vec2Config


_ARCH_SPECS = {
    "w2v_small": dict(encoder_layers=12, encoder_embed_dim=768, encoder_ffn_embed_dim=3072, encoder_attention_heads=12, final_dim=256),
    "w2v_large": dict(encoder_layers=24, encoder_embed_dim=1024, encoder_ffn_embed_dim=4096, encoder_attention_heads=16, final_dim=768),
    "mms_300m": dict(encoder_layers=24, encoder_embed_dim=1024, encoder_ffn_embed_dim=4096, encoder_attention_heads=16, final_dim=768),
    "mms_1b": dict(encoder_layers=48, encoder_embed_dim=1280, encoder_ffn_embed_dim=5120, encoder_attention_heads=16, final_dim=1024),
    "xlsr_1b": dict(encoder_layers=48, encoder_embed_dim=1280, encoder_ffn_embed_dim=5120, encoder_attention_heads=16, final_dim=1024),
    "xlsr_2b": dict(encoder_layers=48, encoder_embed_dim=1920, encoder_ffn_embed_dim=7680, encoder_attention_heads=16, final_dim=1024),
}


def resolve_arch_from_model_id(model_id: str) -> str:
    low = (model_id or "").lower()
    if "xls-r-2b" in low or "xlsr-2b" in low or "xlsr_2b" in low:
        return "xlsr_2b"
    if "xls-r-1b" in low or "xlsr-1b" in low or "xlsr_1b" in low:
        return "xlsr_1b"
    if "mms-1b" in low or "mms_1b" in low:
        return "mms_1b"
    if "mms-300m" in low or "mms_300m" in low:
        return "mms_300m"
    if "small" in low:
        return "w2v_small"
    return "w2v_large"


class SSLModel(torch.nn.Module):
    def __init__(self, arch: str = "w2v_large"):
        super().__init__()
        spec = _ARCH_SPECS.get(arch, _ARCH_SPECS["w2v_large"])
        cfg = Wav2Vec2Config(
            quantize_targets=True,
            extractor_mode="layer_norm",
            layer_norm_first=True,
            final_dim=spec["final_dim"],
            latent_temp=(2.0, 0.1, 0.999995),
            encoder_layerdrop=0.0,
            dropout_input=0.0,
            dropout_features=0.0,
            dropout=0.0,
            attention_dropout=0.0,
            conv_bias=True,
            encoder_layers=spec["encoder_layers"],
            encoder_embed_dim=spec["encoder_embed_dim"],
            encoder_ffn_embed_dim=spec["encoder_ffn_embed_dim"],
            encoder_attention_heads=spec["encoder_attention_heads"],
            feature_grad_mult=1.0,
        )
        self.model = Wav2Vec2Model(cfg)

    def extract_feature(self, input_data, device):
        if input_data.ndim == 3:
            input_data = input_data[:, :, 0]
        with torch.no_grad():
            features = self.model(input_data.to(device), mask=False, features_only=True)["x"]
        return features


class detectorDeepfake(torch.nn.Module, PyTorchModelHubMixin):
    def __init__(self, device="cpu", arch: str = "w2v_large"):
        super().__init__()
        spec = _ARCH_SPECS.get(arch, _ARCH_SPECS["w2v_large"])
        self.device = device
        self.arch = arch
        self.ssl_orig_output_dim = spec["encoder_embed_dim"]
        self.num_classes = 2
        self.m_ssl = SSLModel(arch=arch)
        self.adap_pool_1d = torch.nn.AdaptiveAvgPool1d(output_size=1)
        self.proj_fc = torch.nn.Linear(
            in_features=self.ssl_orig_output_dim,
            out_features=self.num_classes,
        )

    def forward(self, wav):
        emb = self.m_ssl.extract_feature(wav, self.device)
        emb = emb.transpose(1, 2)
        pooled_emb = self.adap_pool_1d(emb)
        pooled_emb = pooled_emb.squeeze(-1)
        logits = self.proj_fc(pooled_emb)
        return logits
