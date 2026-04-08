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

| Codec | Standard | Download method | Build tool | Source | Notes |
|-------|----------|----------------|------------|--------|-------|
| AMR | 3GPP TS 26.104 Rel-15 | urllib (Python stdlib) | `make` | v15.2.0 (26104-j00.zip) | |
| AMR-WB | 3GPP TS 26.204 Rel-15 | urllib (Python stdlib) | `make` | v15.2.0 (26204-j00.zip) | |
| Codec 2 | — (open-source) | `git clone` GitHub | `cmake` | drowe67/codec2 v1.2.0 | |
| EVS | 3GPP TS 26.443 Rel-17 | urllib (Python stdlib) | `make` | v17.1.0 (26443-j00.zip) | |
| G.722 | ITU-T G.722 (2012) | `git clone` GitHub | `cmake` + `make` | sippy/libg722 (git HEAD) | CLI wrapper |
| G.723.1 | ITU-T G.723.1 (05/2006) | `git clone` GitHub (STL) | `cmake` | ITU-T STL 2024 (G.191 05/2024) | openitu/STL |
| G.726 | ITU-T G.726 (12/1990) | `git clone` GitHub (STL) | `cmake` | ITU-T STL 2024 (G.191 05/2024) | openitu/STL |
| G.729 | ITU-T G.729 Annex A (11/2000) | `git clone` GitHub (STL) | `cmake` | ITU-T STL 2024 (G.191 05/2024) | openitu/STL |
| G.729.1 | ITU-T G.729.1 (05/2006) | `git clone` GitHub (STL) | `cmake` | ITU-T STL 2024 (G.191 05/2024) | openitu/STL |
| LC3 | Bluetooth SIG LC3 (2020) | `git clone` GitHub | `make` | google/liblc3 v1.1.0 | |
| LC3plus | ETSI TS 103 634 v1.5.1 | `git clone` GitHub | `make` | arkq/LC3plus (git HEAD) | |
| Opus | IETF RFC 6716 (09/2012) | urllib or source | `autotools` | Xiph libopus 1.6.1 (01/2026) | Pre-built for Windows |
| SBC/mSBC | Bluetooth SIG SBC (2004) | `git clone` GitHub | `cmake` | google/libsbc (git HEAD) | |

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