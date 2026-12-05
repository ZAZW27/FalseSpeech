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
| 6 | `SpeechAntiSpoofingBenchmarks/XLSR-SLS` | ONNX Runtime (`xlsr-sls.onnx`, 1.36 GB) | ~1.8 GB | **Bad (High FP)** | Flagged 6/9 chunks of full real voice as fake (up to 99.9%) and false-flagged the real tail of mixed audio. Worse than W2V2-AASIST on organic voices. |
| 7 | `MelodyMachine/Deepfake-audio-detection-V2` | HF Transformers (`wav2vec2-base`) | ~400 MB | **Bad (High FN)** | Missed almost all fake chunks (only detected 2 fakes out of ~10 fake chunks); too weak for modern TTS/ElevenLabs. |
| 8 | `eliya/forensics_0.3B_xlsr_wild_deepfake_classifier` | PyTorch (`wav2vec2-xls-r-300m` + 24-layer AASIST, 5M+ wild samples) | ~1.8 GB | **Very Good (#2)** | Super accurate separation on mixed real/fake sessions (clean green on real speech, solid red block on fake speech). Decent on pure ElevenLabs at 3s chunks (natively trained on 5s windows). |
| 9 | `eliya/forensics_0.3B_base_deepfake_classifier` | PyTorch (`microsoft/wavlm-large` + 2x AASIST GAT 128/64 + 320-dim MLP) | ~1.8 GB | **Best (#1 Champion)** | Super accurate across all tests: 0% FP on full real (peak only 5.7%), 9/10 on full fake (86.3%), razor-clean step-function on half-fake/half-real (5/5 red -> 4/4 flat green), and ~50/50 (peak 86.4%) even on ElevenLabs Indonesian Professional Voice Clones (yellow badge). |

## Categorized Breakdown

### Good / Best
* **`eliya/forensics_0.3B_base_deepfake_classifier` (#1 Champion)**: Best overall model across all 9 tested candidates. Peak risk on real human speech is only 5.7% (0% false positives), razor-sharp step-function separation on mixed fake/real audio (86.4% red -> ~2% green), 9/10 on full fake, and still catches ~50% (peak 86.4%) on ElevenLabs Indonesian Professional Voice Clones (yellow check). Single ~300M model (~1.8 GB RAM).
* **`eliya/forensics_0.3B_xlsr_wild_deepfake_classifier` (#2 Runner-Up)**: Very clean separation between real and fake segments on mixed audio, tuned for noisy/compressed in-the-wild microphones (~1.8 GB RAM).
* **`SpeechAntiSpoofingBenchmarks/W2V2-AASIST` (ONNX) (Backup #1)**: ~90% clean on local fake + real samples, fast ONNX CPU inference, strong organic-voice confidence.
* **`nii-yamagishilab/wav2vec-large-anti-deepfake`**: Original baseline model on `main`. Stable on real speech with low false positives.

### Meh / Medium
* **`garystafford/wav2vec2-deepfake-voice-detector`**: Very strong at flagging ElevenLabs fakes, but over-flags organic human voices (high false positive rate).
* **Dual-Model (`garystafford` + `mms-300m`)**: Clean on real voices and catches ElevenLabs, but 2x CPU latency per chunk is too heavy for smooth real-time streaming.

### Bad
* **`nii-yamagishilab/mms-1b-anti-deepfake`**: Heavy (~4.2 GB RAM) and performed poorly on test samples compared to Wav2Vec2/XLS-R models.
* **`SpeechAntiSpoofingBenchmarks/XLSR-SLS` (ONNX)**: Severe false positives on organic/real voices (6/9 chunks flagged fake on full-real clip, plus false flags at the end of mixed clip).
* **`MelodyMachine/Deepfake-audio-detection-V2`**: Severe false negatives (only caught 2 fake chunks out of ~10 fake chunks).

### Potential (To Test Next)
* **`nii-yamagishilab/xls-r-2b-anti-deepfake`** - 2B params (~8 GB FP32 / ~4 GB FP16), 1.23% EER In-the-Wild (only viable if GPU or larger RAM is available).
