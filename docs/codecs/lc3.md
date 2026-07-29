# LC3 — Low Complexity Communications Codec

## Overview

LC3 (Low Complexity Communications Codec) is a royalty-free audio codec developed jointly by the Bluetooth SIG and ETSI, specified in ETSI TS 103 634. Designed as the successor to SBC for Bluetooth LE Audio, LC3 delivers significantly better audio quality at the same bitrate — or equivalent quality at half the bitrate. It supports a wide range of sample rates (8–48 kHz), frame durations (7.5 and 10 ms), and bitrates, making it suitable for both speech and music over wireless links.

## Standardization

| Field | Value |
|-------|-------|
| **Standard** | ETSI TS 103 634 (2020) |
| **Release** | 2020, maintained |
| **SDO** | Bluetooth SIG + ETSI |
| **Reference** | <https://github.com/google/liblc3> |

The reference implementation used in this toolkit is Google's [liblc3](https://github.com/google/liblc3), providing the `elc3` encoder and `dlc3` decoder.

## Technical characteristics

| Property | Value |
|----------|-------|
| **Type** | Transform coding (MDCT-based) |
| **Sample rates** | 8, 16, 32, 48 kHz |
| **Frame size** | 7.5 ms, 10 ms |
| **Bitrates** | 16–320 kbps (configurable) |
| **Channels** | 1–2 (per Bluetooth LE Audio spec) |
| **Complexity** | Low (designed for BLE power budgets) |

## Purpose and deployment

LC3 is used in:

- Bluetooth LE Audio (Auracast, hearing aids, earbuds)
- Replacing SBC in all new Bluetooth audio products
- Low-power wireless audio streaming
- Real-time speech and music communication

LC3 is mandatory for Bluetooth LE Audio and is expected to become the most widely deployed Bluetooth audio codec.

## In this toolkit

### CLI

```bash
audio-codecs setup lc3
audio-codecs encode input.wav lc3 --bitrate 64
audio-codecs decode input.lc3 lc3 --output output.wav
```

### Python API

```python
from audio_codecs_suite import LC3Codec, LC3EncodeOptions, LC3DecodeOptions

codec = LC3Codec()

# Encode at 64 kbps (typical LE Audio music)
result = codec.encode("input.wav", LC3EncodeOptions(bitrate=64.0))

# Encode at 32 kbps (speech-optimized)
result = codec.encode("input.wav", LC3EncodeOptions(bitrate=32.0))

decoded = codec.decode(result.encoded_path, opts=LC3DecodeOptions())
```

### Options

| Option | Type | Description |
|--------|------|-------------|
| `bitrate` | `float` | Target bitrate in kbps. Options: 16, 32, 64, 96, 128, 192, 256, 320 |

### File formats

- **Input**: WAV (8/16/32/48 kHz, 1–2 channels)
- **Output (encoded)**: LC3 bitstream (`.lc3`)
- **Decoded output**: WAV (sample rate and channels preserved from input)

## License

LC3 is royalty-free for conforming implementations per the Bluetooth SIG licensing terms. The Google liblc3 reference implementation is released under the Apache 2.0 license.
