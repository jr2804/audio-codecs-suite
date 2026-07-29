# AMR (Adaptive Multi-Rate)

## Overview

AMR is a patented speech codec developed by 3GPP, standardized in 1999 as part of the GSM/UMTS specification. It was the first codec to achieve widespread cellular deployment (3G networks, later 4G VoLTE) combining multiple bitrates in a single codec with seamless switching based on channel conditions.

## Standardization

| Field | Value |
|-------|-------|
| **Standard** | 3GPP TS 26.104 |
| **Release** | Rel-4 (1999), maintained through Rel-17 |
| **SDO** | 3GPP (3rd Generation Partnership Project) |
| **Reference** | <https://www.3gpp.org/ftp/Specs/archive/26_series/26.104/> |

The reference implementation is the floating-point ANSI-C source code published by 3GPP for evaluation purposes.

## Technical characteristics

| Property | Value |
|----------|-------|
| **Type** | ACELP (Algebraic Code-Excited Linear Prediction) |
| **Sample rate** | 8 kHz (narrowband) |
| **Frame size** | 20 ms |
| **Bitrates** | 4.75, 5.15, 5.90, 6.70, 7.40, 7.95, 10.2, 12.2 kbps |
| **Mode switching** | Per-frame, adaptive |
| **Complexity** | ~25 MOPS (baseline) |

## Purpose and deployment

AMR replaced earlier GSM codecs (EFR, HR) and became the dominant speech codec in 3G mobile networks. It is also used in:

- 3G circuit-switched voice
- 4G VoLTE (as fallback)
- Conversational IVR and voice messaging
- Various IoT devices requiring low-bitrate voice

## In this toolkit

### CLI

```bash
audio-codecs setup amr
audio-codecs encode input.wav amr --bitrate 12.2
audio-codecs decode input.amr amr --output output.wav
```

### Python API

```python
from audio_codecs_suite import AMRCodec, AMREncodeOptions, AMRDecodeOptions

codec = AMRCodec()

# Encode at 12.2 kbps (default for highest quality)
result = codec.encode("input.wav", AMREncodeOptions(bitrate=12.2))

# Decode back to WAV (PCM 16-bit, 8 kHz)
decoded = codec.decode(result.encoded_path, opts=AMRDecodeOptions())
```

### Options

| Option | Type | Description |
|--------|------|-------------|
| `bitrate` | `float` | Target bitrate in kbps. Options: 4.75, 5.15, 5.90, 6.70, 7.40, 7.95, 10.2, 12.2 |
| `dtx` | `bool` | Discontinuous Transmission — silence suppression |

### File formats

- **Input**: WAV (any sample rate, any channels — auto-resampled)
- **Output (encoded)**: AMR bitstream (no header, raw frames)
- **Decoded output**: WAV at 8 kHz, 16-bit PCM

## License

The AMR reference implementation is provided by 3GPP for evaluation purposes. The codec is protected by patents; commercial use may require licensing from the patent holders. See [3GPP IP Rights](https://www.3gpp.org/licenses) for details.
