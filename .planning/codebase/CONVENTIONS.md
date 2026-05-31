# Coding Conventions

**Analysis Date:** 2026-05-31

## Naming Patterns

**Files:**
- Snake_case modules: `amr.py`, `amr_wb.py`, `g729_1.py`, `subprocess_codec.py` (`src/audio_codecs_suite/codecs/`)
- Test modules in `tests/` use `test_<subject>.py`: `tests/test_amr.py`, `tests/test_pipeline.py`
- Note: `AGENTS.md` documents an aspirational `module_test.py` co-located pattern, but the actual repository layout uses a top-level `tests/` directory with `test_*.py` files (see `pyproject.toml` `testpaths = ["tests"]`)

**Classes:**
- PascalCase: `AMRCodec`, `SubprocessCodec`, `CodecConfig`, `CodecNotInstalledError` (`src/audio_codecs_suite/codecs/amr.py`, `src/audio_codecs_suite/exceptions.py`)
- Codec classes named `<Name>Codec`, all inheriting from `SubprocessCodec`
- Test classes use `Test<Subject><Aspect>` form: `TestAMRCodecRegistration`, `TestAMRNBBitrateValidation` (`tests/test_amr.py`)

**Functions / methods:**
- Snake_case: `encode_args`, `decode_args`, `validate_bitrate`, `generate_test_wav`
- Module-private helpers prefixed with single underscore: `_register()` (each codec module), `_encoder_file()`, `_BITRATE_TO_MODE` (`src/audio_codecs_suite/codecs/amr.py:18`)
- Pytest fixtures: snake_case nouns describing the resource: `tmp_dir`, `data_dir`, `wav_8k`, `wav_16k` (`tests/conftest.py`)

**Constants:**
- Module-level `UPPER_SNAKE_CASE` for true constants (`_PLAT_DIR = "linux-x86_64"` in `tests/test_amr.py:19`)
- Class-level capability tuples declared as `ClassVar`: `supported_bitrates`, `supported_sample_rates`, `default_bitrate`, `default_extension` (`src/audio_codecs_suite/codecs/amr.py:37-55`)

**Type aliases / dataclasses:**
- `<Codec>EncodeOptions`, `<Codec>DecodeOptions` for per-codec option containers (`src/audio_codecs_suite/core/options.py`)

## Code Style

**Formatter:**
- `ruff format` is the single source of truth (`mise format`, `mise fix`)
- `line-length = 160` (`ruff.toml:5`)
- `docstring-code-format = true`, `docstring-code-line-length = 160` (`ruff.toml:74-76`)
- Markdown files formatted with `mdformat` via `mise format-md`

**Linter:**
- `ruff check` driven by `ruff.toml`, `target-version = "py313"`, `preview = true`, `unsafe-fixes = true`
- Selected rule families (`ruff.toml:10-28`): `E`, `F`, `C4`, `C90`, `D` (pydocstyle), `I` (isort), `PT`, `PL`, `SIM`, `UP`, `W`, `S` (bandit), `ANN` (annotations), `B` (bugbear), `NPY`, `UP045`
- Extra rules forced on (`ruff.toml:29-34`):
  - `RUF022` — sorted `__all__`
  - `PLR6301` — `no-self-use`
  - **`PLC0415` — `import-outside-top-level` MUST stay enabled and MUST NEVER be suppressed (also forbidden in tests, see `ruff.toml` per-file-ignores comment at line 65)**
  - `E402` — `module-import-not-at-top-of-file`
- `convention = "google"` for `pydocstyle` (`ruff.toml:71-72`)
- `[lint.pylint] max-locals = 20` (`ruff.toml:68-69`)
- `[lint.isort] known-first-party = ["audio_codecs_suite"]` (`ruff.toml:78-79`)
- Per-file ignores (`ruff.toml:62-66`): `tests/**/*.py` ignores `S101` (assert) and `PLR6301` (no-self-use); `PLC0415` is **explicitly NOT ignored in tests**

**Hard rules (from `AGENTS.md` and project memory):**
- Never add `# noqa` to silence linter findings — fix the code instead
- Never introduce `PLC0415` violations (no function-local or method-local imports)
- Never hard-code strings/values that already exist as structured constants — reuse existing tuples/dicts (e.g., `_BITRATE_TO_MODE`, `supported_bitrates`)

**Type checker:**
- `ty` (Astral) configured in `ty.toml`
  - `python-version = "3.13"`
  - `include = ["src", "tests"]`
  - `error-on-warning = true`
- Run via `mise typecheck` → `ty check src tests`
- 106 expected diagnostics relate to LSP-compliant `@override` signatures and are **not** bugs; do not "fix" them by weakening signatures

## Type Hints

