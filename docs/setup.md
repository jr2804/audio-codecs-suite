# Installation & Setup

## Requirements

- Python 3.13+
- C compiler (`gcc` or `clang`) — or pre-built binaries for your platform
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

## Per-codec platform support

### Source build status

All codecs compile from official SDO reference C code. The table below shows build and runtime status per platform.

| Codec | Executables | Source | Build | Linux | macOS | Windows |
|-------|-------------|--------|-------|:-----:|:-----:|:-------:|
| **AMR** | `encoder`, `decoder` | 3GPP TS 26.104 ZIP | `make` | ✅ | ✅¹ | MSYS2 |
| **AMR-WB** | `encoder`, `decoder` | 3GPP TS 26.204 ZIP | `make` | ✅ | ✅¹ | MSYS2 |
| **Codec 2** | `c2enc`, `c2dec` | GitHub (drowe67/codec2) | `cmake` | ✅ | ✅¹ | ✅² |
| **EVS** | `EVS_cod`, `EVS_dec` | 3GPP TS 26.443 ZIP | `make` | ✅ | ✅¹ | MSYS2 |
| **G.722** | `g722_encoder`, `g722_decoder` | GitHub (ivanrad/getm) | `make` | ✅ | ✅¹ | MSYS2 |
| **G.722.1** | `g7221_encoder`, `g7221_decoder` | ITU-T G.722.1 ZIP | `make` | ✅ | ✅¹ | MSYS2 |
| **G.718** | `vbr_enc`, `vbr_dec` | ITU-T G.718 ZIP | `make` | ✅ | ✅¹ | MSYS2 |
| **G.719** | `encoder`, `decoder` | ITU-T G.719 ZIP | `make` | ✅ | ✅¹ | MSYS2 |
| **G.723.1** | `coder`, `decoder` | ITU-T G.723.1 ZIP | `make` | ✅ | ✅¹ | MSYS2 |
| **G.726** | `g726demo` | GitHub (alanrogers53/G726) | `cmake` | ✅ | ✅¹ | MSYS2 |
| **G.729** | `coder`, `decoder` | ITU-T G.729 ZIP | `make` | ✅ | ✅¹ | MSYS2 |
| **G.729.1** | `encoder`, `decoder` | ITU-T G.729.1 ZIP | `make` | ✅ | ✅¹ | MSYS2 |
| **IMBE** | `wav2ambe`, `ambe2wav` | GitHub (g4klx/imbe_vocoder + AMBETools) | `make` | ✅ | ✅¹ | MSYS2 |
| **IVAS** | `IVAS_cod`, `IVAS_dec` + 4 utilities | 3GPP TS 26.258 ZIP | `make` | ✅ | ✅¹ | MSYS2 |
| **LC3** | `elc3`, `dlc3` | GitHub (google/liblc3) | `make` | ✅ | ✅¹ | ✅² |
| **LC3plus** | `LC3plus` | GitHub (arkq/LC3plus) | `make` | ✅ | ✅¹ | ✅² |
| **MP3** | `lame`, `mpg123` | SourceForge / mpg123.de | `configure/make` | ✅ | ✅ | 📦 |
| **Opus** | `opusenc`, `opusdec` | Xiph.org tarball | `autotools` / pre-built | ✅ | ✅¹ | 📦 |
| **SBC/mSBC** | `esbc`, `dsbc` | GitHub (google/libsbc) | `make` | ✅ | ✅¹ | MSYS2 |

**Legend:** ✅ Builds & runs · 📦 Pre-built binaries available (no compiler needed) · MSYS2 = Requires MSYS2/MinGW on Windows · ✅¹ Not yet tested but no known blockers · ✅² cmake-based, should build natively with MSVC or MinGW

### Pre-built binary availability

Several codec tools ship official Windows binaries — **no compiler required**.

| Codec | Pre-built Windows binaries? | Source |
|-------|----------------------------|--------|
| **Opus** | ✅ Yes — `opusenc.exe`, `opusdec.exe` | Mozilla opus-tools (downloaded automatically) |
| **MP3 (LAME)** | ✅ Yes — `lame.exe` | SourceForge / Rarewares (Windows builds since 3.100) |
| **MP3 (mpg123)** | ✅ Yes — `mpg123.exe` | mpg123.de official win32/win64 builds |
| **SBC** | ✅ Reference binaries — Windows-only from Bluetooth SIG A2DP test spec | Bluetooth SIG |
| **Codec 2** | ⚠️ No official binary — but cmake build works with MSVC/MinGW | Build from source |
| **LC3** | ⚠️ No official binary — cmake/make build works with MinGW | Build from source |
| **LC3plus** | ⚠️ No official binary — make build works with MinGW | Build from source |
| **AMR** | ❌ No — 3GPP source code only (ANSI C, GCC Makefiles) | MSYS2 required |
| **AMR-WB** | ❌ No — 3GPP source code only | MSYS2 required |
| **EVS** | ❌ No — 3GPP source code only | MSYS2 required |
| **G.722** | ❌ No — source only | MSYS2 required |
| **G.722.1** | ❌ No — ITU-T source only | MSYS2 required |
| **G.723.1** | ❌ No — ITU-T source only | MSYS2 required |
| **G.726** | ❌ No — source only | MSYS2 required |
| **G.729** | ❌ No — ITU-T source only | MSYS2 required |
| **G.729.1** | ❌ No — ITU-T source only | MSYS2 required |
| **IVAS** | ❌ No — 3GPP source only | MSYS2 required |

