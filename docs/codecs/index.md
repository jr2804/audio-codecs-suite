# Codec Reference

This section covers each codec: its history, standardization, technical characteristics, and usage in this toolkit.

## Contents

- [AMBE/IMBE (Multi-Band Excitation)](ambe.md)
- [AMR (Adaptive Multi-Rate)](amr.md)
- [AMR-WB (Adaptive Multi-Rate Wideband)](amr_wb.md)
- [EVS (Enhanced Voice Services)](evs.md)
- [G.722](g722.md)
- [IVAS (Immersive Voice and Audio Services)](ivas.md)
- [LC3plus](lc3plus.md)

## Quick comparison

| Codec | Year | SDO | Audio Bandwidth | Bitrate Options | Native SR |
|-------|------|-----|-----------------|-----------------|-----------|
| AMBE/IMBE | 1997 | DVSI | NB | 4 (2400–4400 bps speech) | 8 kHz |
| AMR | 1999 | 3GPP | NB | 9 (4.75–12.2 kbps) | 8 kHz |
| AMR-WB | 2001 | 3GPP | WB | 9 (6.6–23.85 kbps) | 16 kHz |
| Codec 2 | 2012 | Open-source | NB | 7 (700–3200 bps) | 8 kHz |
| EVS | 2014 | 3GPP | NB/WB/SWB/FB | 21+ (5.9–128 kbps) | 8–48 kHz |
| G.722 | 1988 | ITU-T | WB | 3 (48/56/64 kbps) | 16 kHz |
| G.723.1 | 1996 | ITU-T | NB | 2 (5.3/6.3 kbps) | 8 kHz |
| G.726 | 1990 | ITU-T | WB | 4 (16–40 kbps) | 8 kHz |
| G.729 | 1996 | ITU-T | NB | 1 (8 kbps) | 8 kHz |
| G.729.1 | 2006 | ITU-T | NB/WB | 12 (8–32 kbps) | 8/16 kHz |
| LC3 | 2020 | Bluetooth SIG | NB/WB/SWB/FB | 10+ (16–320 kbps) | 8–48 kHz |
| LC3plus | 2020 | ETSI | NB/WB/SWB/FB | 7+ (16–160 kbps) | 8–96 kHz |
| Opus | 2012 | IETF | NB–FB | 6–510 kbps | 8–48 kHz |
| IVAS | 2022 | 3GPP | NB–FB, immersive | 5.9–512 kbps (format-dependent) | 8–48 kHz |
| SBC/mSBC | 2004 | Bluetooth SIG | NB/WB | 64–345 kbps | 8–48 kHz |

**NB** = Narrowband (300–3400 Hz), **WB** = Wideband (100–7000 Hz),
**SWB** = Super-Wideband (50–14000 Hz), **FB** = Fullband (20–20000 Hz)

## Platform support

### Build & runtime status (Linux x86_64 verified)

| Codec | Linux | macOS | Windows | Build System | Pre-built | Runtime |
|-------|:-----:|:-----:|:-------:|:------------:|:---------:|:-------:|
| AMBE/IMBE | ✅ | ✅¹ | 🔧 | `cmake` | No | ✅ |
| AMR | ✅ | ✅¹ | 🔧 | `make` (GCC) | No | ✅ |
| AMR-WB | ✅ | ✅¹ | 🔧 | `make` (GCC) | No | ✅ |
| Codec 2 | ✅ | ✅¹ | 🔧 | `cmake` | No | ✅ |
| EVS | ✅ | ✅¹ | 🔧 | `make` (GCC) | No | ✅ |
| G.722 | ⚠️ | ✅¹ | 🔧 | `make` | No | ⚠️ Wrapper issue |
| G.723.1 | ❌ | ❌ | ❌ | — | No | ❌ Source issues |
| G.726 | ⚠️ | ✅¹ | 🔧 | `cmake` (STL) | No | ⚠️ Wrapper issue |
| G.729 | ❌ | ❌ | ❌ | — | No | ❌ Source issues |
| G.729.1 | ❌ | ❌ | ❌ | — | No | ❌ Source issues |
| LC3 | ⚠️ | ✅¹ | 🔧 | `make` | No | ⚠️ Shared lib path |
| LC3plus | ⚠️ | ✅¹ | 🔧 | `make` | No | ⚠️ Under investigation |
| IVAS | ✅ | ✅¹ | 🔧 | `make` (GCC) | No | ✅ |
| Opus | 🔧 | 🔧 | 📦 | `autotools` / pre-built | Windows only | 🔧 Needs opus-tools |
| SBC/mSBC | ✅ | ✅¹ | 🔧 | `make` | No | ✅ (16–48 kHz) |

✅ Builds & runs · ⚠️ Builds but has runtime/wrapper issues · 🔧 Needs extra deps · 📦 Pre-built · ❌ Not working

¹ Not yet tested on these platforms.

### Pre-built binary availability

Only **Opus on Windows** has pre-built binaries (`opusenc`/`opusdec` from Mozilla). All other codecs compile from official SDO reference sources on the user's machine. The `PREBUILT_URLS` infrastructure exists in every provider but is only populated for Opus/Windows.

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