- **Mandatory** on every function, method, and module-level constant exposed in the API
- `from __future__ import annotations` at the top of every module (`src/audio_codecs_suite/codecs/amr.py:8`, `tests/test_amr.py:3`, `src/audio_codecs_suite/exceptions.py:3`)
- Use `typing.ClassVar` for class-level constants on codec classes (`src/audio_codecs_suite/codecs/amr.py:37`)
- Use `typing.override` on every method overriding a base class method (`src/audio_codecs_suite/codecs/amr.py:57,68`)
- `ANN002`, `ANN003`, `ANN204`, `ANN401` are ignored — `*args`/`**kwargs`/`__init__` return type / `Any` are tolerated when justified

## Docstrings

- **Google-style** convention enforced by `pydocstyle` (`ruff.toml:71-72`)
- Module docstring required at top of every Python file describing purpose
- Class docstring describes responsibility plus capability summary (e.g., supported bitrates / sample rates) — see `AMRCodec` (`src/audio_codecs_suite/codecs/amr.py:32-35`)
- Method docstrings include short imperative summary; `Attributes:` block used for structured exception fields (`src/audio_codecs_suite/exceptions.py:11-15, 23-28`)
- Several pydocstyle rules are intentionally relaxed (`ruff.toml:35-50`): `D100`, `D101`, `D102`, `D103`, `D104`, `D105`, `D107`, `D200`, `D205`, `D212`, `D415` — keep docstrings concise rather than padding to satisfy disabled rules

## Import Organization

- isort enforced via ruff `I` rules with `known-first-party = ["audio_codecs_suite"]`
- Order:
  1. `from __future__ import annotations`
  2. Standard library (`from pathlib import Path`, `from typing import ClassVar, override`)
  3. Third-party (`import pytest`, `import numpy`)
  4. First-party (`from audio_codecs_suite.codecs.amr import ...`)
- All imports at module top; no in-function or in-method imports anywhere (enforced by `PLC0415` + `E402`)

## Error Handling

- Custom exception hierarchy rooted at `CodecError(Exception)` in `src/audio_codecs_suite/exceptions.py`
- Specialized subclasses: `CodecNotInstalledError`, `AudioFormatError`, `BuildError`
- Constructors store structured attributes (`codec_name`, `path`, `detail`) and build a human-readable message that includes a remediation hint where possible (`exceptions.py:17-19` suggests the exact `audio-codecs setup <name>` fix)
- Tests assert on exception type plus a `match=` regex against the message (`tests/test_amr.py:50`, `tests/test_amr.py:63`)
- `B904` (raise-without-from) and `E722` (bare except) are ignored project-wide; prefer explicit `raise … from err` anyway when chaining

## Dependency Management

- **`uv`** is the only supported package manager. Run `uv sync --all-groups`, `uv sync --dev -U`, or the `mise dev` shortcut. **Never** invoke `pip install` directly.
- Runtime dependencies declared in `pyproject.toml` `[project] dependencies` (`pyproject.toml:16-22`): `niquests`, `numpy>=2.4.4`, `soundfile`, `soxr`, `typer`
- Dev dependencies in `[dependency-groups] dev` (`pyproject.toml:24-31`): `codespell`, `pytest`, `pytest-cov`, `ruff`, `ty`
- **Downloads must use `niquests`**, never `urllib` or `requests` (`AGENTS.md:57`)
- Lockfile (`uv.lock`) is committed and authoritative

## Function & Module Design

- Codec wrappers: thin `SubprocessCodec` subclasses that only build CLI argument lists in `encode_args` / `decode_args` (`src/audio_codecs_suite/codecs/amr.py:57-77`). No DSP logic in Python — that belongs to the reference C binary.
- Constants live at module top as typed dicts/tuples; lookup happens by indexing, not by branching (`_BITRATE_TO_MODE[opts.bitrate]` in `amr.py:65`)
- Auto-registration via `@registry.register` decorator on the codec class (`src/audio_codecs_suite/codecs/amr.py:30`); each codec module also exposes a `_register()` callback invoked on import
- `[tool.undersort]` in `pyproject.toml:68-72` orders methods by visibility (public → protected → private) then by type (instance → class → static)

## Build & Versioning

- Build backend: `hatchling` with `[tool.hatch.build.targets.wheel] packages = ["src/audio_codecs_suite"]`
- Dynamic version via `uv-dynamic-versioning` (fallback `0.0.0`)
- Required Python: `>=3.13`; `mise` pins `python = "3.14"` for the dev environment

## Pre-commit / PR Order

Run, in order, before opening a PR (`AGENTS.md:48`):

```bash
mise format     # ruff format
mise lint       # ruff check + ruff format --check
mise typecheck  # ty check src tests   (106 expected diagnostics, not bugs)
mise test       # pytest (full suite, 100% coverage gate)
```

---

*Convention analysis: 2026-05-31*
