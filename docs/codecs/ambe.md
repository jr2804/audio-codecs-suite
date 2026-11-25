# AMBE/IMBE (Multi-Band Excitation)

## Overview

AMBE (Advanced Multi-Band Excitation) and IMBE (Improved Multi-Band Excitation) are a family of proprietary low-bitrate vocoders developed by Digital Voice Systems, Inc. (DVSI). Based on the Multi-Band Excitation (MBE) speech model originally conceived at MIT in the 1980s, these codecs divide the speech spectrum into frequency bands and independently classify each as voiced (periodic) or unvoiced (noise-like), achieving intelligible speech at extremely low bitrates (2–9.6 kbps).

The MBE family is the dominant codec technology in professional and amateur land mobile radio worldwide. Despite their ubiquity, they have been controversial — particularly in the amateur radio community — because DVSI's proprietary licensing model prevented open implementation for decades.

## The codec family tree

The naming is confusing. Here's the lineage:

```text
MBE (Multi-Band Excitation) — MIT/DVSI, ~1987
├── IMBE (Improved MBE) — DVSI, 1990s
│   ├── IMBE 7200x4400 — APCO P25 Phase 1 (public safety)
│   └── IMBE 7100x4400 — ProVoice (EDACS)
├── AMBE (Advanced MBE) — DVSI, ~1997
│   └── AMBE 3600x2400 — D-STAR (amateur radio)
├── AMBE+ — DVSI, early 2000s
│   └── AMBE 3600x2450 — DMR, NXDN, dPMR, DMR Tier III
└── AMBE+2 — DVSI, ~2008
    └── Half-rate vocoder — APCO P25 Phase 2, DMR, Yaesu System Fusion
```

**What the names mean:**

- **MBE** — The base speech model (fundamental frequency + per-band voicing + spectral amplitudes)
- **IMBE** — "Improved" MBE, standardized for public safety radio (P25 Phase 1)
- **AMBE** — "Advanced" MBE, used in satellite telephony and amateur radio
- **AMBE+** / **AMBE+2** — Successive DVSI improvements with better quantization and tone support

**The bitrate notation** (e.g. "3600x2400") means: total channel bitrate × speech coding bitrate. The difference is forward error correction (FEC). For example, AMBE 3600x2400 uses 3600 bps total channel rate, of which 2400 bps carries speech parameters and 1200 bps carries error correction.

## Codec variants

| Variant | Total Rate | Speech Rate | Sample Rate | Frame | Use Case |
|---------|:----------:|:-----------:|:-----------:|:-----:|----------|
| **IMBE 7200x4400** | 7200 bps | 4400 bps | 8 kHz | 20 ms | APCO P25 Phase 1 (public safety) |
| **IMBE 7100x4400** | 7100 bps | 4400 bps | 8 kHz | 20 ms | ProVoice (EDACS trunked radio) |
| **AMBE 3600x2400** | 3600 bps | 2400 bps | 8 kHz | 20 ms | D-STAR (amateur radio) |
| **AMBE 3600x2450** | 3600 bps | 2450 bps | 8 kHz | 20 ms | DMR, NXDN, dPMR, Yaesu System Fusion |

## How it works

### Multi-Band Excitation model

Unlike ACELP codecs (AMR, G.729) which model speech as a filter excited by an adaptive codebook, MBE-based codecs take a fundamentally different approach:

1. **Pitch estimation** — Estimate the fundamental frequency (F0) of the speech signal
2. **Band analysis** — Divide the spectrum into harmonic bands based on F0
3. **Voicing decision** — For each band, decide if it's voiced (harmonic, periodic) or unvoiced (noise-like)
4. **Spectral amplitudes** — Encode the energy in each band
5. **Phase reconstruction** — Voiced bands use continuous phase; unvoiced bands use random phase

At the decoder:

- Voiced bands are synthesized as harmonically-related sinusoids
- Unvoiced bands are synthesized as filtered noise
- The two are combined to produce the output speech

### Error correction

