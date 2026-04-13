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
# Install
pip install audio-codecs-suite

# Set up codec(s) (download + build reference implementation)
audio-codecs setup --setup-all        # all codecs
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

## Build & Platform Status

### Status legend

| Symbol | Meaning |
|--------|----------|
| ✅ **Builds & runs** | Download + compile + encode/decode verified |
| ⚠️ **Builds, runtime issues** | Binary compiles but has CLI wrapper mismatches or env requirements |
| 🔧 **Extra deps needed** | Builds from source, needs tools beyond gcc/make (cmake, autotools) |
| 📦 **Pre-built only** | No source compilation — relies on pre-built binaries |
| ❌ **Not working** | Known issues with source download or build |

### Per-codec platform matrix

| Codec | Linux x86_64 | Linux arm64 | macOS (Intel) | macOS (Apple Silicon) | Windows | Build tool | Pre-built? |
|-------|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **AMR** | ✅ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `make` | No |
| **AMR-WB** | ✅ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `make` | No |
| **AMBE/IMBE** | ✅ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `cmake` | No |
| **Codec 2** | ✅ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `cmake` | No |
| **EVS** | ✅ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `make` | No |
| **G.722** | ⚠️ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `make` | No |
| **G.723.1** | ❌ | ❌ | ❌ | ❌ | ❌ | `make` | No |
| **G.726** | ⚠️ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `cmake` | No |
| **G.729** | ❌ | ❌ | ❌ | ❌ | ❌ | `make` | No |
| **G.729.1** | ❌ | ❌ | ❌ | ❌ | ❌ | `make` | No |
| **LC3** | ⚠️ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `make` | No |
| **LC3plus** | ⚠️ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `make` | No |
| **IVAS** | ✅ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `make` | No |
| **Opus** | 🔧 | 🔧 | 🔧 | 🔧 | 📦 | `autotools` | Windows only |
| **SBC/mSBC** | ✅ | ✅¹ | ✅¹ | ✅¹ | 🔧 | `make` | No |

¹ *Not yet tested on these platforms, but no known blockers — the build system is portable.*

### Codec details

#### ✅ Fully working (build + encode/decode verified on Linux x86_64)

| Codec | Source | Sample rates | Bitrates | Notes |
|-------|--------|-------------|----------|-------|
| **AMR** | 3GPP TS 26.104 | 8 kHz | 4.75–12.2 kbps (9 modes) | GCC Makefile |
| **AMR-WB** | 3GPP TS 26.204 | 16 kHz | 6.6–23.85 kbps (9 modes) | GCC Makefile |
| **AMBE/IMBE** | arancormonk/mbelib-neo (git) | 8 kHz | 2.4–4.4 kbps speech (3.6–7.2 kbps channel) | cmake build; library API, not CLI tools. AMBE 3600x2400/2450 + IMBE 7200x4400/7100x4400 |
| **Codec 2** | drowe67/codec2 (git) | 8 kHz | 700–3200 bps | cmake build; mode is integer (e.g. `1300`, not `1.3`) |
| **EVS** | 3GPP TS 26.443 | 8–48 kHz | 5.9–128 kbps | 3GPP Makefile; some modes require DTX flag |
| **IVAS** | 3GPP TS 26.258 | 8–48 kHz | 5.9–512 kbps | Immersive audio (mono, stereo, ISM 1–4, SBA/Ambisonics, MASA, MC 5.1–7.1.4, ISM-SBA, ISM-MASA). Builds 6 executables |
| **SBC** | google/libsbc (git) | 16/32/44.1/48 kHz | 64–345 kbps | Does NOT support 8 kHz despite being listed; mSBC mode for HFP |

#### ⚠️ Builds but has runtime issues

