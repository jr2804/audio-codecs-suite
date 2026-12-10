# Audio Codecs Suite

[![CI](https://github.com/jr2804/audio-codecs-suite/actions/workflows/ci.yml/badge.svg)](https://github.com/jr2804/audio-codecs-suite/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.13+](https://img.shields.io/badge/python-3.13%2B-blue.svg)](pyproject.toml)

<p align="center">
  <img src="assets/readme/banner.png" alt="audio-codecs-suite — 17 standardized speech codecs behind one Python API" width="100%">
</p>

**Standardized speech codec evaluation toolkit** using official SDO reference implementations.

Wrap C codec reference encoders/decoders, run them via subprocess, and prepare clean vs. codec-degraded signal pairs — all from Python.

## What problem does this solve?

Codec reference implementations arrive as separate C source trees, build scripts, and command-line tools. Each one has its own flags, sample-rate assumptions, and raw-PCM conventions. This suite gives you one Python API over the 17 standardized speech codecs in the matrix below, while still driving the official SDO reference binaries as subprocesses. You provide a WAV file and a codec name; the suite handles setup, resampling, invocation, and encoded/decoded paths.

Fidelity depends on the installed reference implementation; `setup` compiles those binaries locally.

## Contents

- [Supported Codecs](#supported-codecs)
- [Quickstart](#quickstart)
- [Python API](#python-api)
- [Features](#features)
- [Build & Platform Status](#build--platform-status)
- [Requirements](#requirements)
- [Distribution and licensing](#distribution-and-licensing)
- [License](#license)

## Supported Codecs

| Codec | Standard | SDO | Audio BW | Bitrate | Sample Rate |
|-------|----------|-----|-----------|---------|-------------|
| **AMR** | TS 26.104 | 3GPP | NB | 4.75–12.2 kbps | 8 kHz |
| **AMR-WB** | TS 26.204 | 3GPP | WB | 6.6–23.85 kbps | 16 kHz |
| **Codec 2** | — | Open-source | NB | 0.7–3.2 kbps | 8 kHz |
| **EVS** | TS 26.443 | 3GPP | NB/WB/SWB/FB | 5.9–128 kbps | 8–48 kHz |
| **G.722** | G.722 | ITU-T | WB | 48/56/64 kbps | 16 kHz |
| **G.722.1** | G.722.1 / Annex C | ITU-T | WB/SWB | 24/32 kbps + 14kHz modes | 16/32 kHz |
| **G.723.1** | G.723.1 | ITU-T | NB | 5.3/6.3 kbps | 8 kHz |
| **G.726** | G.726 | ITU-T | NB | 16–40 kbps | 8 kHz |
| **G.729** | G.729 Annex A | ITU-T | NB | 8 kbps | 8 kHz |
| **G.729.1** | G.729.1 | ITU-T | NB/WB | 8–32 kbps | 8/16 kHz |
| **IVAS** | TS 26.258 | 3GPP | NB–FB, immersive | 5.9–512 kbps | 8–48 kHz |
| **LC3** | Bluetooth SIG | ETSI | NB/WB/SWB/FB | 16–320 kbps | 8–48 kHz |
| **LC3plus** | TS 103 634 | ETSI | NB/WB/SWB/FB | 16–160 kbps | 8–96 kHz |
| **MP3** | MPEG-1/2 Layer III | ISO/IEC | NB–FB | 32–320 kbps | 8–48 kHz |
| **Opus** | RFC 6716 | IETF | NB–FB | 6–320 kbps | 8–48 kHz |
| **SBC/mSBC** | Bluetooth SIG | BT SIG | NB/WB | 64–345 kbps | 8–48 kHz |

## Quickstart

```bash
# Clone and install (no PyPI release yet)
git clone https://github.com/jr2804/audio-codecs-suite.git
cd audio-codecs-suite
uv sync

# Set up codec(s): download + build the reference implementation
uv run audio-codecs setup --setup-all # all codecs
uv run audio-codecs setup amr         # single codec

# Encode and decode a file, or a directory of WAV files
uv run audio-codecs evaluate input.wav amr --bitrate 12.2 --output-dir results

# List codecs and installation status
uv run audio-codecs list
uv run audio-codecs status

# Check the build toolchain before setting up codecs
uv run audio-codecs doctor
```

## Python API

```python
from pathlib import Path

from audio_codecs_suite import registry
from audio_codecs_suite.core.options import AMRDecodeOptions, AMREncodeOptions

codec = registry.get("amr")
encoded = codec.encode(Path("input.wav"), AMREncodeOptions(bitrate=12.2))
decoded = codec.decode(encoded, opts=AMRDecodeOptions())

print(f"Encoded: {encoded}")
print(f"Decoded: {decoded}")
```

## Features

- **Multi-platform**: auto-detects OS and arch, stores binaries in `~/.cache/audio-codecs-suite/`
- **Auto-resampling**: input audio resampled to codec's native sample rate via `soxr`
- **Multi-channel**: no mono mixdown, channels preserved through pipeline
- **Composable options**: enable DTX, bandwidth limits, VoIP modes per codec
- **Graceful setup**: `setup --setup-all` continues on failure and records which codecs succeeded or failed

## Build & Platform Status

### Status legend

| Symbol | Meaning |
|--------|----------|
| ✅ **Builds & runs** | Download + compile + encode/decode verified |
| 🔧 **Extra deps needed** | Builds from source, needs tools beyond gcc/make (cmake, autotools) |
| ❌ **Not working** | Known issues with source download or build |

### Per-codec platform matrix

| Codec | Linux x86_64 | Linux arm64 | macOS (Intel) | macOS (Apple Silicon) | Windows | Build tool | Pre-built? |
|-------|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **AMR** | ✅ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `make` | No |
| **AMR-WB** | ✅ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `make` | No |
| **Codec 2** | ✅ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `cmake` | No |
| **EVS** | ✅ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `make` | No |
| **G.722** | ✅ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `make` | No |
| **G.722.1** | ✅ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `make` | No |
| **G.723.1** | ✅ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `make` | No |
| **G.726** | ✅ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `cmake` | No |
| **G.729** | ✅ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `make` | No |
| **G.729.1** | ✅ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `make` | No |
| **IMBE** | 🔧 | 🔧 | 🔧 | 🔧 | 🔧 | `make` | No |
| **IVAS** | ✅ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `make` | No |
| **LC3** | ✅ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `make` | No |
| **LC3plus** | ✅ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `make` | No |
| **MP3** | ✅ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `make` | No |
| **Opus** | 🔧 | 🔧 | 🔧 | 🔧 | 🔧 | `autotools` | No |
| **SBC/mSBC** | ✅ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `make` | No |

¹ *Not yet tested on these platforms, but no known blockers — the build system is portable.*

### ✅ Fully verified (build + encode/decode + smoke tests on Linux x86_64)

The codecs below have been verified on Linux x86_64: build from source, encode, decode, roundtrip, format conversion, and multi-bitrate smoke tests (159 smoke tests, 792+ total tests).

| Codec | Source | Sample rates | Bitrates | Notes |
|-------|--------|-------------|----------|-------|
| **AMR** | 3GPP TS 26.104 | 8 kHz | 4.75–12.2 kbps (9 modes) | GCC Makefile |
| **AMR-WB** | 3GPP TS 26.204 | 16 kHz | 6.6–23.85 kbps (9 modes) | GCC Makefile |
| **Codec 2** | drowe67/codec2 (git) | 8 kHz | 700–3200 bps | cmake build; mode is integer (e.g. `1300`, not `1.3`) |
| **EVS** | 3GPP TS 26.443 | 8–48 kHz | 5.9–128 kbps | 3GPP Makefile; some modes require DTX flag |
| **G.722** | ITU-T G.722 | 16 kHz | 48/56/64 kbps | GCC Makefile, CLI wrapper passes subcommand |
| **G.722.1** | ITU-T G.722.1 | 16/32 kHz | 24/32/48 kbps | Both 7 kHz and 14 kHz modes verified |
| **G.723.1** | ITU-T G.723.1 | 8 kHz | 5.3/6.3 kbps | Now builds successfully from ITU-T source |
| **G.726** | ITU-T G.726 | 8 kHz | 16–40 kbps | cmake build; CLI wrapper handles law+rate format |
| **G.729** | ITU-T G.729 Annex A | 8 kHz | 8 kbps | Now builds successfully |
| **G.729.1** | ITU-T G.729.1 | 8/16 kHz | 8–32 kbps | Now builds successfully |
| **IVAS** | 3GPP TS 26.258 | 8–48 kHz | 5.9–512 kbps | Immersive audio (mono, stereo, ISM, SBA/Ambisonics, MASA, MC 5.1–7.1.4) |
| **LC3** | google/liblc3 (git) | 8–48 kHz | 16–320 kbps | Shared library (`liblc3.so`) needs `LD_LIBRARY_PATH` |
| **LC3plus** | Fraunhofer-IIS/LC3plus (git) | 8–96 kHz | 16–160 kbps | |
| **MP3** | MPEG-1/2 Layer III | 8–48 kHz | 32–320 kbps | Encodes/decodes with `lame`; multi-channel support |
| **SBC/mSBC** | google/libsbc (git) | 16/32/44.1/48 kHz | 64–345 kbps | Does NOT support 8 kHz; mSBC mode for HFP |
| **Passthrough** | — | any | — | Identity codec for testing |

### 🔧 Needs extra system dependencies

| Codec | Missing dependency | Resolution |
|-------|-------------------|------------|
| **IMBE** | `libsndfile1-dev` (compile-time headers) | `sudo apt install libsndfile1-dev` on Debian/Ubuntu |
| **Opus** | `autoconf`, `automake`, `libtool`, `pkg-config`, `file`, `libopusfile-dev` | `sudo apt install autoconf automake libtool pkg-config file libopusfile-dev` |

### Known issues

- **LC3**: The `elc3`/`dlc3` binaries link against `liblc3.so` at runtime. The shared library is built in the source tree but not in a standard library path. Set `LD_LIBRARY_PATH` or rebuild with static linking.
- **EVS**: Mode SC-VBR 5.9 kbps requires DTX enabled. Bandwidth-specific modes (NB/WB/SWB/FB) require bitrate within the mode's valid range.
- **IVAS**: Mono decode uses EVS mode (`-evs` flag) internally — the reference code segfaults when using `MONO` OutputConf with EVS-mono bitstreams. ISM, MASA, ISM-SBA, ISM-MASA formats require metadata files for encoding.
- **SBC**: The `esbc` binary does not support 8 kHz sample rate. Valid rates: 16, 32, 44.1, 48 kHz.

## Requirements

- Python 3.13+
- C compiler (gcc/clang) for building reference implementations
- `git` for cloning GitHub sources (LC3, LC3plus, Opus, SBC, Codec 2)
- `make` or `cmake` depending on the codec
- No `curl` required — downloads use `niquests`

## Distribution and licensing

This repository distributes only the MIT-licensed Python package. It does not
bundle or redistribute any codec implementation. `audio-codecs setup`
downloads and compiles the official SDO reference implementations locally on
the user's machine, and the resulting binaries remain in the local cache.

Those upstream implementations carry their own licences and patent terms:

- **AMBE** (`mbelib-neo`): GPL-2.0-or-later, plus patent exposure.
- **Codec 2**: GPL-2.1.
- **AMR, AMR-WB, EVS, IVAS**: 3GPP reference code; patent-encumbered.
- **G.722, G.722.1, G.723.1, G.726, G.729, G.729.1**: ITU-T reference code;
  patent-encumbered.
- **LC3plus**: ETSI reference code.

You are responsible for reviewing and complying with each upstream licence
before downloading, building, or using a codec. Releases contain only the MIT
package; the release workflow rejects `.exe`, `.dll`, `.so`, `.dylib`, `.bin`,
`.o`, and `.a` files, including files inside the sdist and wheel.

## License

MIT — see LICENSE file.
