# Installation & Setup

## Requirements

- **Python 3.13+**
- **C compiler** — `gcc` or `clang` (Linux/macOS), MinGW-GCC (Windows)
- **Build tools** — `make` and/or `cmake` depending on codec
- **Network access** — to download reference implementations

## Install the package

```bash
git clone https://github.com/jr2804/audio-codecs-suite.git
cd audio-codecs-suite
uv sync
```

## Set up codecs

The toolkit **automatically** downloads and builds official SDO reference implementations. Each codec needs to be set up once before use.

The setup flow for each codec is:

1. **Check if already installed** — skip if binaries exist in cache
2. **Download** the source archive (or clone the repository)
3. **Check for pre-built binaries** — if the archive contains platform-native executables (e.g., `.exe` on Windows), use them directly
4. **Build from source** — if no pre-built binaries are found, compile using the detected toolchain

```bash
# Set up a single codec
audio-codecs setup amr

# Set up all supported codecs (continues on individual failures)
audio-codecs setup --setup-all

# Check which codecs are installed
audio-codecs status
```

## Per-codec platform support

### Overview

| Codec | Executables | Source | Build | Linux | macOS | Windows |
|-------|-------------|--------|-------|:-----:|:-----:|:-------:|
| **AMR** | `encoder`, `decoder` | 3GPP TS 26.104 ZIP | `make` | ✅ | ✅¹ | MinGW |
| **AMR-WB** | `encoder`, `decoder` | 3GPP TS 26.204 ZIP | `make` | ✅ | ✅¹ | MinGW |
| **Codec 2** | `c2enc`, `c2dec` | GitHub (drowe67/codec2) | `cmake` | ✅ | ✅¹ | MinGW |
| **EVS** | `EVS_cod`, `EVS_dec` | 3GPP TS 26.443 ZIP | `make` | ✅ | ✅¹ | MinGW |
| **G.718** | `vbr_enc`, `vbr_dec` | ITU-T G.718 ZIP | `make` | ✅ | ✅¹ | 📦\*+MinGW |
| **G.719** | `encoder`, `decoder` | ITU-T G.719 ZIP | `make` | ✅ | ✅¹ | MinGW |
| **G.722** | `g722_encoder`, `g722_decoder` | GitHub (ivanrad/getm) | `make` | ✅ | ✅¹ | MinGW |
| **G.722.1** | `g7221_encoder`, `g7221_decoder` | ITU-T G.722.1 ZIP | `make` | ✅ | ✅¹ | MinGW |
| **G.723.1** | `coder`, `decoder` | ITU-T G.723.1 ZIP | `make` | ✅ | ✅¹ | MinGW |
| **G.726** | `g726demo` | GitHub (openitu/STL) | `cmake` | ✅ | ✅¹ | MinGW |
| **G.729** | `coder`, `decoder` | ITU-T G.729 ZIP | `make` | ✅ | ✅¹ | MinGW |
| **G.729.1** | `encoder`, `decoder` | ITU-T G.729.1 ZIP | `make` | ✅ | ✅¹ | 📦+MinGW |
| **IMBE** | `wav2ambe`, `ambe2wav` | GitHub (g4klx/imbe_vocoder + AMBETools) | `make` | ✅ | ✅¹ | MinGW² |
| **IVAS** | `IVAS_cod`, `IVAS_dec` + 4 utilities | 3GPP TS 26.258 ZIP | `make` | ✅ | ✅¹ | MinGW |
| **LC3** | `elc3`, `dlc3` | GitHub (google/liblc3) | `make` | ✅ | ✅¹ | MinGW |
| **LC3plus** | `LC3plus` | GitHub (arkq/LC3plus) | `make` | ✅ | ✅¹ | MinGW |
| **MP3** | `lame`, `mpg123` | SourceForge / mpg123.de | `configure/make` | ✅ | ✅ | 📦 |
| **Opus** | `opusenc`, `opusdec` | Xiph.org / Mozilla | `autotools` | ✅ | ✅ | 📦 |
| **SBC/mSBC** | `esbc`, `dsbc` | GitHub (google/libsbc) | `make` | ✅ | ✅¹ | MinGW |

**Legend:**

