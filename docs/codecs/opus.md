# Opus — IETF Interactive Audio Codec

## Overview

Opus is a royalty-free, general-purpose audio codec standardized by the IETF in RFC 6716 (2012). It combines two coding engines — SILK (for speech) and CELT (for music) — with an intelligent mode-switching mechanism that adapts in real time. Opus supports bitrates from 6 to 510 kbps, sample rates up to 48 kHz, and frame sizes from 2.5 to 60 ms. It is widely considered the best-in-class codec for both speech and music at any given bitrate, and is used by WebRTC, Discord, WhatsApp, YouTube, Zoom, and countless other platforms.

## Standardization

| Field | Value |
|-------|-------|
| **Standard** | IETF RFC 6716 (2012) |
| **Release** | September 2012, actively maintained |
| **SDO** | IETF (Internet Engineering Task Force) |
| **Reference** | <https://datatracker.ietf.org/doc/rfc6716/> |

Implementation: [Xiph.org libopus](https://opus-codec.org/) + [opus-tools](https://github.com/xiph/opus-tools). Pre-built binaries from Mozilla.

## Technical characteristics

| Property | Value |
|----------|-------|
| **Type** | Hybrid (SILK speech + CELT music, with mode switching) |
| **Sample rates** | 8, 12, 16, 24, 48 kHz |
| **Frame sizes** | 2.5, 5, 10, 20, 40, 60 ms |
| **Bitrates** | 6–510 kbps |
| **Channels** | Up to 255 (1–2 typical) |
| **Complexity** | Scalable (0–10) |
| **Algorithmic delay** | 2.5–60 ms (configurable) |

## Purpose and deployment

Opus is used in:

- WebRTC (mandatory codec)
- Discord, WhatsApp, Telegram voice messages
- YouTube streaming (adaptive bitrate)
- Zoom, Google Meet, Microsoft Teams
- Podcast hosting and distribution
- Game voice chat (Steam, PlayStation)

Opus is the default audio codec for virtually all modern real-time communication platforms and is mandatory in WebRTC.

## In this toolkit

### CLI

```bash
audio-codecs setup opus
audio-codecs encode input.wav opus --bitrate 64
audio-codecs decode input.opus opus --output output.wav
```

### Python API

```python
from audio_codecs_suite import OpusCodec, OpusEncodeOptions, OpusDecodeOptions

codec = OpusCodec()

# Speech at 24 kbps
result = codec.encode("speech.wav", OpusEncodeOptions(bitrate=24.0))

# Music at 128 kbps
result = codec.encode("music.wav", OpusEncodeOptions(bitrate=128.0))

decoded = codec.decode(result.encoded_path, opts=OpusDecodeOptions())
```

### Options

| Option | Type | Description |
|--------|------|-------------|
| `bitrate` | `float` | Target bitrate in kbps. Options: 6, 8, 12, 16, 20, 24, 32, 48, 64, 96, 128, 160, 192, 256, 320 |

### File formats

- **Input**: WAV (8–48 kHz, 1–255 channels)
- **Output (encoded)**: Opus file (`.opus`, Ogg container)
- **Decoded output**: WAV (sample rate and channels preserved from input)

## License

Opus is royalty-free. The libopus reference implementation is released under the BSD 3-Clause license. The opus-tools are released under GPL v2. No patent licensing is required.
