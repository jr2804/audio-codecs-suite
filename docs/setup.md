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

| Codec | Download method | Build tool | Source Version | Notes |
|-------|----------------|------------|----------------|-------|
| AMR | urllib (Python stdlib) | `make` | TS 26.104 v15.2.0 (j00) | Downloads `26104-j00.zip` |
| AMR-WB | urllib (Python stdlib) | `make` | TS 26.204 v15.2.0 (j00) | Downloads `26204-j00.zip` |
| Codec 2 | `git clone` GitHub | `cmake` | codec2 v1.2.0 | Builds `c2enc`/`c2dec` |
| EVS | urllib (Python stdlib) | `make` | TS 26.443 v17.1.0 (j00) | Downloads `26443-j00.zip` |
| G.722 | `git clone` GitHub | `cmake` + `make` | sippy/libg722 (latest) | Builds `libg722` + CLI wrapper |
| G.723.1 | `git clone` GitHub (STL) | `cmake` | ITU-T STL2024 (G.191) | From openitu/STL |
| G.726 | `git clone` GitHub (STL) | `cmake` | ITU-T STL2024 (G.191) | From openitu/STL |
| G.729 | `git clone` GitHub (STL) | `cmake` | ITU-T STL2024 (G.191) | From openitu/STL |
| G.729.1 | `git clone` GitHub (STL) | `cmake` | ITU-T STL2024 (G.191) | From openitu/STL |
| LC3 | `git clone` GitHub | `make` | google/liblc3 v1.1.0 | Builds `elc3`/`dlc3` |
| LC3plus | `git clone` GitHub | `make` | arkq/LC3plus (latest) | Builds floating-point variant |
| Opus | urllib or source | `autotools` | Xiph libopus 1.6.1 | Pre-built for Windows |
| SBC/mSBC | `git clone` GitHub | `cmake` | google/libsbc (latest) | Builds `esbc`/`dsbc` |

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