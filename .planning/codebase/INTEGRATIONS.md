# External Integrations

**Analysis Date:** 2026-05-31

## Integration Model

This package is an **orchestrator**, not a service consumer. It performs no network calls at runtime against APIs and stores no credentials. All "integrations" fall into two categories:

1. **Build-time downloads** of reference C source code from SDO (3GPP, ITU-T) and OSS (GitHub, SourceForge, Mozilla, OSU OSL, mpg123.de) servers, performed by the per-codec providers in `src/audio_codecs_suite/setup/providers/`.
2. **Subprocess invocations** of the resulting native binaries (encoders/decoders) cached under `~/.cache/audio-codecs-suite/<codec>/` — these are the runtime "integrations."

All HTTP downloads go through `niquests` (`pyproject.toml` line 17) via `src/audio_codecs_suite/setup/providers/_download.py`, which enforces `https://` (`_download.py` line 29).

## Subprocess-Invoked Binaries (runtime integration)

**Caller:**
- `src/audio_codecs_suite/core/runners.py` — `run_build_command` and per-codec `subprocess.run` invocations from each module in `src/audio_codecs_suite/codecs/`.

**Codecs orchestrated (19 total, from `src/audio_codecs_suite/codecs/__init__.py` lines 10-29 plus `passthrough`):**

| Codec | Wrapper | Provider | Standards body |
|-------|---------|----------|----------------|
| AMR-NB | `codecs/amr.py` | `setup/providers/amr.py` | 3GPP TS 26.104 |
| AMR-WB | `codecs/amr_wb.py` | `setup/providers/amr_wb.py` | 3GPP TS 26.204 |
| EVS | `codecs/evs.py` | `setup/providers/evs.py` | 3GPP TS 26.443 |
| IVAS | `codecs/ivas.py` | `setup/providers/ivas.py` | 3GPP TS 26.258 |
| G.718 | `codecs/g718.py` | `setup/providers/g718.py` | ITU-T G.718 |
| G.719 | `codecs/g719.py` | `setup/providers/g719.py` | ITU-T G.719 |
| G.722 | `codecs/g722.py` | `setup/providers/g722.py` | ITU-T G.722 (sippy/libg722) |
| G.722.1 | `codecs/g7221.py` | `setup/providers/g7221.py` | ITU-T G.722.1 |
| G.723.1 | `codecs/g723.py` | `setup/providers/itu_codecs.py` | ITU-T G.723.1 |
| G.726 | `codecs/g726.py` | `setup/providers/itu_codecs.py` | ITU-T G.726 (openitu/STL) |
| G.729 | `codecs/g729.py` | `setup/providers/itu_codecs.py` | ITU-T G.729 |
| G.729.1 | `codecs/g729_1.py` | `setup/providers/itu_codecs.py` | ITU-T G.729.1 |
| LC3 | `codecs/lc3.py` | `setup/providers/lc3.py` | Bluetooth SIG (google/liblc3) |
| LC3plus | `codecs/lc3plus.py` | `setup/providers/lc3plus.py` | ETSI TS 103 634 (arkq/LC3plus) |
| Opus | `codecs/opus.py` | `setup/providers/opus.py` | IETF RFC 6716 (Xiph.org) |
| SBC / mSBC | `codecs/sbc.py` | `setup/providers/sbc.py` | Bluetooth SIG (google/libsbc) |
| MP3 | `codecs/mp3.py` | `setup/providers/mp3.py` | MPEG-1/2 Layer III (LAME + mpg123) |
| Codec2 | `codecs/codec2.py` | `setup/providers/codec2.py` | drowe67/codec2 |
| IMBE | `codecs/imbe.py` | `setup/providers/imbe.py` | g4klx/imbe_vocoder + g4klx/AMBETools |
| (passthrough) | `codecs/passthrough.py` | — | identity codec for testing |

## Source Download Locations (build time)

**3GPP — ZIP archives over HTTPS (`niquests`):**
- AMR-NB: `https://www.3gpp.org/ftp/Specs/archive/26_series/26.104/26104-j00.zip` (`setup/providers/amr.py:38`)
- AMR-WB: `https://www.3gpp.org/ftp/Specs/archive/26_series/26.204/26204-j00.zip` (`amr_wb.py:38`)
- EVS: `https://www.3gpp.org/ftp/Specs/archive/26_series/26.443/26443-j00.zip` (`evs.py:39`)
- IVAS: `https://www.3gpp.org/ftp/Specs/archive/26_series/26.258/26258-j20.zip` (`ivas.py:43`)

**ITU-T — ZIP archives via `dologin` URLs (`niquests`):**
- G.718: `https://www.itu.int/rec/dologin.asp?lang=e&id=T-REC-G.718-201101-I!Cor3!SOFT-ZST-E&type=items` (`g718.py:32`)
- G.719: `https://www.itu.int/rec/dologin_pub.asp?...G.719-200806...` (`g719.py:24`)
- G.722.1: `https://www.itu.int/rec/dologin_pub.asp?...G.722.1-200505...` (`g7221.py:21`)
- G.723.1, G.729, G.729.1: corresponding `dologin_pub.asp` URLs in `itu_codecs.py:234`, `:343`, `:436`