> **Why no pre-built SDO binaries?** 3GPP and ITU-T distribute **source code only** (ANSI C with GCC Makefiles). They do not ship compiled executables. The reference code is designed for integration into implementations, not end-user distribution. Windows users need MSYS2/MinGW to compile these. Opus, LAME, and mpg123 are exceptions because they have active open-source communities that publish Windows builds.

### Using pre-built binaries on Windows

If a codec has pre-built binaries available, you can skip the build step by placing the executables directly in the cache directory:

```
%LOCALAPPDATA%\audio-codecs-suite\<codec-name>\windows-x86_64\bin\
```

For example, for Opus:

```
%LOCALAPPDATA%\audio-codecs-suite\opus\windows-x86_64\bin\opusenc.exe
%LOCALAPPDATA%\audio-codecs-suite\opus\windows-x86_64\bin\opusdec.exe
```

For MP3 (LAME + mpg123):

```
%LOCALAPPDATA%\audio-codecs-suite\mp3\windows-x86_64\bin\lame.exe
%LOCALAPPDATA%\audio-codecs-suite\mp3\windows-x86_64\bin\mpg123.exe
```

Opus pre-built binaries are downloaded automatically by `audio-codecs setup opus`. For LAME and mpg123, download the Windows binaries from their official sites and place them in the cache directory, or install them via a package manager:

```powershell
# Using winget
winget install mpg123
winget install LAME

# Using Chocolatey
choco install lame
choco install mpg123

# Using Scoop
scoop install lame mpg123
```

### Using an external binary path

If you already have codec binaries installed (e.g., via Chocolatey, Scoop, or system PATH), the toolkit will detect them automatically if they are on the system `PATH`.

## Platform-specific setup guides

### Linux

All codecs build with `gcc` + `make`. For Codec 2 and G.726, also install `cmake`:

```bash
apt install build-essential cmake git   # Debian/Ubuntu
apt install libsndfile1-dev              # for IMBE CLI tools
```

For Opus from source, also install autotools:

```bash
apt install autoconf automake libtool pkg-config
```

### macOS

```bash
xcode-select --install   # provides gcc/clang + make
brew install cmake        # for Codec 2 and G.726
```

### Windows

#### Option A: Pre-built binaries (recommended for Opus, MP3)

