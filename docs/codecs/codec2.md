# Codec 2

## Overview

Codec 2 is an open-source, patent-free speech codec created by David Rowe and first released in 2009. Designed specifically for amateur radio and other low-bandwidth communication scenarios, Codec 2 uses sinusoidal coding to achieve extremely low bitrates — as low as 450 bit/s — without requiring any patent licensing. It fills a niche that no ITU-T or 3GPP codec addresses: ultra-low-bitrate speech coding that anyone can use freely.

## Standardization

| Field | Value |
|-------|-------|
| **Standard** | Codec 2 (community reference) |
| **Release** | 2009 (initial), actively maintained |
| **SDO** | Open-source (David Rowe / VK5DGR) |
| **Reference** | <https://github.com/drowe67/codec2> |

The reference implementation is the C library and CLI tools (`c2enc`, `c2dec`) maintained on GitHub, built with CMake.

## Technical characteristics

| Property | Value |
|----------|-------|
| **Type** | Sinusoidal speech coding |
| **Sample rate** | 8 kHz (narrowband) |
| **Frame size** | 10 ms |
| **Bitrates** | 700, 1200, 1300, 1400, 1600, 2400, 3200 bit/s |
| **Channels** | Mono |
| **Complexity** | Very low |

## Purpose and deployment

Codec 2 is used in:

- Amateur radio (HF/VHF digital voice)
- Low-bandwidth voice over radio links
- FreeDV (open-source digital voice for HF radio)
- Satellite and remote-area communications
- Any scenario requiring patent-free, ultra-low-bitrate speech

Its 700 bit/s mode is among the lowest usable speech bitrates available in any codec.

## In this toolkit

### CLI

```bash
audio-codecs setup codec2
audio-codecs encode input.wav codec2 --bitrate 1.3
audio-codecs decode input.codec2 codec2 --output output.wav
```

### Python API

```python
from audio_codecs_suite import Codec2Codec, Codec2EncodeOptions, Codec2DecodeOptions

codec = Codec2Codec()
result = codec.encode("input.wav", Codec2EncodeOptions(bitrate=1.3))
decoded = codec.decode(result.encoded_path, opts=Codec2DecodeOptions(bitrate=1.3))
```

### Options

| Option | Type | Description |
|--------|------|-------------|
| `bitrate` | `float` | Codec mode in kbps. Options: 0.7, 1.2, 1.3, 1.4, 1.6, 2.4, 3.2 |
| `bitrate` (decode) | `float` | Must match the encoded stream's mode. Default: 1.3 |

### File formats

- **Input**: WAV (any sample rate, auto-resampled to 8 kHz mono)
- **Output (encoded)**: Codec 2 bitstream (raw frames)
- **Decoded output**: WAV at 8 kHz, 16-bit PCM, mono

## License

Codec 2 is released under the **GNU Lesser General Public License v2.1** (LGPL-2.1). It is patent-free, making it suitable for any use case including commercial applications without licensing concerns.
