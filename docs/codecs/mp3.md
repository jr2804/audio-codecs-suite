# MP3 — MPEG-1/2 Audio Layer III

## Overview

MP3 (MPEG-1/2 Audio Layer III) is arguably the most widely known audio codec in the world, standardized by ISO/IEC in 1993 as part of MPEG-1 (ISO/IEC 11172-3) and extended in MPEG-2 (ISO/IEC 13818-3). It revolutionized digital music distribution in the late 1990s and remains universally supported. This toolkit uses **LAME** (last release 3.100, 2017) for encoding and **mpg123** (actively maintained) for decoding — both mature, high-quality open-source implementations.

## Standardization

| Field | Value |
|-------|-------|
| **Standard** | ISO/IEC 11172-3 (MPEG-1, 1993), ISO/IEC 13818-3 (MPEG-2) |
| **Release** | 1993 (MPEG-1), 1995 (MPEG-2 BC) |
| **SDO** | ISO/IEC JTC 1/SC 29 (MPEG) |
| **Reference** | <https://www.iso.org/standard/22412.html> |

Encoder: [LAME](https://lame.sourceforge.io/) (LGPL v2.1+). Decoder: [mpg123](https://www.mpg123.de/) (LGPL v2.1).

## Technical characteristics

| Property | Value |
|----------|-------|
| **Type** | Perceptual transform coding (MDCT + polyphase filterbank) |
| **Sample rates** | 8, 11.025, 12, 16, 22.05, 24, 32, 44.1, 48 kHz |
| **Frame size** | ~26 ms at 44.1 kHz (1152 samples) |
| **Bitrates** | 32–320 kbps (CBR), VBR supported |
| **Channels** | Mono, stereo, joint stereo |
| **Complexity** | Moderate |

## Purpose and deployment

MP3 is used in:

- Music distribution and streaming (legacy and current)
- Podcasts and audiobooks
- Media players, car audio, embedded devices
- Universal audio interchange format

While newer codecs (AAC, Opus) outperform MP3 at the same bitrate, its universal compatibility ensures it remains relevant.

## In this toolkit

### CLI

```bash
audio-codecs setup mp3
audio-codecs encode input.wav mp3 --bitrate 128
audio-codecs decode input.mp3 mp3 --output output.wav
```

### Python API

```python
from audio_codecs_suite import MP3Codec, MP3EncodeOptions, MP3DecodeOptions

codec = MP3Codec()

# Standard 128 kbps joint stereo (CD quality)
result = codec.encode("input.wav", MP3EncodeOptions(bitrate=128.0))

# High quality 320 kbps
result = codec.encode("input.wav", MP3EncodeOptions(bitrate=320.0, quality=0))

decoded = codec.decode(result.encoded_path, opts=MP3DecodeOptions())
```

### Options

| Option | Type | Description |
|--------|------|-------------|
| `bitrate` | `float` | Target bitrate in kbps. Options: 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320 |
| `quality` | `int` | Encoding quality: 0 (best/slowest) to 9 (worst/fastest). Default: 2 |
| `mode` | `str` | Channel mode: `s` (stereo), `j` (joint stereo), `f` (forced stereo), `m` (mono), `a` (auto). Default: `j` |

### File formats

- **Input**: WAV (8–48 kHz, 1–2 channels, auto-resampled)
- **Output (encoded)**: MP3 file (`.mp3`)
- **Decoded output**: WAV (sample rate from MP3 stream, 16-bit PCM)

## License

- **LAME encoder**: LGPL v2.1+ (open source)
- **mpg123 decoder**: LGPL v2.1 (open source)
- All MP3 patents have expired worldwide as of 2017.