MBE codecs include significant forward error correction (FEC) because they're designed for radio channels with high bit error rates:

- **Golay (23,12)** — Corrects up to 3 bit errors per protected block
- **Hamming (15,11)** — Corrects single bit errors
- The FEC typically consumes 30–40% of the channel bitrate

### Frame repeat and muting

When frames are corrupted beyond FEC correction, the decoder uses parameter smoothing and frame repeat to fill gaps — critical for radio environments where packets are dropped regularly.

## Deployment

AMBE/IMBE codecs are embedded in millions of devices:

| System | Codec | Deployed Since |
|--------|-------|:--------------:|
| **APCO P25 Phase 1** | IMBE 7200x4400 | ~1995 |
| **APCO P25 Phase 2** | AMBE+2 half-rate | ~2012 |
| **D-STAR** | AMBE 3600x2400 | ~2004 |
| **DMR (MOTOTRBO)** | AMBE+2 | ~2005 |
| **NXDN** | AMBE+2 | ~2006 |
| **Yaesu System Fusion** | AMBE+2 | ~2013 |
| **dPMR** | AMBE+2 | ~2008 |
| **Inmarsat satellite** | AMBE | ~1990s |
| **Iridium satellite** | AMBE | ~1998 |
| **XM Satellite Radio** | AMBE | ~2001 |

## Patent history and controversy

The MBE model was initially developed under a US government grant at the Rome Air Development Center (Griffiss Air Force Base). Despite being taxpayer-funded research, DVSI obtained patents on the AMBE improvements and maintained a tight licensing model — refusing to publish specifications or offer software licenses to small users.

This created significant friction in the amateur radio community:

- **D-STAR** (2004) required a hardware AMBE chip (AMBE-2020) from DVSI, making it impossible to build open-source software for the mode
- **Bruce Perens** (2015) publicly challenged the patent situation, noting that key prior art from David Rowe's Codec 2 work (1997) could potentially invalidate DVSI patents
- **Open-source implementations** emerged through reverse engineering of the AMBE-2020 chip firmware (notably by the MD380 project and szechyjs/mbelib)
- **All patents for AMBE 3600x2400** (D-STAR) expired in 2017
- **The remaining patent** (US 8,359,197 B2, covering AMBE+2 used in DMR/NXDN/P25 Phase 2) expires in **2028** in the US, but already expired in Europe (2024), Canada (2024), was refused in Japan, and never filed in China

The `mbelib` / `mbelib-neo` open-source implementations were created through published TIA specifications (for IMBE) and reverse engineering of the AMBE-2020 hardware vocoder chip. They are distributed under GPL-2.0-or-later with an educational/research advisory notice regarding the remaining AMBE+2 patent.

## In this toolkit

### Source

> **Note:** IMBE (P25 Phase 1) now has its own dedicated codec module with full
> software encode+decode support. See [IMBE codec documentation](imbe.md).

This toolkit uses **mbelib-neo** — a performance-enhanced fork of the original mbelib, with modern CMake packaging, SIMD acceleration (SSE2/NEON), FFT-based unvoiced synthesis (JMBE-parity), and WOLA frame transitions.

**Repository:** <https://github.com/arancormonk/mbelib-neo>

### Build

```bash
audio-codecs setup ambe
```

