# Codec Reference

This section covers each codec: its history, standardization, technical characteristics, and usage in this toolkit.

## Contents

- [AMR (Adaptive Multi-Rate)](amr.md)
- [AMR-WB (Adaptive Multi-Rate Wideband)](amr_wb.md)
- [EVS (Enhanced Voice Services)](evs.md)
- [G.722](g722.md)
- [LC3plus](lc3plus.md)

## Quick comparison

| Codec | Year | SDO | Audio Bandwidth | Bitrate Options | Native SR |
|-------|------|-----|-----------------|-----------------|-----------|
| AMR | 1999 | 3GPP | NB | 9 (4.75–12.2 kbps) | 8 kHz |
| AMR-WB | 2001 | 3GPP | WB | 9 (6.6–23.85 kbps) | 16 kHz |
| EVS | 2014 | 3GPP | NB/WB/SWB/FB | 21 (5.9–128 kbps) | 8–48 kHz |
| G.722 | 1988 | ITU-T | WB | 3 (48/56/64 kbps) | 16 kHz |
| LC3plus | 2020 | ETSI | NB/WB/SWB/FB | 7 (16–160 kbps) | 8–96 kHz |

**NB** = Narrowband (300–3400 Hz), **WB** = Wideband (100–7000 Hz),
**SWB** = Super-Wideband (50–14000 Hz), **FB** = Fullband (20–20000 Hz)

## General usage patterns

### CLI

```bash
# Encode with a specific bitrate
audio-codecs encode input.wav amr --bitrate 12.2

# Decode back to WAV
audio-codecs decode input.amr amr --output output.wav

# Batch evaluate a directory
audio-codecs evaluate ./samples/ evs --bitrate 64 --output ./results/
```

### Python API

```python
from audio_codecs_suite import AMRCodec, AMREncodeOptions

codec = AMRCodec()
result = codec.encode("input.wav", AMREncodeOptions(bitrate=12.2))
```