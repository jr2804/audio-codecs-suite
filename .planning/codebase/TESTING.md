# Testing Patterns

**Analysis Date:** 2026-05-31

## Test Framework

**Runner:**
- `pytest >= 8.0.0` (`pyproject.toml:27`)
- Coverage plugin: `pytest-cov >= 5.0.0` (`pyproject.toml:28`)
- Configured in `pyproject.toml` under `[tool.pytest.ini_options]` and `[tool.pytest-cov]`
- No separate `pytest.ini` or `tox.ini`

**Type checker (gates code, not tests at runtime):**
- `ty >= 0.0.29` (Astral) configured in `ty.toml`
- 106 expected diagnostics — these flag LSP-compliant `@override` signatures and are **not** bugs

**Run commands (always via `mise`):**

```bash
mise test         # uv run pytest -x -q {arg}              (full suite, fail-fast, quiet)
mise lint         # uv run ruff check . && uv run ruff format --check .
mise fix          # uv run ruff check --fix . && uv run ruff format .
mise format       # ruff format
mise typecheck    # ty check src tests   (106 expected diagnostics)
mise format-md    # mdformat for Markdown
```

Direct invocation is also valid: `uv run pytest tests/test_amr.py -v`.

## pytest Configuration

From `pyproject.toml:49-60`:

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src", "tests"]
cache_dir = "tests/test-cache"
addopts = "-v --tb=short"
markers = [
    "slow: marks tests as slow (deselect with '-m \"not slow\"')",
]

[tool.pytest-cov]
addopts = "--cov=audio_codecs_suite --cov-report=term-missing --cov-report=html --cov-report=xml"
fail_under = 100
```

Key facts:

- `testpaths = ["tests"]` — discovery happens **only** in the top-level `tests/` directory
- `pythonpath = ["src", "tests"]` — `src/` is on `sys.path` so imports use the package name `audio_codecs_suite` directly
- `cache_dir = "tests/test-cache"` — keep `.pytest_cache` out of the repo root
- `addopts = "-v --tb=short"` — verbose output, short tracebacks
- Custom marker: `@pytest.mark.slow` — exclude with `-m "not slow"` for fast iteration
- **Coverage gate: `fail_under = 100`** — every line in `audio_codecs_suite` must be covered

## Test File Organization

**Location:** all tests live in the top-level `tests/` package (`tests/__init__.py` exists). The `AGENTS.md` reference to a co-located `module_test.py` pattern describes an aspiration; the active layout is centralized under `tests/`.

**Naming:** `tests/test_<module>.py` — one test file per source module / codec:

```
tests/
├── __init__.py
├── conftest.py
├── data/                       # cached generated WAV fixtures (session-scoped)
├── test-cache/                 # pytest cache (gitignored)
├── test_amr.py                 # tests for src/audio_codecs_suite/codecs/amr.py
├── test_amr_wb.py
├── test_audio_io.py
├── test_cli.py
├── test_codec.py
├── test_codec_capabilities.py
├── test_config.py
├── test_download.py
├── test_evs.py
├── test_exceptions.py
├── test_g718.py … test_g7221.py
├── test_imbe.py
├── test_integration.py
├── test_ivas.py
├── test_lc3_codec.py … test_lc3plus.py
├── test_main.py
├── test_mp3.py
├── test_opus_codec.py
├── test_pipeline.py
├── test_platform.py
├── test_providers_extra.py
└── test_registry.py
```

## Test Suite Structure

Tests are organized into **test classes**, one class per cohesive behavior cluster (`tests/test_amr.py`):

```python
class TestAMRCodecRegistration:
    """Tests for AMR codec registration."""

    def test_registered(self) -> None:
        codec = registry.get("amr")
        assert isinstance(codec, AMRCodec)

    def test_name(self) -> None:
        assert AMRCodec.name == "amr"


class TestAMRNBBitrateValidation:
    """Tests for AMR bitrate validation."""

    def test_valid_bitrates(self) -> None:
        codec = AMRCodec()
        for bitrate in AMRCodec.supported_bitrates:
            codec.validate_bitrate(bitrate)  # Should not raise

    def test_invalid_bitrate(self) -> None:
        codec = AMRCodec()
        with pytest.raises(ValueError, match="Unsupported bitrate"):
            codec.validate_bitrate(64.0)
```

Patterns to follow:

- One `Test<Subject><Aspect>` class per behavior cluster
- Each test method named `test_<scenario>` and annotated `-> None`
- Class docstring describes the cluster; method-level docstrings are optional (`D102` is ignored)
- `from __future__ import annotations` at top of every test module
- Imports grouped: stdlib → `pytest` → first-party `audio_codecs_suite.*`

## Assertions

- Plain `assert` statements (`S101` is ignored under `tests/**/*.py`, `ruff.toml:62-66`)
- Exception assertions use `pytest.raises(<ExcType>, match="<regex>")`:

```python
with pytest.raises(ValueError, match="Unsupported sample rate"):
    codec.validate_sample_rate(16000)
