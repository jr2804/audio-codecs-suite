# Testing

## Test Framework

- **Runner:** `pytest >= 8.0.0` with `pytest-cov >= 5.0.0`.
- **Type checker:** `ty >= 0.0.29` (Astral) — gates code, not tests at runtime.
- **Run via `mise`:** `mise test` (full suite, fail-fast, quiet), `mise typecheck`.

## pytest Configuration

From `pyproject.toml`:

- `testpaths = ["tests"]` — discovery only in the top-level `tests/` directory.
- `pythonpath = ["src", "tests"]` — `src/` on `sys.path` for package imports.
- `cache_dir = "tests/test-cache"` — keep `.pytest_cache` out of repo root.
- `addopts = "-v --tb=short"` — verbose output, short tracebacks.
- Custom marker: `@pytest.mark.slow` — exclude with `-m "not slow"`.
- **Coverage gate: `fail_under = 100`** — every line must be covered.

## Test File Organization

All tests live in the top-level `tests/` package. Naming: `tests/test_<module>.py` — one test file per source module / codec.

## Test Suite Structure

Tests organized into **test classes**, one class per cohesive behavior cluster:

```python
class TestAMRCodecRegistration:
    """Tests for AMR codec registration."""

    def test_registered(self) -> None:
        codec = registry.get("amr")
        assert isinstance(codec, AMRCodec)

    def test_name(self) -> None:
        assert AMRCodec.name == "amr"
```

Patterns:

- One `Test<Subject><Aspect>` class per behavior cluster.
- Each test method named `test_<scenario>` and annotated `-> None`.
- Class docstring describes the cluster; method-level docstrings optional (`D102` ignored).
- `from __future__ import annotations` at top of every test module.
- Imports grouped: stdlib → `pytest` → first-party.

## Assertions

- Plain `assert` statements (`S101` ignored under `tests/**/*.py`).
- Exception assertions use `pytest.raises(<ExcType>, match="<regex>")`.
- Equality assertions on full data structures (tuples, dicts) instead of element-by-element.

## Fixtures

Defined in `tests/conftest.py`:

| Fixture | Scope | Purpose |
|---|---|---|
| `tmp_dir` | function | Alias for pytest's `tmp_path` |
| `data_dir` | session | `tests/data/` — holds generated WAV fixtures |
| `wav_8k` | session | 8 kHz mono 0.5 s 440 Hz test WAV |
| `wav_16k` | session | 16 kHz mono 0.5 s 440 Hz test WAV |

Session-scoped audio fixtures generated lazily via `audio_codecs_suite.io.audio.generate_test_wav` and cached on disk.

## Mocking

- **No general mocking framework** (no `pytest-mock`, no `unittest.mock` as baseline).
- Codec tests rely on actual presence or absence of the reference binary.
- Subprocess invocations exercised end-to-end against built reference binary.
- Do **not** introduce `unittest.mock.patch` for codec subprocess wrapping.

## Coverage

- Target package: `audio_codecs_suite`.
- Reports: `term-missing`, `html`, `xml`.
- **Threshold: 100%** — every new line of source must come with covering tests.
- Inspect locally: `uv run pytest --cov=audio_codecs_suite --cov-report=term-missing`.

## Test Categories

- **Unit-level tests** dominate: registration, capability tuples, validation logic, exception construction.
- **CLI tests:** `test_cli.py`, `test_main.py` using `typer.testing.CliRunner`.
- **I/O tests:** `test_audio_io.py`, `test_download.py`, `test_platform.py`.
- **Integration / pipeline tests:** `test_integration.py`, `test_pipeline.py` — full encode/decode round-trips when reference binary is available.
- **Per-codec tests:** one `tests/test_<codec>.py` per codec.
- **Slow tests** must carry `@pytest.mark.slow`; skip with `mise test -- -m "not slow"`.

## Common Patterns

**Adding tests for a new codec:**

1. Create `tests/test_<codec>.py`.
2. Mirror structure from `tests/test_amr.py`: registration, bitrate validation, sample-rate validation, not-installed behavior.
3. Reuse `wav_8k` / `wav_16k` fixtures or add session-scoped fixtures in `conftest.py`.
4. Verify with `uv run pytest tests/test_<codec>.py -v` then `mise test`.

## Constraints

- `mise test` runs the full suite (~10 min) — run single test files for quick iteration.
- `mise lint` and `mise typecheck` are fast — run on every change.
- `PLC0415` (import-outside-top-level) is enforced **inside `tests/` as well** — never put imports inside test functions.
- Plain `assert` is allowed in tests (`S101` ignored), but `PLR6301` (no-self-use) is ignored for tests.
