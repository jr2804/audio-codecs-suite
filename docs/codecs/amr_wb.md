# AMR-WB (Adaptive Multi-Rate Wideband)

## Overview

AMR-WB is the wideband evolution of AMR, standardized by 3GPP in 2001. It doubles the sample rate to 16 kHz, providing significantly improved voice quality over narrowband codecs. The "wideband" designation refers to the 50–7000 Hz audio bandwidth (vs. 300–3400 Hz in narrowband AMR), giving much greater clarity and naturalness.

## Standardization

| Field | Value |
|-------|-------|
| **Standard** | 3GPP TS 26.204 |
| **Release** | Rel-5 (2002), maintained through Rel-17 |
| **SDO** | 3GPP (3rd Generation Partnership Project) |
| **Reference** | <https://www.3gpp.org/ftp/Specs/archive/26_series/26.204/> |

## Technical characteristics

| Property | Value |
|----------|-------|
| **Type** | ACELP (Algebraic Code-Excited Linear Prediction) |
| **Sample rate** | 16 kHz (wideband) |
| **Frame size** | 20 ms |
| **Bitrates** | 6.6, 8.85, 12.65, 14.25, 15.85, 18.25, 19.85, 23.05, 23.85 kbps |
| **Mode switching** | Per-frame, adaptive |
| **Complexity** | ~30 MOPS |

## Purpose and deployment

AMR-WB was deployed in:

- UMTS (3G) networks as the wideband voice option
- 4G VoLTE (primary in many networks before EVS)
- VoIP services requiring better quality than AMR
- Hearing aid compatibility (better bandwidth for assisted listening)

It remains widely deployed as the default wideband codec in 4G networks.

## Relationship to AMR

Despite the similar name, AMR and AMR-WB are **completely separate codecs** with different standards, different reference implementations, and different bitstreams. They cannot inter-operate. The naming follows cellular convention: AMR is narrowband (8 kHz), AMR-WB is wideband (16 kHz).

## In this toolkit

### CLI

```bash
audio-codecs setup amr-wb
audio-codecs encode input.wav amr-wb --bitrate 12.65
audio-codecs decode input.awb amr-wb --output output.wav
```

### Python API

```python
from audio_codecs_suite import AMRWBCodec, AMRWBEncodeOptions, AMRWBDecodeOptions

codec = AMRWBCodec()
result = codec.encode("input.wav", AMRWBEncodeOptions(bitrate=12.65))
decoded = codec.decode(result.encoded_path, opts=AMRWBDecodeOptions())
```

### Options

| Option | Type | Description |
|--------|------|-------------|
| `bitrate` | `float` | Target bitrate in kbps. Options: 6.6, 8.85, 12.65, 14.25, 15.85, 18.25, 19.85, 23.05, 23.85 |
| `dtx` | `bool` | Discontinuous Transmission — silence suppression |

### File formats

- **Input**: WAV (any sample rate, auto-resampled to 16 kHz)
- **Output (encoded)**: AMR-WB bitstream (no header)
- **Decoded output**: WAV at 16 kHz, 16-bit PCM

## License

Same as AMR — 3GPP provides the reference implementation for evaluation purposes only. Patent licensing may be required for commercial deployment.