```

- Equality assertions on full data structures (tuples, dicts) instead of element-by-element checks where practical (`tests/test_amr.py:33-34`)

## Fixtures

Fixtures defined in `tests/conftest.py`:

| Fixture | Scope | Purpose |
|---|---|---|
| `tmp_dir` | function | Alias for pytest's `tmp_path` with a `_dir` naming convention |
| `data_dir` | session | `tests/data/` — created on demand, holds generated WAV fixtures |
| `wav_8k` | session | 8 kHz mono 0.5 s 440 Hz test WAV at `tests/data/test_8k.wav` |
| `wav_16k` | session | 16 kHz mono 0.5 s 440 Hz test WAV at `tests/data/test_16k.wav` |

Pattern: session-scoped audio fixtures generated lazily via `audio_codecs_suite.io.audio.generate_test_wav` and cached on disk between runs (`tests/conftest.py:29-43`).

When a test needs a new sample-rate variant, add a session-scoped fixture in `conftest.py` rather than generating WAVs inline.

## Mocking

- The codebase has **no general mocking framework dependency** (no `pytest-mock`, no `unittest.mock` imports as a baseline pattern)
- Codec tests rely on the **actual presence or absence of the reference binary**: classes like `TestAMRNBNotInstalled` (`tests/test_amr.py:79`) verify behavior when the C reference binary is missing on disk
- Subprocess invocations are exercised end-to-end against the built reference binary; integration coverage lives in `tests/test_integration.py` and `tests/test_pipeline.py`
- Do **not** introduce `unittest.mock.patch` for codec subprocess wrapping — the project's contract is to test against real binaries via the registry / config layer

## Coverage

- Target package: `audio_codecs_suite` (`pyproject.toml:59`)
- Reports: `term-missing`, `html`, `xml`
- **Threshold: 100% (`fail_under = 100`)** — every new line of source must come with covering tests
- HTML report lands in `htmlcov/`, XML in `coverage.xml`
- Inspect locally: `uv run pytest --cov=audio_codecs_suite --cov-report=term-missing`

## Test Categories

- **Unit-level tests** dominate: registration, capability tuples, validation logic, exception construction (`tests/test_amr.py`, `tests/test_exceptions.py`, `tests/test_registry.py`, `tests/test_config.py`)
- **CLI tests:** `tests/test_cli.py`, `tests/test_main.py`
- **I/O tests:** `tests/test_audio_io.py`, `tests/test_download.py`, `tests/test_platform.py`
- **Integration / pipeline tests:** `tests/test_integration.py`, `tests/test_pipeline.py` — exercise full encode/decode round-trips when the reference binary is available
- **Per-codec tests:** one `tests/test_<codec>.py` file per codec; mirror the structure of `tests/test_amr.py`
- **Slow tests** must carry `@pytest.mark.slow`; skip with `mise test -- -m "not slow"` (the trailing `{arg}` in the mise task forwards arguments)

## Common Patterns

**Adding tests for a new codec:**
1. Create `tests/test_<codec>.py`
2. Mirror the class structure from `tests/test_amr.py`: registration, bitrate validation, sample-rate validation, bitrate-to-mode mapping (if applicable), not-installed behavior
3. Reuse `wav_8k` / `wav_16k` fixtures or add session-scoped fixtures in `conftest.py` for new sample rates
4. Verify with `uv run pytest tests/test_<codec>.py -v` then `mise test`

**Asserting structured data:**

```python
def test_supported_bitrates(self) -> None:
    expected = (4.75, 5.15, 5.9, 6.7, 7.4, 7.95, 10.2, 12.2)
    assert AMRCodec.supported_bitrates == expected
```

**Asserting registration side-effects:**

```python
def test_registered(self) -> None:
    codec = registry.get("amr")
    assert isinstance(codec, AMRCodec)
```

## Constraints (project memory)

- `mise test` runs the full suite and can take ~10 minutes — **do not** run it for quick iteration; run a single test file or single class instead, and only run the full suite as the final pre-PR gate
- `mise lint` and `mise typecheck` are fast — run them on every change
- Linter rule `PLC0415` (import-outside-top-level) is enforced **inside `tests/` as well**; never put imports inside test functions or fixtures (`ruff.toml:65`)
- Plain `assert` is allowed in tests (`S101` ignored), but `PLR6301` (no-self-use) is ignored for tests so test methods can stay as instance methods on test classes

---

*Testing analysis: 2026-05-31*
