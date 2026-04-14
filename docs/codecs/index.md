# Codec Reference

This section covers each codec: its history, standardization, technical characteristics, and usage in this toolkit.

## Contents

- [AMBE/IMBE (Multi-Band Excitation)](ambe.md)
- [AMR (Adaptive Multi-Rate)](amr.md)
- [AMR-WB (Adaptive Multi-Rate Wideband)](amr_wb.md)
- [Codec 2](codec2.md)
- [EVS (Enhanced Voice Services)](evs.md)
- [G.718 (Frame Error Robust)](g718.md)
- [G.719 (Fullband Audio)](g719.md)
- [G.722](g722.md)
- [G.722.1 (Siren7/Siren14)](g7221.md)
- [G.723.1](g723.md)
- [G.726 (ADPCM)](g726.md)
- [G.729 (CS-ACELP)](g729.md)
- [G.729.1 (Embedded Variable-Bitrate)](g7291.md)
- [IMBE (P25 Vocoder)](imbe.md)
- [IVAS (Immersive Voice and Audio Services)](ivas.md)
- [LC3 (Low Complexity Communications Codec)](lc3.md)
- [LC3plus](lc3plus.md)
- [MP3 (MPEG-1/2 Audio Layer III)](mp3.md)
- [Opus](opus.md)
- [Passthrough](passthrough.md)
- [SBC/mSBC (Bluetooth Sub-Band Codec)](sbc.md)

## Quick comparison

| Codec | Year | SDO | Audio Bandwidth | Bitrate Options | Native SR |
|-------|------|-----|-----------------|-----------------|-----------|
| AMR | 1999 | 3GPP | NB | 9 (4.75–12.2 kbps) | 8 kHz |
| AMR-WB | 2001 | 3GPP | WB | 9 (6.6–23.85 kbps) | 16 kHz |
| Codec 2 | 2012 | Open-source | NB | 7 (700–3200 bps) | 8 kHz |
| EVS | 2014 | 3GPP | NB/WB/SWB/FB | 21+ (5.9–128 kbps) | 8–48 kHz |
| G.722 | 1988 | ITU-T | WB | 3 (48/56/64 kbps) | 16 kHz |
| G.722.1 | 1999 | ITU-T | WB/SWB | 2+7 (24/32 kbps + Annex C) | 16/32 kHz |
| **G.718** | 2008 | ITU-T | NB/WB/SWB | 8 (8–48 kbps) | 8/16/32 kHz |
| **G.719** | 2008 | ITU-T | FB | 3 (32/48/64 kbps) | 16/32/48 kHz |
| G.723.1 | 1996 | ITU-T | NB | 2 (5.3/6.3 kbps) | 8 kHz |
| G.726 | 1990 | ITU-T | NB | 4 (16–40 kbps) | 8 kHz |
| G.729 | 1996 | ITU-T | NB | 1 (8 kbps) | 8 kHz |
| G.729.1 | 2006 | ITU-T | NB/WB | 12 (8–32 kbps) | 8/16 kHz |
| **IMBE** | 1996 | TIA | NB | 1 (7.2 kbps) | 8 kHz |
| LC3 | 2020 | Bluetooth SIG | NB/WB/SWB/FB | 10+ (16–320 kbps) | 8–48 kHz |
| LC3plus | 2020 | ETSI | NB/WB/SWB/FB | 7+ (16–160 kbps) | 8–96 kHz |
| MP3 | 1993 | ISO/IEC | NB–FB | 10 (32–320 kbps) | 8–48 kHz |
| Opus | 2012 | IETF | NB–FB | 6–510 kbps | 8–48 kHz |
| IVAS | 2022 | 3GPP | NB–FB, immersive | 5.9–512 kbps (format-dependent) | 8–48 kHz |
| SBC/mSBC | 2004 | Bluetooth SIG | NB/WB | 64–345 kbps | 8–48 kHz |

**NB** = Narrowband (300–3400 Hz), **WB** = Wideband (100–7000 Hz),
**SWB** = Super-Wideband (50–14000 Hz), **FB** = Fullband (20–20000 Hz)

## Platform support

### Build & runtime status (Linux x86_64 verified)

