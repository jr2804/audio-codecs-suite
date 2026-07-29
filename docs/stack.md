# Technology Stack

## Languages

**Primary:** Python 3.13+ — entire orchestration layer, CLI, codec wrappers, providers.

**Secondary (consumed, never authored in this repo):**

- C / C99 — official SDO reference codec implementations, fetched and built by providers.
- POSIX shell — single helper script `_pkgconfig_shim.sh`.

## Runtime

- CPython 3.13 minimum, 3.14 preferred for development.
- Cross-platform: Linux, macOS, Windows. OS/arch normalization in `setup/platform.py`.

## Package Manager

- **`uv`** — sole supported manager. `pip install` is explicitly forbidden.
- Lockfile: `uv.lock` at repo root.

## Tool Manager

- **`mise`** (jdx/mise) — manages Python toolchain pin and orchestrates all developer tasks.

## Frameworks

- **CLI:** `typer >= 0.12.0` — backing the `audio-codecs` entry point. `rich` (transitive via typer) for `Console`, `Table` rendering.
- **Testing:** `pytest >= 8.0.0`, `pytest-cov >= 5.0.0` (gate: `fail_under = 100`).
- **Quality:** `ruff >= 0.15.9` (linter + formatter), `ty >= 0.0.29` (type checker), `codespell >= 2.4.2`, `rumdl` (markdown linter).

## Key Dependencies

**Runtime:** `niquests >= 3.18.4` (HTTP), `numpy >= 2.4.4` (audio buffers), `soundfile >= 0.13.1` (WAV I/O), `soxr >= 1.0.0` (resampling), `typer >= 0.12.0` (CLI).

**Dev:** `codespell`, `pytest`, `pytest-cov`, `ruff`, `ty`.

## Build System

- **Backend:** `hatchling` with `packages = ["src/audio_codecs_suite"]` (src-layout).
- **Versioning:** `uv-dynamic-versioning` from git tags (fallback `0.0.0`).

## Configuration Files

- `pyproject.toml` — project metadata, deps, pytest, codespell, undersort, cytoscnpy.
- `ruff.toml` — lint rules, formatter, isort.
- `ty.toml` — type-checker rules.
- `.config/mise/config.toml` + `conf.d/*.toml` — mise tools and tasks.
- `.config/rumdl.toml` — markdown linter config.
- `uv.lock` — pinned dependency graph.

## Platform Requirements

**Development host:** Linux x86_64/arm64, macOS x86_64/arm64, or Windows x86_64 (with MinGW-w64 toolchain, bootstrapped by `mise run setup-mingw`).

**External native toolchain (must exist on `PATH`):**

- C compiler: `gcc`, `clang`, or MSVC (GCC preferred; MinGW covers Windows).
- `make` and/or `cmake` depending on codec.
- `git` for codecs whose sources live on GitHub.

**Production / runtime:** Same Python and native toolchain on the target machine — codecs are built locally and cached in `~/.cache/audio-codecs-suite/<codec>/`.

## Package Layout

- Source root: `src/audio_codecs_suite/` (subpackages: `cli/`, `codecs/`, `core/`, `io/`, `setup/`, `setup/providers/`).
- Codec wrappers: 20 files under `codecs/` (one per codec + `passthrough.py`).
- Build providers: 18 files under `setup/providers/` (one per upstream source; `itu_codecs.py` covers four ITU codecs sharing the openitu/STL repo).
- Auto-registration: `__init__.py` imports `codecs` and `setup`, each subpackage's `__init__.py` imports every module to trigger `_register()` calls.