Clones mbelib-neo from GitHub and builds the shared library with CMake:

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DMBELIB_BUILD_TESTS=OFF -DMBELIB_BUILD_EXAMPLES=OFF
cmake --build build -j
```

The provider links against `libmbe-neo` at build time and uses it as a shared library at runtime.

### Architecture note

Unlike other codecs in this suite that wrap standalone encoder/decoder CLI executables via subprocess, AMBE/IMBE has **no official standalone encoder binary** — mbelib-neo provides a C library API, not CLI tools. This toolkit implements encoding using a custom C encoder program built alongside the library, which reads WAV input and outputs raw AMBE/IMBE bitstream frames.

The decode path calls mbelib-neo's `mbe_processAmbe3600x2400Frame` / `mbe_processImbe7200x4400Frame` etc. through a lightweight CLI wrapper.

### Supported modes

| Mode | Encode | Decode | Notes |
|------|:------:|:------:|-------|
| **AMBE 3600x2400** | ✅ | ✅ | D-STAR (patent expired 2017) |
| **AMBE 3600x2450** | ✅ | ✅ | DMR/NXDN (patent expires 2028 in US) |
| **IMBE 7200x4400** | ✅ | ✅ | P25 Phase 1 (TIA-102.BABA-1 documented) |
| **IMBE 7100x4400** | ⚠️ | ✅ | ProVoice (decode-only initially; frame format differs) |

### CLI

```bash
# Set up (clone mbelib-neo, build library + encoder/decoder tools)
audio-codecs setup ambe

# Encode to AMBE 3600x2400 (D-STAR)
audio-codecs encode input.wav ambe --mode ambe3600x2400

# Encode to IMBE 7200x4400 (P25 Phase 1)
audio-codecs encode input.wav ambe --mode imbe7200x4400

# Decode back to WAV
audio-codecs decode input.ambe ambe --output output.wav
```

### Python API

```python
from audio_codecs_suite import AMBECodec, AMBEEncodeOptions, AMBEDecodeOptions

codec = AMBECodec()

# Encode D-STAR (AMBE 3600x2400)
result = codec.encode("input.wav", AMBEEncodeOptions(mode="ambe3600x2400"))

# Encode P25 Phase 1 (IMBE 7200x4400)
result = codec.encode("input.wav", AMBEEncodeOptions(mode="imbe7200x4400"))

# Decode
decoded = codec.decode(result.encoded_path, opts=AMBEDecodeOptions())
```

### Options

#### AMBEEncodeOptions

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `mode` | `str` | `"ambe3600x2400"` | Codec mode: `ambe3600x2400`, `ambe3600x2450`, `imbe7200x4400`, `imbe7100x4400` |

#### AMBEDecodeOptions

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `mode` | `str` | `"ambe3600x2400"` | Codec mode (must match encoded bitstream) |

### Technical characteristics

| Property | Value |
|----------|-------|
| **Type** | Multi-Band Excitation (MBE) vocoder |
| **Sample rate** | 8 kHz (fixed) |
| **Frame size** | 20 ms (160 samples) |
| **Bitrates** | 2400–4400 bps (speech), 3600–7200 bps (channel with FEC) |
| **Bandwidth** | Narrowband (300–3400 Hz) |
| **Channels** | 1 (mono only) |
| **Algorithmic delay** | ~40 ms (20 ms frame + 20 ms lookahead) |
| **Complexity** | Low (~5 MIPS for AMBE, ~20 MIPS for IMBE) |

### Known quirks

- **Encoder quality**: The open-source encoder is reverse-engineered and may not match DVSI's proprietary hardware encoder quality. The quantization tables for D-STAR's specific AMBE variant have not been fully extracted.
- **IMBE 7100x4400**: Frame format differs from 7200x4400 — decode is supported, but encode may have limitations.
- **AMBE+2 patent**: AMBE 3600x2450 mode is covered by US Patent 8,359,197 B2 (expires 2028). Use outside the US may be unencumbered. This toolkit provides the mode for research and evaluation.
- **No stereo**: All MBE variants are mono-only at 8 kHz.

## References

- TIA-102.BABA-1 — IMBE vocoder specification (APCO P25)
- DVSI AMBE-2020 product sheet
- mbelib-neo: <https://github.com/arancormonk/mbelib-neo>
- Original mbelib: <https://github.com/szechyjs/mbelib>
- Bruce Perens, "AMBE Exposed" (2014 DCC talk)
- David Rowe, Codec 2: <http://www.rowetel.com/?page_id=452>

## License

mbelib-neo is distributed under **GPL-2.0-or-later**. Compiled binaries fall under that license. The codec algorithms may be covered by patents in some jurisdictions — see the patent history section above.
