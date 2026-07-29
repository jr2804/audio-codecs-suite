# EVS (Enhanced Voice Services)

## Overview

EVS is the latest 3GPP speech and audio codec, standardized in 2014 (Rel-12). It was designed to replace AMR-WB in 4G networks and provide a single codec for all voice and conversational audio use cases — from narrowband to fullband (48 kHz). EVS supports very wide bitrate range, channel-aware mode for optimal cellular performance, and fullband audio for high-quality music transmission.

## Standardization

| Field | Value |
|-------|-------|
| **Standard** | 3GPP TS 26.443 |
| **Release** | Rel-12 (2014), Rel-13/14/15 extended |
| **SDO** | 3GPP (3rd Generation Partnership Project) |
| **Reference** | <https://www.3gpp.org/ftp/Specs/archive/26_series/26.443/> |

## Technical characteristics

| Property | Value |
|----------|-------|
| **Type** | ACELP/TC+MDCT hybrid (varies by bitrate and bandwidth) |
| **Sample rates** | 8, 16, 32, 48 kHz |
| **Frame sizes** | 20 ms (native) |
| **Bitrates** | 5.9–128 kbps (native EVS) + 6.6–23.85 (AMR-WB IO) |
| **Bandwidth modes** | Narrowband, Wideband, Super-Wideband, Fullband |
| **Channel-aware** | Yes — improves quality in cellular conditions |
| **Complexity** | ~50 MOPS |

## Purpose and deployment

EVS was designed for:

- 4G VoLTE (primary codec in newer deployments)
- 5G VoNR (voice over New Radio)
- High-quality VoIP beyond cellular
- Music transmission (Fullband mode)

EVS has two operating modes:

1. **Primary format**: Native EVS (5.9–128 kbps, 8–48 kHz)
2. **AMR-WB IO mode**: Interoperable with AMR-WB bitstreams (6.6–23.85 kbps at 16 kHz) — useful for fallback scenarios

## In this toolkit

### CLI

```bash
audio-codecs setup evs
audio-codecs encode input.wav evs --bitrate 64 --bandwidth wideband
audio-codecs decode input.evs evs --output output.wav
```

### Python API

```python
from audio_codecs_suite import EVSCodec, EVSEncodeOptions, EVSDecodeOptions

codec = EVSCodec()
result = codec.encode("input.wav", EVSEncodeOptions(bitrate=64, bandwidth="wideband"))
decoded = codec.decode(result.encoded_path, opts=EVSDecodeOptions())
```

### Options

| Option | Type | Description |
|--------|------|-------------|
| `bitrate` | `float` | Target bitrate in kbps. 5.9–128 kbps (native) or 6.6–23.85 (AMR-WB IO) |
| `bandwidth` | `str` | Audio bandwidth: `narrowband`, `wideband`, `superwideband`, `fullband` |
| `dtx` | `bool` | Discontinuous Transmission |
| `voip` | `bool` | VoIP mode (default) vs. AMR-WB IO mode |
| `bitstream_format` | `str` | `header` or `no-header` (compact format) |

### File formats

- **Input**: WAV (any sample rate, auto-resampled to match selected bandwidth)
- **Output (encoded)**: EVS bitstream
- **Decoded output**: WAV at the selected sample rate, 16-bit PCM

## License

Same as other 3GPP codecs — reference implementation provided for evaluation. EVS is also subject to patent licensing requirements for commercial deployment.
