# SBC — Bluetooth Sub-Band Codec

## Overview

SBC (Sub-Band Codec) is the mandatory audio codec for Bluetooth A2DP (Advanced Audio Distribution Profile), defined in the Bluetooth SIG specification. Designed for low-complexity streaming over Bluetooth links, SBC uses a sub-band filterbank with adaptive bit allocation. The mSBC (modified SBC) variant is used in Bluetooth HFP (Hands-Free Profile) for wideband speech at 16 kHz. While newer codecs like AAC, aptX, and LC3 offer better quality, SBC remains the universal baseline codec guaranteed to work on every Bluetooth audio device.

## Standardization

| Field | Value |
|-------|-------|
| **Standard** | Bluetooth SIG A2DP Spec (SBC), HFP Spec (mSBC) |
| **Release** | 2003 (A2DP v1.0), 2011 (HFP 1.6 with mSBC) |
| **SDO** | Bluetooth SIG |
| **Reference** | <https://github.com/google/libsbc> |

The reference implementation used in this toolkit is Google's [libsbc](https://github.com/google/libsbc), providing the `esbc` encoder and `dsbc` decoder.

## Technical characteristics

| Property | Value |
|----------|-------|
| **Type** | Sub-band coding (polyphase filterbank + adaptive bit allocation) |
| **Sample rates** | 16, 32, 44.1, 48 kHz (SBC); 16 kHz (mSBC) |
| **Frame size** | ~4–18 ms (varies with configuration) |
| **Bitrates** | ~64–345 kbps (SBC); ~16 kbps fixed (mSBC) |
| **Channels** | Mono or stereo (SBC); mono (mSBC) |
| **Complexity** | Very low |

## Purpose and deployment

SBC is used in:

- Bluetooth A2DP audio streaming (speakers, headphones, car audio)
- Bluetooth HFP wideband voice (mSBC variant)
- Every Bluetooth audio device as the universal fallback codec

mSBC is specifically designed for speech and provides significantly better voice quality than the legacy CVSD codec used in older HFP implementations.

## In this toolkit

### CLI

```bash
audio-codecs setup sbc
audio-codecs encode input.wav sbc --bitrate 256
audio-codecs decode input.sbc sbc --output output.wav
```

### Python API

```python
from audio_codecs_suite import SBCCodec, SBCEncodeOptions, SBCDecodeOptions

codec = SBCCodec()

# Standard SBC stereo at 256 kbps
result = codec.encode("input.wav", SBCEncodeOptions(bitrate=256.0))

# mSBC for HFP speech (16 kHz mono, ~16 kbps)
result = codec.encode("speech.wav", SBCEncodeOptions(bitrate=64.0, msbc=True))

decoded = codec.decode(result.encoded_path, opts=SBCDecodeOptions())
```

### Options

| Option | Type | Description |
|--------|------|-------------|
| `bitrate` | `float` | Target bitrate in kbps. Options: 64, 128, 229, 256, 328, 345 |
| `msbc` | `bool` | Enable mSBC mode (HFP speech, 16 kHz mono). Default: `False` |

### File formats

- **Input**: WAV (16/32/44.1/48 kHz, 1–2 channels)
- **Output (encoded)**: SBC bitstream (`.sbc`)
- **Decoded output**: WAV (sample rate and channels from encoded stream)

## License

The Google libsbc reference implementation is released under the **Apache 2.0** license. SBC itself is specified by the Bluetooth SIG and is royalty-free for compliant implementations.