**GitHub — `git clone <repo>.git` (requires `git` on PATH):**
- `https://github.com/openitu/STL.git` — used by G.726/G.723.1/G.729/G.729.1 (`itu_codecs.py:128`)
- `https://github.com/sippy/libg722.git` (`g722.py:81`)
- `https://github.com/google/liblc3.git` (`lc3.py:35`)
- `https://github.com/arkq/LC3plus.git` (`lc3plus.py:35`)
- `https://github.com/google/libsbc.git` (`sbc.py:33`)
- `https://github.com/drowe67/codec2.git` (`codec2.py:38`)
- `https://github.com/g4klx/imbe_vocoder.git` and `https://github.com/g4klx/AMBETools.git` (`imbe.py:28-29`)

**Other archives:**
- Opus: `https://ftp.osuosl.org/pub/xiph/releases/opus` plus a Mozilla mirror for opus-tools on Windows (`opus.py:49,55-56`).
- MP3: LAME from SourceForge (`https://sourceforge.net/projects/lame/files/lame/...`), mpg123 from SourceForge plus a Windows binary build from `https://www.mpg123.de/download/win64/...` (`mp3.py:32-33,53`).

**Toolchain bootstrap (Windows only):**
- winlibs MinGW-w64: `https://github.com/brechtsanders/winlibs_mingw/releases/download/15.2.0posix-14.0.0-ucrt-r7/winlibs-x86_64-posix-seh-gcc-15.2.0-mingw-w64ucrt-14.0.0-r7.zip` (`.mise.toml:49`). Note: this single task uses `urllib.request.urlretrieve` (`.mise.toml:67`) because it runs as a mise task before the project is installed.

## Build-Time System Dependencies

**Required on `PATH` (probed by `audio_codecs_suite.setup.platform.detect_compiler` / `detect_build_tools` in `src/audio_codecs_suite/setup/platform.py`):**
- C compiler — `gcc` (preferred, including MinGW), `clang`, or MSVC (`platform.py` lines 74-80).
- `make` — for autotools / Makefile-based codecs (3GPP/ITU-T).
- `cmake` — for CMake-based codecs (LC3, LC3plus, libsbc, libg722, codec2).
- `git` — clones GitHub-hosted sources listed above.
- `pkg-config` — shimmed via `src/audio_codecs_suite/setup/providers/_pkgconfig_shim.sh` when needed.

**Optional:**
- MinGW-w64 (Windows) — auto-installable via `mise run setup-mingw`.

## Data Storage

**Databases:** None.

**File Storage:**
- Local filesystem only.
- Build cache: `~/.cache/audio-codecs-suite/<codec>/` per `AGENTS.md` line 81. Source archives, build trees, and final binaries all live here; nothing is committed to the repo.
- Test cache: `tests/test-cache` (`pyproject.toml` line 52, `cache_dir`).

**Caching:** None beyond the on-disk binary cache above.

## Authentication & Identity

**Auth Provider:** None. The package neither authenticates against any service nor stores credentials. ITU-T and 3GPP downloads are anonymous public HTTPS GETs.

## Monitoring & Observability

**Error Tracking:** None.

**Logs:** Python `logging` module only (no Sentry, no OpenTelemetry, no remote sinks). Rich `Console` is used for CLI output formatting.

## CI/CD & Deployment

**Hosting:** Not applicable — this is a published Python package, not a service.

**CI Pipeline:** No CI workflow files were observed at the repo root during this analysis. The canonical pre-commit gate is local: `mise format -> mise lint -> mise typecheck -> mise test` (`AGENTS.md` line 48).

**Distribution:**
- Wheel built by `hatchling` from `src/audio_codecs_suite/` (`pyproject.toml` line 37).
- Versioned dynamically by `uv-dynamic-versioning` from git tags.

## Webhooks & Callbacks

**Incoming:** None.
**Outgoing:** None.

## Environment Configuration

**Required env vars (runtime):** None.

**Optional env vars:**
- `MINGW_HOME` — overrides MinGW install location for `mise run setup-mingw` (`.mise.toml` line 48).
- `MISE_ENV` — selects platform-specific mise overrides (mentioned in `.mise.toml` lines 8-9, currently unused — platform detection happens in Python).

**Secrets location:** Not applicable. No `.env`, no `.netrc`, no credential files are referenced anywhere in the package.

## Network Egress Summary

When a user runs `audio-codecs setup --all` (or any `mise run build-<codec>`), the package will reach the following hosts over HTTPS:

- `www.3gpp.org` — 3GPP reference C sources (4 codecs)
- `www.itu.int` — ITU-T reference C sources (6 codecs)
- `github.com` — git clones for 8 codec repos and the MinGW toolchain
- `ftp.osuosl.org`, `archive.mozilla.org` — Opus releases
- `sourceforge.net`, `www.mpg123.de` — LAME and mpg123 releases

No other network endpoints are contacted at runtime once binaries are cached.

---

*Integration audit: 2026-05-31*