| Codec | Issue | Workaround |
|-------|-------|------------|
| **G.722** | Encoder/decoder binaries use `encode`/`decode` subcommands; wrapper may not pass them | CLI wrapper needs fixing |
| **G.726** | Binary (`g726demo`) uses G.711 law + rate format, not `-mode` flag | CLI wrapper needs fixing |
| **LC3** | Shared library (`liblc3.so`) not found at runtime | Set `LD_LIBRARY_PATH` or rebuild with static linking |
| **LC3plus** | Encode command-line interface needs verification | Under investigation |

#### 🔧 Needs extra build tools

| Codec | Required tools | Notes |
|-------|---------------|-------|
| **Opus** | `autoconf`, `automake`, `libtool`, `pkg-config` | Source build on Linux/macOS; Windows gets pre-built `opus-tools` from Mozilla. Note: libopus source only builds `opus_demo`, not `opusenc`/`opusdec` — opus-tools source is needed separately |

#### ❌ Not working (source/build issues)

| Codec | Issue |
|-------|-------|
| **G.723.1** | ITU-T source download URL may serve a ZIP with unexpected directory layout. The openitu/STL fallback doesn't include the G.723.1 reference implementation. |
| **G.729** | Similar source access issues. G.729 Annex A comes as a ZIP with GCC Makefiles, but provider needs path adjustments. |
| **G.729.1** | Reference requires `src/` and `workspace/` directories co-located. Build fails if directory structure isn't preserved during extraction. |

### What "Auto-build" means

Run `audio-codecs setup <codec>` and the toolkit:
1. Downloads the official SDO reference source (ZIP, tarball, or git clone)
2. Compiles the encoder/decoder binaries with your system C compiler
3. Installs them to `~/.cache/audio-codecs-suite/<codec>/<platform>/bin/`

No manual steps required. After setup, encode/decode work immediately.

### Build requirements

**Minimal (most codecs):**
- `gcc` or `clang`
- `make`
- `git` (for GitHub-hosted sources: LC3, LC3plus, SBC, Codec 2, G.722)

**Additional for some codecs:**
- `cmake` — Codec 2, G.726
- `autoconf` + `automake` + `libtool` + `pkg-config` — Opus (Linux/macOS source build)

**Pre-built only (no compiler needed):**
- Opus on Windows (opus-tools ZIP from Mozilla)

### Known issues

- **G.723.1 / G.729 / G.729.1**: Source download from ITU-T has layout/availability issues. These codecs cannot be set up automatically.
- **LC3**: The `elc3`/`dlc3` binaries link against `liblc3.so` at runtime. The shared library is built in the source tree but not in a standard library path. Either set `LD_LIBRARY_PATH` or rebuild with `LD_LIBRARY_PATH` set.
- **G.722**: The encoder/decoder binaries expect `encode` or `decode` as the first argument (e.g. `g722_encoder encode input output`). The Python wrapper may not pass this subcommand.
- **G.726**: The `g726demo` binary uses a law+rate CLI format (e.g. `g726demo A load 32 input output`), not a `-mode` flag. The Python wrapper needs alignment.
- **Opus**: `libopus` only builds `opus_demo`, not `opusenc`/`opusdec`. Those come from the separate `opus-tools` package. The provider currently downloads libopus source only.
- **SBC**: The `esbc` binary does **not** support 8 kHz sample rate. Valid rates: 16, 32, 44.1, 48 kHz. The codec wrapper lists 8 kHz incorrectly.
- **EVS**: Mode SC-VBR 5.9 kbps requires DTX enabled. Bandwidth-specific modes (NB/WB/SWB/FB) require bitrate within the mode's valid range.
- **IVAS**: Mono decode uses EVS mode (`-evs` flag) internally — the reference code segfaults when using `MONO` OutputConf with EVS-mono bitstreams. ISM, MASA, ISM-SBA, ISM-MASA formats require metadata files for encoding.

## Requirements

- Python 3.13+
- C compiler (gcc/clang) for building reference implementations
- `git` for cloning GitHub sources (LC3, LC3plus, Opus, SBC, Codec 2)
- `make` or `cmake` depending on the codec
- No `curl` required — all downloads use Python stdlib

## License

MIT — see LICENSE file.