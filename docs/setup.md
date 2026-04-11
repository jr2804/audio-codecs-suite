# Installation & Setup

## Requirements

- Python 3.13+
- C compiler (`gcc` or `clang`)
- Build tools: `make`, `cmake`, or both depending on codec
- Network access to download reference implementations

## Install the package

```bash
pip install audio-codecs-suite
```

## Set up codecs

The toolkit downloads and builds official SDO reference implementations. Each codec needs to be set up once before use.

```bash
# Set up a single codec
audio-codecs setup amr

# Set up all supported codecs (continues on individual failures)
audio-codecs setup --all

# Check which codecs are installed
audio-codecs status
```

### Per-codec requirements

| Codec | Standard | Source | Build tool | Linux | macOS | Windows | Runtime status |
|-------|----------|--------|------------|:-----:|:-----:|:-------:|----------------|
| AMR | 3GPP TS 26.104 Rel-15 | 3GPP HTTPS ZIP | `make` | ✅ | ✅¹ | 🔧 | ✅ Builds & runs |
| AMR-WB | 3GPP TS 26.204 Rel-15 | 3GPP HTTPS ZIP | `make` | ✅ | ✅¹ | 🔧 | ✅ Builds & runs |
| AMBE/IMBE | DVSI (open-source mbelib-neo) | GitHub `git clone` | `cmake` | ✅ | ✅¹ | 🔧 | ✅ Builds & runs (AMBE+IMBE modes) |
| Codec 2 | — (open-source) | GitHub `git clone` | `cmake` | ✅ | ✅¹ | 🔧 | ✅ Builds & runs |
| EVS | 3GPP TS 26.443 Rel-17 | 3GPP HTTPS ZIP | `make` | ✅ | ✅¹ | 🔧 | ✅ Builds & runs |
| G.722 | ITU-T G.722 | GitHub `git clone` | `make` | ⚠️ | ✅¹ | 🔧 | ⚠️ Builds, wrapper needs fixing |
| G.723.1 | ITU-T G.723.1 | ITU-T HTTPS ZIP | `make` | ❌ | ❌ | ❌ | ❌ Source issues |
| G.726 | ITU-T G.726 | GitHub `git clone` | `cmake` | ⚠️ | ✅¹ | 🔧 | ⚠️ Builds, wrapper needs fixing |
| G.729 | ITU-T G.729 Annex A | ITU-T HTTPS ZIP | `make` | ❌ | ❌ | ❌ | ❌ Source issues |
| G.729.1 | ITU-T G.729.1 | ITU-T HTTPS ZIP | `make` | ❌ | ❌ | ❌ | ❌ Source issues |
| LC3 | Bluetooth SIG LC3 | GitHub `git clone` | `make` | ⚠️ | ✅¹ | 🔧 | ⚠️ Shared lib path issue |
| LC3plus | ETSI TS 103 634 | GitHub `git clone` | `make` | ⚠️ | ✅¹ | 🔧 | ⚠️ Under investigation |
| IVAS | 3GPP TS 26.258 Rel-17 | 3GPP HTTPS ZIP | `make` | ✅ | ✅¹ | 🔧 | ✅ Builds & runs (6 executables) |
| Opus | IETF RFC 6716 | HTTPS tarball / pre-built | `autotools` | 🔧 | 🔧 | 📦 | 🔧 Needs opus-tools source |
| SBC/mSBC | Bluetooth SIG SBC | GitHub `git clone` | `make` | ✅ | ✅¹ | 🔧 | ✅ Builds & runs (16–48 kHz) |

**Runtime status:** ✅ Fully working · ⚠️ Builds but wrapper/runtime issues · 🔧 Needs extra deps · 📦 Pre-built only · ❌ Not working

¹ Not yet tested but no known blockers.

### Platform-specific notes

#### Linux

All codecs build with `gcc` + `make`. For Codec 2 and G.726, also install `cmake`:

