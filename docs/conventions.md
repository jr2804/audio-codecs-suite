# Coding Conventions

## Naming Patterns

**Files:** Snake_case: `amr.py`, `amr_wb.py`, `g729_1.py`, `subprocess_codec.py`.
Test modules: `tests/test_<subject>.py`.

**Classes:** PascalCase: `AMRCodec`, `SubprocessCodec`, `CodecConfig`.
Codec classes named `<Name>Codec`, all inheriting from `SubprocessCodec`.
Test classes: `Test<Subject><Aspect>`.

**Functions / methods:** Snake_case: `encode_args`, `decode_args`, `validate_bitrate`.
Module-private helpers prefixed with single underscore: `_register()`, `_encoder_file()`.

**Constants:** Module-level `UPPER_SNAKE_CASE` for true constants.
Class-level capability tuples declared as `ClassVar`: `supported_bitrates`, `supported_sample_rates`.

**Type aliases / dataclasses:** `<Codec>EncodeOptions`, `<Codec>DecodeOptions`.

## Code Style

- **Formatter:** `ruff format` is the single source of truth (`mise format`). `line-length = 160`, `docstring-code-format = true`.
- **Linter:** `ruff check` driven by `ruff.toml`, `target-version = "py313"`, `preview = true`.
  Selected rule families: `E`, `F`, `C4`, `C90`, `D` (pydocstyle), `I` (isort), `PT`, `PL`, `SIM`, `UP`, `W`, `S` (bandit), `ANN`, `B` (bugbear), `NPY`.
  Extra rules forced on: `RUF022` (sorted `__all__`), `PLR6301` (no-self-use), `PLC0415` (import-outside-top-level — **never suppress**), `E402`.
  `convention = "google"` for pydocstyle.
- **Type checker:** `ty` (Astral) configured in `ty.toml`. ~260 expected diagnostics for LSP-compliant `@override` signatures — not bugs.

## Type Hints

- **Mandatory** on every function, method, and module-level constant exposed in the API.
- `from __future__ import annotations` at the top of every module.
- Use `typing.ClassVar` for class-level constants on codec classes.
- Use `typing.override` on every method overriding a base class method.
- `ANN002`, `ANN003`, `ANN204`, `ANN401` are ignored — `*args`/`**kwargs`/`__init__` return type / `Any` are tolerated when justified.

## Docstrings

- **Google-style** convention enforced by pydocstyle.
- Module docstring required at top of every Python file describing purpose.
- Class docstring describes responsibility plus capability summary.
- Method docstrings include short imperative summary; `Attributes:` block for structured exception fields.
- Several pydocstyle rules are intentionally relaxed: `D100`, `D101`, `D102`, `D103`, `D104`, `D105`, `D107`, `D200`, `D205`, `D212`, `D415`.

## Import Organization

- isort enforced via ruff `I` rules with `known-first-party = ["audio_codecs_suite"]`.
- Order: `from __future__ import annotations` → stdlib → third-party → first-party.
- All imports at module top; no in-function or in-method imports (enforced by `PLC0415` + `E402`).

## Error Handling

- Custom exception hierarchy rooted at `CodecError(Exception)` in `src/audio_codecs_suite/exceptions.py`.
- Specialized subclasses: `CodecNotInstalledError`, `AudioFormatError`, `BuildError`.
- Constructors store structured attributes (`codec_name`, `path`, `detail`) and build a human-readable message with remediation hint.
- Tests assert on exception type plus a `match=` regex against the message.

## Dependency Management

- **`uv`** is the only supported package manager. Never `pip install` directly.
- Runtime deps: `niquests`, `numpy>=2.4.4`, `soundfile`, `soxr`, `typer`.
- Dev deps: `codespell`, `pytest`, `pytest-cov`, `ruff`, `ty`.
- **Downloads must use `niquests`**, never `urllib` or `requests`.
- Lockfile (`uv.lock`) is committed and authoritative.

## Function & Module Design

- Codec wrappers: thin `SubprocessCodec` subclasses that only build CLI argument lists in `encode_args` / `decode_args`. No DSP logic in Python.
- Constants live at module top as typed dicts/tuples; lookup by indexing, not branching.
- Auto-registration via `@registry.register` decorator on the codec class.
- `[tool.undersort]` orders methods by visibility (public → protected → private) then by type (instance → class → static).

## Build & Versioning

- Build backend: `hatchling` with `packages = ["src/audio_codecs_suite"]`.
- Dynamic version via `uv-dynamic-versioning` (fallback `0.0.0`).
- Required Python: `>=3.13`.

## PR Order

```bash
mise format     # ruff format
mise lint       # ruff check + ruff format --check
mise typecheck  # ty check src tests
mise test       # pytest (full suite, 100% coverage gate)
```
