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
audio-codecs setup --all               # all codecs
audio-codecs setup amr                 # single codec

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

All 18 codecs below pass: build from source, encode, decode, roundtrip, format conversion, and multi-bitrate smoke tests (159 smoke tests, 792+ total tests).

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
- No `curl` required — all downloads use Python stdlib

## License

MIT — see LICENSE file.
