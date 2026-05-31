# Technology Stack

**Analysis Date:** 2026-05-31

## Languages

**Primary:**
- Python 3.13+ — entire orchestration layer, CLI, codec wrappers, providers (`pyproject.toml` line 7: `requires-python = ">=3.13"`; `ruff.toml` line 4: `target-version = "py313"`; `ty.toml` line 4: `python-version = "3.13"`)

**Secondary (consumed, never authored in this repo):**
- C / C99 — official SDO reference codec implementations, fetched and built by providers in `src/audio_codecs_suite/setup/providers/`. Compiled to native binaries cached under `~/.cache/audio-codecs-suite/<codec>/`.
- POSIX shell — single helper script `src/audio_codecs_suite/setup/providers/_pkgconfig_shim.sh` used during builds.

## Runtime

**Environment:**
- CPython 3.13 minimum, 3.14 preferred for development per `.mise.toml` line 5: `python = "3.14"`.
- Cross-platform: Linux, macOS, Windows. OS / arch normalization in `src/audio_codecs_suite/setup/platform.py` (`detect_platform`, `PlatformInfo`).

**Package Manager:**
- `uv` — sole supported manager. Used via `uv sync --all-groups` (`.mise.toml` line 21) and `uv run <cmd>` for tasks. `pip install` is explicitly forbidden (`AGENTS.md` line 53).
- Lockfile: `uv.lock` present at repo root.

**Tool Manager:**
- `mise` (jdx/mise) — manages the Python toolchain pin and orchestrates all developer tasks. Config: `.mise.toml`.

## Frameworks

**CLI:**
- `typer >= 0.12.0` — CLI framework backing the `audio-codecs` entry point (`pyproject.toml` line 21; entry point `audio_codecs_suite.cli.app:main` at line 34).
- `rich` (transitive via `typer`) — used directly for `Console`, `Table` rendering in CLI output.

**Testing:**
- `pytest >= 8.0.0` — test runner (`pyproject.toml` line 27).
- `pytest-cov >= 5.0.0` — coverage plugin; gate is `fail_under = 100` (`pyproject.toml` line 60).
- Co-located test layout: `src/audio_codecs_suite/<module>_test.py` plus a top-level `tests/` directory referenced by `[tool.pytest.ini_options] testpaths = ["tests"]` (line 50). `pythonpath = ["src", "tests"]`.

**Quality / Static Analysis:**
- `ruff >= 0.15.9` — linter and formatter. Strict rule set in `ruff.toml` including `E, F, C4, C90, D, I, PT, PL, SIM, UP, W, S, ANN, B, NPY` plus extend-selects `RUF022, PLR6301, PLC0415, E402`. Google-style docstrings enforced.
- `ty >= 0.0.29` — Astral type checker (`ty.toml`, `error-on-warning = true`). 106 pre-existing diagnostics are expected per `AGENTS.md` line 97.
- `codespell >= 2.4.2` — spell-check (`pyproject.toml` line 26, config lines 62-66).
- `cytoscnpy` — extra static-analysis profile defined in `pyproject.toml` lines 74-209 (dead code, secrets, danger, complexity, clones).

**Build / Dev Workflow:**
- `mise` tasks defined in `.mise.toml` lines 17-215 (`dev`, `test`, `lint`, `fix`, `setup-mingw`, and 19 `build-<codec>` tasks plus `build-all`, `setup-all`, `status`).

## Key Dependencies

**Runtime (declared in `pyproject.toml` lines 16-22):**
- `niquests >= 3.18.4` — HTTP client used for ALL downloads of reference C source archives. Mandatory replacement for `requests`/`urllib` (`AGENTS.md` line 57).
- `numpy >= 2.4.4` — audio buffer arithmetic and array handling in transcode pipeline.
- `soundfile >= 0.13.1` — WAV / PCM I/O wrapping libsndfile.
- `soxr >= 1.0.0` — sample-rate conversion to each codec's native rate (auto-resampling, `AGENTS.md` line 83).
- `typer >= 0.12.0` — CLI framework (see above).

**Dev-only (declared in `[dependency-groups] dev`, lines 24-31):**
- `codespell`, `pytest`, `pytest-cov`, `ruff`, `ty`.

## Build System

**Build backend:**
- `hatchling` configured in `[build-system]` (`pyproject.toml` lines 39-41).
- Wheel target: `packages = ["src/audio_codecs_suite"]` (line 37) — `src/`-layout, not a flat root package.

**Versioning:**
- `uv-dynamic-versioning` (`[tool.hatch.version] source = "uv-dynamic-versioning"`, line 44).
- Fallback when no git tags are available: `0.0.0` (`[tool.uv-dynamic-versioning] fallback-version = "0.0.0"`, line 47).
- Runtime version exposed via `audio_codecs_suite.__about__.__version__` with try/except fallback in `src/audio_codecs_suite/__init__.py` lines 13-16.

## Configuration

**Repository-level config files:**
- `pyproject.toml` — project metadata, dependencies, pytest, codespell, undersort, cytoscnpy.
- `.mise.toml` — Python pin and task definitions.
- `ruff.toml` — lint rules, formatter, isort first-party = `audio_codecs_suite`.
- `ty.toml` — type-checker rules (`include = ["src", "tests"]`).
- `uv.lock` — pinned dependency graph.

**No `.env*` files** are present in the repo; no secrets are required at runtime.

## Platform Requirements

**Development host (any of):**
- Linux x86_64 / arm64
- macOS x86_64 / arm64
- Windows x86_64 (with MinGW-w64 toolchain — bootstrapped by `mise run setup-mingw`, which fetches `winlibs-x86_64-posix-seh-gcc-15.2.0-mingw-w64ucrt-14.0.0-r7.zip` per `.mise.toml` lines 31-84).

**External native toolchain (must exist on `PATH`, detected by `audio_codecs_suite.setup.platform.detect_compiler` / `detect_build_tools`):**
- C compiler: `gcc`, `clang`, or MSVC (GCC preferred; MinGW covers Windows).
- `make` and/or `cmake` depending on codec.
- `git` for codecs whose sources live on GitHub.

**Production / runtime:**
- Same Python and native toolchain on the target machine — codecs are built locally and binaries are cached in `~/.cache/audio-codecs-suite/<codec>/` rather than shipped in the wheel.

## Package Layout

- Source root: `src/audio_codecs_suite/` (subpackages: `cli/`, `codecs/`, `core/`, `io/`, `setup/`, `setup/providers/`).
- Codec wrappers (Python orchestrators): 20 files under `src/audio_codecs_suite/codecs/` (one per codec plus `passthrough.py`).
- Build providers: 18 files under `src/audio_codecs_suite/setup/providers/` (one per upstream source; `itu_codecs.py` covers four ITU codecs sharing the openitu/STL repo).
- Auto-registration: `src/audio_codecs_suite/__init__.py` lines 6-7 import `audio_codecs_suite.codecs` and `audio_codecs_suite.setup`, each subpackage's `__init__.py` then imports every codec module to trigger module-level `_register()` calls (`AGENTS.md` line 71).

---

*Stack analysis: 2026-05-31*
