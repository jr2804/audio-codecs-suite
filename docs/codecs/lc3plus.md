# LC3plus

## Overview

LC3plus (Low Complexity Communication Codec Plus) is the audio codec standardized by ETSI in 2020 as TS 103 634. It was designed as the mandatory codec for Bluetooth LE Audio, providing better quality than the legacy SBC codec at lower bitrates. LC3plus also serves inVoIP, music transmission, and broadcast applications. Its name reflects heritage from the LC3 codec used in Bluetooth Classic, with an extended feature set (+).

## Standardization

| Field | Value |
|-------|-------|
| **Standard** | ETSI TS 103 634 (2020) |
| **Release** | v1.1.1 (2020), v1.2 (2022) |
| **SDO** | ETSI (European Telecommunications Standards Institute) |
| **Reference** | <https://github.com/arkq/LC3plus> |

The reference implementation on GitHub (arkq/LC3plus) provides the floating-point variant used in this toolkit.

## Technical characteristics

| Property | Value |
|----------|-------|
| **Type** | MDCT-based transform codec (with LC-like core for low complexity) |
| **Sample rates** | 8, 16, 24, 32, 44.1, 48, 96 kHz |
| **Frame sizes** | 1.25 ms, 2.5 ms, 5 ms, 7.5 ms, 10 ms |
| **Bitrates** | 16–512 kbps (codec native) |
| **Bandwidth modes** | Narrowband, Wideband, Super-Wideband, Fullband |
| **Complexity** | ~20–40 MOPS (varies by configuration) |

## Purpose and deployment

LC3plus was designed for:

- **Bluetooth LE Audio** — mandatory codec for hearing aids, audio sharing, broadcast
- **VoIP / Video conferencing** — high quality at moderate bitrates
- **Music streaming** — fullband mode enables high-resolution audio
- **Broadcast** — used in ETSI standards for audio over IP

The "plus" variant extends the original LC3 (used in Bluetooth Classic) with:

- Higher sample rates (up to 48 kHz fullband)
- Additional frame lengths
- Higher bitrates
- Improved stereo support

## Relationship to LC3

LC3 and LC3plus are related but distinct codecs. LC3 is the original Bluetooth SIG codec; LC3plus is the ETSI variant with extended capabilities. The naming is sometimes used interchangeably in casual discussion, but they are not bitstream-compatible.

## In this toolkit

### CLI

```bash
audio-codecs setup lc3plus
audio-codecs encode input.wav lc3plus --bitrate 64
audio-codecs decode input.lc3p lc3plus --output output.wav
```

### Python API

```python
from audio_codecs_suite import LC3PlusCodec, LC3PlusEncodeOptions, LC3PlusDecodeOptions

codec = LC3PlusCodec()
result = codec.encode("input.wav", LC3PlusEncodeOptions(bitrate=64))
decoded = codec.decode(result.encoded_path, opts=LC3PlusDecodeOptions())
```

### Options

| Option | Type | Description |
|--------|------|-------------|
| `bitrate` | `float` | Target bitrate in kbps. 16–160 kbps |
| `bandwidth` | `str` | Audio bandwidth: `narrowband`, `wideband`, `superwideband`, `fullband` |
| `sample_rate` | `int` | Output sample rate override (8/16/24/32/44.1/48 kHz) |
| `bitstream_format` | `str` | `wav` (default) or `raw` |

### File formats

- **Input**: WAV (any sample rate, any channels — auto-resampled)
- **Output (encoded)**: WAV (LC3plus handles WAV I/O natively)
- **Decoded output**: WAV at the configured sample rate, 16-bit PCM

### Important: WAV-native I/O

Unlike other codecs in this suite (which use raw PCM), LC3plus reads and writes WAV files directly. The encoded output is a valid WAV file, and decoding reads from such a file. This is handled transparently by the codec wrapper.

## License

ETSI intellectual property rights apply. No patent licence is granted by implication, estoppel or otherwise. See [ETSI IPR Policy](https://www.etsi.org/intellectual-property) for details.