- ✅ Builds & runs from source
- 📦 Pre-built binaries available (downloaded automatically, no compiler needed)
- 📦+MinGW Pre-built binaries available on Windows; falls back to MinGW build on other platforms or if pre-built binaries are missing
- MinGW = Requires MinGW/GCC toolchain on Windows (see [Windows setup](#windows))
- ✅¹ Not yet tested on this platform but no known blockers
- MinGW² = Also requires `libsndfile` development headers (see [IMBE section](#imbe-build-dependency))

### Pre-built Windows binaries

Some codec archives ship pre-built Windows executables. The setup process detects and uses them automatically — **no manual steps required**.

| Codec | Pre-built Windows binaries | Notes |
|-------|:-------------------------:|-------|
| **G.718** | ✅ `vbr_enc.exe`, `vbr_dec.exe` | Included in ITU-T ZIP Part 1 (`bin_gcc/` or `bin_msvc/`) — NB + WB only\* |
| **G.729.1** | ✅ `encoder.exe`, `decoder.exe` | Included in ITU-T ZIP under `Release/` (fixed-point) |
| **MP3 (LAME)** | ✅ `lame.exe` | Downloaded from SourceForge/Rarewares |
| **MP3 (mpg123)** | ✅ `mpg123.exe` | Downloaded from mpg123.de |
| **Opus** | ✅ `opusenc.exe`, `opusdec.exe` | Downloaded from Mozilla (opus-tools) |
| All others | ❌ Source only | Built automatically with MinGW/GCC |

For codecs without pre-built binaries, the setup process downloads the source code and compiles it using the MinGW/GCC toolchain. This is handled transparently — just ensure the build prerequisites are installed.

\* **G.718 caveat:** The pre-built Part 1 binaries support NB (8 kHz) and WB (16 kHz) modes only. SWB (32 kHz / Annex B) requires building Part 3 from source with MinGW/GCC. When no compiler is available, the setup process uses the Part 1 binaries as a fallback — NB and WB modes will work, but 32 kHz encoding will fail with an error.

> **Why no pre-built SDO binaries for most codecs?** 3GPP and ITU-T distribute **source code only** (ANSI C with GCC Makefiles). They do not ship compiled executables. The reference code is designed for integration into implementations, not end-user distribution. G.718 and G.729.1 are exceptions — their ITU-T archives include pre-built Windows binaries alongside the source code.

## Platform-specific setup guides

### Linux

All codecs build with `gcc` + `make`. For some codecs, also install `cmake`:

```bash
# Debian/Ubuntu
apt install build-essential cmake git
apt install libsndfile1-dev   # for IMBE CLI tools

# For Opus from source (autotools build)
apt install autoconf automake libtool pkg-config
```

### macOS

```bash
xcode-select --install   # provides clang + make
brew install cmake        # for Codec 2 and G.726
```

Opus tools are also available via Homebrew:

```bash
brew install opus-tools
```

If `opusenc`/`opusdec` are found on `PATH` (e.g., from Homebrew), the setup process will use them directly instead of building from source.

### Windows

#### Setup flow on Windows

1. **Pre-built binaries** — For codecs that ship Windows executables (Opus, MP3, G.718, G.729.1), the setup process downloads the archive and extracts the `.exe` files automatically. No compiler needed.
2. **Build from source** — For all other codecs, you need a MinGW/GCC toolchain. The recommended setup is MSYS2 with MinGW.

> **MSVC support:** Building with the Microsoft Visual C++ compiler is **for further study**. Some cmake-based projects (Codec 2, G.726, LC3) may work with MSVC, but this has not been tested. The primary supported Windows toolchain is MinGW/GNU.

#### Option A: Pre-built binaries only (no compiler needed)

```powershell
# Opus — pre-built binaries downloaded automatically
audio-codecs setup opus

# MP3 — pre-built binaries downloaded automatically
audio-codecs setup mp3

# G.729.1 — pre-built Windows binaries extracted from ITU archive
audio-codecs setup g7291

# G.718 — pre-built Part 1 binaries (NB + WB only; SWB needs MinGW build)
audio-codecs setup g718
audio-codecs setup g7291
```

#### Option B: winlibs MinGW (recommended, standalone)

The [winlibs](https://winlibs.com/) project provides a self-contained MinGW/GNU toolchain — no MSYS2 installation needed. Includes GCC 15.2, GNU Make, CMake, and all other tools needed to build every codec.

If you use [mise](https://mise.jdx.dev), it's a one-liner:

```bash
mise setup-mingw
```

Or install manually:

1. Download `winlibs-x86_64-posix-seh-gcc-...-ucrt-...zip` from [winlibs releases](https://github.com/brechtsanders/winlibs_mingw/releases)
2. Extract to a permanent location (e.g., `C:\mingw`)
3. Add the `mingw64\bin` directory to your `PATH`

Then run setup from any terminal (PowerShell, CMD, etc.):

```powershell
audio-codecs setup --setup-all
```

#### Option C: MSYS2/MinGW (alternative)

To compile all codecs from source using MSYS2:

1. Install [MSYS2](https://www.msys2.org/)
2. Open the **MSYS2 UCRT64** terminal and install build tools:

```bash
pacman -S mingw-w64-ucrt-x86_64-gcc mingw-w64-ucrt-x86_64-make cmake git
pacman -S mingw-w64-ucrt-x86_64-libsndfile   # for IMBE CLI tools
```

3. Run `audio-codecs setup` from within the MSYS2 terminal so the GCC toolchain is on `PATH`:

```bash
# All codecs that build with make + GCC
audio-codecs setup amr amr-wb evs ivas sbc g7221 g719 imbe g722 g723 g729

# cmake-based codecs (need cmake installed in MSYS2)
audio-codecs setup codec2 g726

# Codecs with pre-built binaries (also work without compiler)
audio-codecs setup opus mp3 g718 g7291

# Or set up everything
audio-codecs setup --setup-all
```

The 3GPP reference code (`makefile.gcc` used by AMR, AMR-WB, EVS, IVAS) compiles under MinGW without modification — it is standard ANSI C.

#### Option D: WSL (Windows Subsystem for Linux)

If you have WSL installed, the Linux instructions apply directly inside the WSL environment. Binaries built under WSL are Linux ELF executables and are stored under the WSL filesystem's cache directory.

#### Executable naming on Windows

On Windows, all executables require the `.exe` suffix. The toolkit handles this automatically — when looking for `lame`, it checks for both `lame` and `lame.exe`.

### Using externally installed binaries

If codec binaries are already on the system `PATH` (e.g., installed via Homebrew on macOS, or via `winget`/`choco`/`scoop` on Windows), the toolkit will detect them automatically and skip the setup step.

```powershell
# Windows package managers for MP3 tools
winget install mpg123
winget install LAME

# Or
choco install lame mpg123

# Or
scoop install lame mpg123
```

## Binary cache location

Built or extracted binaries are stored in:

| Platform | Path |
|----------|------|
| Linux | `~/.cache/audio-codecs-suite/<codec>/<platform>/bin/` |
| macOS | `~/Library/Caches/audio-codecs-suite/<codec>/<platform>/bin/` |
| Windows | `%LOCALAPPDATA%\audio-codecs-suite\<codec>\<platform>\bin\` |

The `<platform>` directory is auto-detected (e.g., `linux-x86_64`, `macos-arm64`, `windows-x86_64`).

### Custom cache directory

```bash
audio-codecs --cache-dir /path/to/cache setup --setup-all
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

Expected output (example with all 20 codecs installed):

```text
┌─────────┬───────────┐
│ Codec   │ Installed │
├─────────┼───────────┤
│ amr     │ ✓         │
│ amr-wb  │ ✓         │
│ codec2  │ ✓         │
│ evs     │ ✓         │
│ g718    │ ✓         │
│ g719    │ ✓         │
│ g722    │ ✓         │
│ g7221   │ ✓         │
│ g723    │ ✓         │
│ g726    │ ✓         │
│ g729    │ ✓         │
│ g7291   │ ✓         │
│ imbe    │ ✓         │
│ ivas    │ ✓         │
│ lc3     │ ✓         │
│ lc3plus │ ✓         │
│ mp3     │ ✓         │
│ opus    │ ✓         │
│ sbc     │ ✓         │
└─────────┴───────────┘
```

## Troubleshooting

### Missing compiler

```text
Error: Prerequisites not met for codec 'amr'
```

Install a C compiler. On Debian/Ubuntu: `apt install build-essential`. On macOS: `xcode-select --install`. On Windows: install [MSYS2](https://www.msys2.org/) with MinGW, or use codecs that have pre-built binaries.

### Network restrictions

If direct download fails, check firewall/proxy settings. Downloads use HTTPS. The 3GPP and ITU-T servers are publicly accessible.

### Build failures

Each codec's build log is emitted to stderr. For detailed diagnostics:

```bash
audio-codecs setup amr --verbose
```

### Windows: "Prerequisites not met"

If you see this for codecs that require building from source, make sure you're running `audio-codecs setup` from within the **MSYS2 UCRT64** terminal (not PowerShell or CMD). Verify that GCC is on your PATH:

```bash
gcc --version
make --version
```

For codecs with pre-built binaries (Opus, MP3, G.718, G.729.1), no compiler is needed — they work from any terminal.

### IMBE build dependency

IMBE (via g4klx/AMBETools) requires the **libsndfile** development headers at build time. This is the only codec with a library dependency beyond the standard C library.

| Platform | Install command |
|----------|----------------|
| **Linux (Debian/Ubuntu)** | `sudo apt install libsndfile1-dev` |
| **Linux (Fedora/RHEL)** | `sudo dnf install libsndfile-devel` |
| **Linux (Arch)** | `sudo pacman -S libsndfile` |
| **macOS** | `brew install libsndfile` |
| **Windows (MSYS2)** | `pacman -S mingw-w64-ucrt-x86_64-libsndfile` |
| **Windows (winlibs)** | Not included — use MSYS2 or install separately |