| Codec | Executables | Linux | macOS | Windows | Build System | Pre-built |
|-------|-------------|:-----:|:-----:|:-------:|:------------:|:---------:|
| AMR | `encoder`, `decoder` | ✅ | ✅¹ | MSYS2 | `make` (GCC) | No |
| AMR-WB | `encoder`, `decoder` | ✅ | ✅¹ | MSYS2 | `make` (GCC) | No |
| Codec 2 | `c2enc`, `c2dec` | ✅ | ✅¹ | ✅² | `cmake` | No |
| EVS | `EVS_cod`, `EVS_dec` | ✅ | ✅¹ | MSYS2 | `make` (GCC) | No |
| G.722 | `g722_encoder`, `g722_decoder` | ✅ | ✅¹ | MSYS2 | `make` | No |
| G.722.1 | `g7221_encoder`, `g7221_decoder` | ✅ | ✅¹ | MSYS2 | `make` (GCC) | No |
| **G.718** | `vbr_enc`, `vbr_dec` | ✅ | ✅¹ | 📦*+MinGW | `make` (GCC) | ✅ Win* |
| **G.719** | `encoder`, `decoder` | ✅ | ✅¹ | MSYS2 | `make` (GCC) | No |
| G.723.1 | `coder`, `decoder` | ✅ | ✅¹ | MSYS2 | `make` (GCC) | No |
| G.726 | `g726demo` | ✅ | ✅¹ | MSYS2 | `cmake` | No |
| G.729 | `coder`, `decoder` | ✅ | ✅¹ | MSYS2 | `make` (GCC) | No |
| G.729.1 | `encoder`, `decoder` | ✅ | ✅¹ | 📦+MinGW | `make` (GCC) | ✅ Win |
| **IMBE** | `wav2ambe`, `ambe2wav` | ✅ | ✅¹ | MSYS2² | `make` (GCC) | No |
| IVAS | `IVAS_cod`, `IVAS_dec` + 4 utils | ✅ | ✅¹ | MSYS2 | `make` (GCC) | No |
| LC3 | `elc3`, `dlc3` | ✅ | ✅¹ | ✅² | `make` | No |
| LC3plus | `LC3plus` | ✅ | ✅¹ | ✅² | `make` | No |
| **MP3** | `lame`, `mpg123` | ✅ | ✅ | 📦 | `configure/make` | ✅ Win |
| **Opus** | `opusenc`, `opusdec` | ✅ | ✅¹ | 📦 | `autotools` | ✅ Win |
| SBC/mSBC | `esbc`, `dsbc` | ✅ | ✅¹ | MSYS2 | `make` | No |

**Legend:** ✅ Builds & runs · 📦 Pre-built binaries (no compiler needed) · MSYS2 = Requires MSYS2/MinGW on Windows · MSYS2² = Also requires libsndfile dev headers · ✅¹ Not yet tested · ✅² cmake/MinGW build

### Pre-built binaries

The following codecs have official Windows binaries available — no compiler required:

| Codec | Binaries | Source | Auto-download |
|-------|----------|--------|:------------:|
| **G.718** | `vbr_enc.exe`, `vbr_dec.exe` | ITU-T ZIP Part 1 (`bin_gcc/` or `bin_msvc/`) | ✅ Yes |
| **G.729.1** | `encoder.exe`, `decoder.exe` | ITU-T ZIP (`Release/`) | ✅ Yes |
| **Opus** | `opusenc.exe`, `opusdec.exe` | Mozilla opus-tools | ✅ Yes |
| **MP3 (mpg123)** | `mpg123.exe` | mpg123.de official builds | ✅ Yes |
| **MP3 (LAME)** | `lame.exe` | PATH / package manager | ❌ Manual |

All other codecs are ANSI C source code distributed by their respective SDOs (3GPP, ITU-T, ETSI, Bluetooth SIG) and must be compiled. On Windows, this requires the [winlibs MinGW toolchain](../setup.md#windows) or MSYS2.

**G.718 pre-built caveat:** Part 1 binaries support NB (8 kHz) + WB (16 kHz) only. SWB (32 kHz / Annex B) requires building Part 3 from source with MinGW.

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