```bash
apt install build-essential cmake git   # Debian/Ubuntu
```

For Opus from source, also install autotools:

```bash
apt install autoconf automake libtool pkg-config
```

#### macOS

```bash
xcode-select --install   # provides gcc/clang + make
brew install cmake        # for Codec 2 and G.726
```

#### Windows

- **Opus**: Pre-built binaries downloaded automatically (opus-tools from Mozilla).
- **Other codecs**: Require a GCC-compatible environment (MSYS2/MinGW or WSL). The 3GPP/ETSI Makefiles use GCC flags. Native MSVC support is not yet implemented.
- The `makefile.gcc` files used by AMR, AMR-WB, EVS should work under MSYS2.

### Pre-built binary availability

Currently, **only Opus on Windows** ships pre-built binaries. All other codecs require source compilation.

| Codec | Pre-built binaries available? |
|-------|------------------------------|
| AMR | No — compile from 3GPP source |
| AMR-WB | No — compile from 3GPP source |
| Codec 2 | No — compile from GitHub source |
| AMBE/IMBE | No — compile from GitHub (arancormonk/mbelib-neo) |
| EVS | No — compile from 3GPP source |
| G.722 | No — compile from GitHub source |
| G.723.1 | N/A — not working |
| G.726 | No — compile from ITU-T STL source via cmake |
| G.729 | N/A — not working |
| G.729.1 | N/A — not working |
| LC3 | No — compile from GitHub (google/liblc3) |
| LC3plus | No — compile from GitHub (arkq/LC3plus) |
| IVAS | No — compile from 3GPP source |
| Opus | **Windows only** — pre-built opus-tools from Mozilla; Linux/macOS need source build |
| SBC/mSBC | No — compile from GitHub (google/libsbc) |

> **Note:** The `PREBUILT_URLS` field exists in all providers but is currently only populated for Opus on Windows. Contributing pre-built binaries for additional platforms is welcome.

### Which codecs to set up?

For a quick start with the most reliable codecs:

```bash
# Recommended (fully working, auto-build with gcc + make)
audio-codecs setup amr amr-wb evs ivas sbc

# Add if cmake is available
audio-codecs setup codec2

# These build but may have CLI wrapper issues (G.722, G.726, LC3, LC3plus)
audio-codecs setup g722 g726 lc3 lc3plus

# Opus needs autotools (Linux/macOS)
audio-codecs setup opus

# Skip (known issues)
# g723, g729, g7291
```

## Binary cache location

Built binaries are stored in:

```
~/.cache/audio-codecs-suite/<codec-name>/<platform>/bin/
```

For example, on Linux x86_64:

```
~/.cache/audio-codecs-suite/amr/linux-x86_64/bin/encoder
~/.cache/audio-codecs-suite/amr/linux-x86_64/bin/decoder
```

### Custom cache directory

```bash
audio-codecs --cache-dir /path/to/cache setup --all
```

Or in Python:

```python
from audio_codecs_suite.config import CodecConfig
config = CodecConfig(cache_dir=Path("/my/cache"))
```

## Verifying installation

```bash
audio-codecs list
```

Expected output:

```
┌─────────┬───────────┐
│ Codec   │ Installed │
├─────────┼───────────┤
│ amr     │ ✓         │
│ amr-wb  │ ✓         │
│ evs     │ ✓         │
│ g722    │ ✓         │
│ lc3plus │ ✓         │
└─────────┴───────────┘
```

## Troubleshooting

### Missing compiler

```
Error: Prerequisites not met for codec 'amr'
```

Install `gcc` or `clang`. On Debian/Ubuntu: `apt install build-essential`. On macOS: `xcode-select --install`.

### Network restrictions

If direct download fails, check firewall/proxy settings. The 3GPP FTP servers require HTTPS.

### Build failures

Each codec's build log is emitted to stderr. For detailed diagnostics:

```bash
audio-codecs setup amr --verbose
```
