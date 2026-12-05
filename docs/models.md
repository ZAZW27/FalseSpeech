# Tested & Candidate Anti-Deepfake Models (`dev`)

Brief tracking log of voice deepfake countermeasure (CM) models tested on False Speech (local samples + ElevenLabs + organic human voice).

## Summary Table

| # | Model ID | Type / Runtime | Est. RAM | Status | Notes |
|---|---|---|---|---|---|
| 1 | `nii-yamagishilab/wav2vec-large-anti-deepfake` | PyTorch / fairseq (300M) | ~1.5 GB | **Good** (Baseline on `main`) | Reliable on organic/real voices and balanced overall, though misses some newer ElevenLabs clips. |
| 2 | `garystafford/wav2vec2-deepfake-voice-detector` | HF Transformers (XLS-R 300M) | ~1.5 GB | **Meh / Medium** | Very good at detecting ElevenLabs / modern TTS fakes, but bad on organic/real voices (high false positives up to ~95%). |
| 3 | Dual-Model Ensemble (`garystafford` + `nii-yamagishilab/mms-300m-anti-deepfake`, `0.45/0.55`) | HF + fairseq (600M total) | ~3.5-4.5 GB | **Medium (Bottlenecked)** | Fixed false positives on organic voices and caught ElevenLabs well, but caused noticeable CPU bottleneck running two 300M models sequentially. |
| 4 | `nii-yamagishilab/mms-1b-anti-deepfake` | PyTorch / fairseq (1B) | ~4.2 GB | **Bad** | Poor accuracy on our test clips despite 1B size. MMS backbone is ASR-oriented rather than vocoder/CM-focused. |
| 5 | `SpeechAntiSpoofingBenchmarks/W2V2-AASIST` | ONNX Runtime (`w2v2-aasist.onnx`, 1.26 GB) | ~1.8 GB | **Good (Backup #1)** | ~90% clean on local fake & real datasets, confident and accurate on organic voices, fast on CPU. Around 50/50 (leaning fake) on ElevenLabs. |
| 6 | `SpeechAntiSpoofingBenchmarks/XLSR-SLS` | ONNX Runtime (`xlsr-sls.onnx`, 1.36 GB) | ~1.8 GB | **Potential (Active on `dev`)** | ACM MM 2024 successor to W2V2-AASIST using 24-layer Sensitive Layer Selection (7.46% EER In-the-Wild). Ready to test. |

## Categorized Breakdown

### Good
* **`nii-yamagishilab/wav2vec-large-anti-deepfake`**: Original baseline model on `main`. Stable on real speech with low false positives.
* **`SpeechAntiSpoofingBenchmarks/W2V2-AASIST` (ONNX)**: Best balance tested so far (~90% clean on local fake + real samples, fast ONNX CPU inference, strong organic-voice confidence). Held as primary fallback if newer models do not beat it.

### Meh / Medium
* **`garystafford/wav2vec2-deepfake-voice-detector`**: Very strong at flagging ElevenLabs fakes, but over-flags organic human voices (high false positive rate).
* **Dual-Model (`garystafford` + `mms-300m`)**: Clean on real voices and catches ElevenLabs, but 2x CPU latency per chunk is too heavy for smooth real-time streaming.

### Bad
* **`nii-yamagishilab/mms-1b-anti-deepfake`**: Heavy (~4.2 GB RAM) and performed poorly on test samples compared to Wav2Vec2/XLS-R models.

### Potential (To Test Next)
* **`SpeechAntiSpoofingBenchmarks/XLSR-SLS` (ONNX)** - Currently configured on `dev`.
* **`nii-yamagishilab/xls-r-2b-anti-deepfake`** - 2B params (~8 GB FP32 / ~4 GB FP16), 1.23% EER In-the-Wild (only viable if GPU or larger RAM is available).
* **`eliya/forensics_0.3B_xlsr_wild_deepfake_classifier`** - XLS-R 300M classifier tuned for in-the-wild deepfakes.
* **`MelodyMachine/Deepfake-audio-detection-V2`** - Lightweight `wav2vec2-base` (~400 MB RAM), very fast on CPU.
