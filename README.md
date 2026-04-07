# Audio Codecs Suite

**Standardized speech codec evaluation toolkit** using official SDO reference implementations.

Wrap C codec reference encoders/decoders, run them via subprocess, and evaluate quality — all from Python.

## Supported Codecs

| Codec | Standard | SDO | Bandwidth | Sample Rate |
|-------|----------|-----|-----------|-------------|
| **AMR** | TS 26.104 | 3GPP | NB | 4.75–12.2 kbps | 8 kHz |
| **AMR-WB** | TS 26.204 | 3GPP | WB | 6.6–23.85 kbps | 16 kHz |
| **EVS** | TS 26.443 | 3GPP | NB/WB/SWB/FB | 5.9–128 kbps | 8–48 kHz |
| **G.722** | RFC 3551 / G.722 | ITU-T | WB | 48/56/64 kbps | 16 kHz |
| **LC3plus** | TS 103 634 | ETSI | NB/WB/SWB/FB | 16–160 kbps | 8–96 kHz |

## Quickstart

```bash
# Install
pip install audio-codecs-suite

# Set up a codec (download + build reference implementation)
audio-codecs setup amr --all          # all codecs
audio-codecs setup amr                # single codec

# Encode and decode
audio-codecs encode input.wav amr --bitrate 12.2
audio-codecs decode input.amr amr-wb --output output.wav

# Batch evaluation (clean vs degraded pairs)
audio-codecs evaluate ./samples/ amr --bitrate 12.2 --output ./results/

# List codecs and status
audio-codecs list
audio-codecs status
```

## Python API

```python
from audio_codecs_suite import AMRCodec, AMREncodeOptions

codec = AMRCodec()
result = codec.encode("input.wav", AMREncodeOptions(bitrate=12.2))
decoded = codec.decode(result.encoded_path, opts=AMRDecodeOptions())

print(f"Encoded: {result.encoded_path}")
print(f"Decoded: {decoded.decoded_path}")
```

## Features

- **Multi-platform**: auto-detects OS and arch, stores binaries in `~/.cache/audio-codecs-suite/`
- **Auto-resampling**: input audio resampled to codec's native sample rate via `soxr`
- **Multi-channel**: no mono mixdown, channels preserved through pipeline
- **Composable options**: enable DTX, bandwidth limits, VoIP modes per codec
- **Graceful setup**: `setup --all` continues on failure, records which codecs succeeded/failed

## Requirements

- Python 3.13+
- C compiler (gcc/clang) for building reference implementations
- `curl` (AMR, AMR-WB, EVS) or `git` (G.722, LC3plus) for downloading sources
- `make` or `cmake` depending on the codec

## License

MIT — see LICENSE file.