No compiler needed. See [Using pre-built binaries on Windows](#using-pre-built-binaries-on-windows) above.

#### Option B: MSYS2/MinGW (required for SDO codecs)

To compile 3GPP/ITU-T reference code on Windows, install MSYS2 with the MinGW toolchain:

1. Install [MSYS2](https://www.msys2.org/)
2. Open the **MSYS2 UCRT64** terminal and install build tools:

```bash
pacman -S mingw-w64-ucrt-x86_64-gcc mingw-w64-ucrt-x86_64-make cmake git
```

3. Run `audio-codecs setup` from within the MSYS2 terminal so the GCC toolchain is on `PATH`.

The 3GPP reference code (`makefile.gcc` used by AMR, AMR-WB, EVS, IVAS) should compile under MinGW without modification — it is standard ANSI C.

#### Option C: WSL (Windows Subsystem for Linux)

If you have WSL installed, the Linux build instructions apply directly inside the WSL environment. Binaries built under WSL are Linux ELF executables and are stored under the WSL filesystem's cache directory.

#### Executable naming on Windows

On Windows, all executables require the `.exe` suffix. The toolkit handles this automatically — when looking for `lame`, it checks for both `lame` and `lame.exe`.

### Windows codec compatibility matrix

| Codec | Pre-built | MSYS2/MinGW build | Native MSVC | Notes |
|-------|:---------:|:------------------:|:-----------:|-------|
| AMR | — | ✅ `make` + GCC | ❌ | GCC-specific Makefile flags |
| AMR-WB | — | ✅ `make` + GCC | ❌ | Same as AMR |
| Codec 2 | — | ✅ `cmake` | ✅³ | cmake generates MSVC projects |
| EVS | — | ✅ `make` + GCC | ❌ | GCC-specific Makefile flags |
| G.722 | — | ✅ `make` + GCC | ❌ | Simple Makefile |
| G.722.1 | — | ✅ `make` + GCC | ❌ | ITU-T STL code |
| G.723.1 | — | ✅ `make` + GCC | ❌ | ITU-T STL code |
| G.726 | — | ✅ `cmake` | ✅³ | cmake generates MSVC projects |
| G.729 | — | ✅ `make` + GCC | ❌ | ITU-T STL code |
| G.729.1 | — | ✅ `make` + GCC | ❌ | ITU-T STL code |
| IVAS | — | ✅ `make` + GCC | ❌ | Large codebase, GCC flags |
| LC3 | — | ✅ `cmake`/`make` | ✅³ | google/liblc3 is portable C |
| LC3plus | — | ✅ `make` + GCC | ❌ | ETSI reference code |
| **MP3 (LAME)** | ✅ | ✅ `configure/make` | ❌ | Official Windows binaries available |
| **MP3 (mpg123)** | ✅ | ✅ `configure/make` | ❌ | Official Windows binaries available |
| **Opus** | ✅ | ✅ `autotools` | ❌ | Mozilla pre-built downloaded automatically |
| SBC/mSBC | — | ✅ `make` + GCC | ❌ | google/libsbc |

³ cmake-based projects can generate MSVC solution files with `cmake -G "Visual Studio 17 2022" ..` but this is not yet tested.

### Which codecs to set up?

#### Linux / macOS (full build)

```bash
# Recommended — fully working, auto-build with gcc + make
audio-codecs setup amr amr-wb evs ivas sbc g7221 imbe mp3

# Add if cmake is available
audio-codecs setup codec2

# ITU-T codecs (all working)
audio-codecs setup g722 g723 g726 g729 g7291

# Bluetooth / ETSI codecs
audio-codecs setup lc3 lc3plus

# Opus (autotools on Linux/macOS)
audio-codecs setup opus
```

#### Windows (pre-built only)

```powershell
# Opus — automatic pre-built download
audio-codecs setup opus

# MP3 — place lame.exe and mpg123.exe in cache dir, or install via package manager
audio-codecs setup mp3
```

#### Windows (MSYS2 — full build)

```bash
# All codecs that build with make + GCC
audio-codecs setup amr amr-wb evs ivas sbc g7221 imbe g722 g723 g729 g7291

# cmake-based codecs (need cmake installed in MSYS2)
audio-codecs setup codec2 g726
```

## Binary cache location

Built binaries are stored in:

| Platform | Path |
|----------|------|
| Linux | `~/.cache/audio-codecs-suite/<codec>/<platform>/bin/` |
| macOS | `~/Library/Caches/audio-codecs-suite/<codec>/<platform>/bin/` |
| Windows | `%LOCALAPPDATA%\audio-codecs-suite\<codec>\<platform>\bin\` |

The `<platform>` directory is auto-detected (e.g., `linux-x86_64`, `macos-arm64`, `windows-x86_64`).

For example, on Linux x86_64:

```
~/.cache/audio-codecs-suite/amr/linux-x86_64/bin/encoder
~/.cache/audio-codecs-suite/amr/linux-x86_64/bin/decoder
```

On Windows:

```
%LOCALAPPDATA%\audio-codecs-suite\opus\windows-x86_64\bin\opusenc.exe
%LOCALAPPDATA%\audio-codecs-suite\opus\windows-x86_64\bin\opusdec.exe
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
│ g7221   │ ✓         │
│ mp3     │ ✓         │
│ opus    │ ✓         │
│ sbc     │ ✓         │
└─────────┴───────────┘
```

## Troubleshooting

### Missing compiler

```
Error: Prerequisites not met for codec 'amr'
```

Install `gcc` or `clang`. On Debian/Ubuntu: `apt install build-essential`. On macOS: `xcode-select --install`. On Windows: install MSYS2 with MinGW, or use pre-built binaries.

### Network restrictions

If direct download fails, check firewall/proxy settings. The 3GPP FTP servers require HTTPS.

### Build failures

Each codec's build log is emitted to stderr. For detailed diagnostics:

```bash
audio-codecs setup amr --verbose
```

### Windows: "lame.exe not found"

Install LAME via a package manager (`winget install LAME`, `choco install lame`, or `scoop install lame`), or download the Windows binary from [Rarewares](https://www.rarewares.org/mp3-lame-bundle.php) and place `lame.exe` in the cache directory.

### Windows: "mpg123.exe not found"

Download from [mpg123.de/download.shtml](https://mpg123.de/download.shtml) (win64 build), or install via `winget install mpg123` / `choco install mpg123` / `scoop install mpg123`.
