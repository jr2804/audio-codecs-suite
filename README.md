# Audio Codecs Suite

**Standardized speech codec evaluation toolkit** using official SDO reference implementations.

Wrap C codec reference encoders/decoders, run them via subprocess, and evaluate quality — all from Python.

## Supported Codecs

| Codec | Standard | SDO | Audio BW | Bitrate | Sample Rate |
|-------|----------|-----|-----------|---------|-------------|
| **AMR** | TS 26.104 | 3GPP | NB | 4.75–12.2 kbps | 8 kHz |
| **AMR-WB** | TS 26.204 | 3GPP | WB | 6.6–23.85 kbps | 16 kHz |
| **Codec 2** | — | Open-source | NB | 0.7–3.2 kbps | 8 kHz |
| **EVS** | TS 26.443 | 3GPP | NB/WB/SWB/FB | 5.9–128 kbps | 8–48 kHz |
| **G.722** | G.722 | ITU-T | WB | 48/56/64 kbps | 16 kHz |
| **G.723.1** | G.723.1 | ITU-T | NB | 5.3/6.3 kbps | 8 kHz |
| **G.726** | G.726 | ITU-T | WB | 16–40 kbps | 16 kHz |
| **G.729** | G.729 Annex A | ITU-T | NB | 8 kbps | 8 kHz |
| **G.729.1** | G.729.1 | ITU-T | NB | 8–32 kbps | 8 kHz |
| **LC3** | Bluetooth SIG | ETSI | NB/WB/SWB/FB | 16–320 kbps | 8–48 kHz |
| **LC3plus** | TS 103 634 | ETSI | NB/WB/SWB/FB | 16–160 kbps | 8–96 kHz |
| **Opus** | RFC 6716 | IETF | NB–FB | 6–320 kbps | 8–48 kHz |
| **SBC/mSBC** | Bluetooth SIG | BT SIG | NB/WB | 64–345 kbps | 8–48 kHz |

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
- `git` for cloning GitHub sources (LC3, LC3plus, Opus, SBC, Codec 2)
- `make` or `cmake` depending on the codec
- No `curl` required — all downloads use Python stdlib

## License

MIT — see LICENSE file.