# Testing Patterns

**Analysis Date:** 2026-04-10

## Test Framework

**Runner:** pytest >=8.0.0

**Configuration:** `pyproject.toml`
```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src", "tests"]
cache_dir = "tests/test-cache"
addopts = "-v --tb=short"
```

**Coverage:** pytest-cov >=5.0.0
```toml
[tool.pytest-cov]
addopts = "--cov=audio_codecs_suite --cov-report=term-missing --cov-report=html --cov-report=xml"
fail_under = 100
```

**Coverage Requirement:** 100% — tests will fail if coverage is below this threshold

## Test Directory Layout

```
tests/
├── conftest.py           # Shared fixtures
├── data/                 # Test data (generated on demand)
├── test-cache/           # pytest cache (gitignored)
├── test_amr.py           # Codec-specific tests
├── test_amr_wb.py
├── test_audio_io.py      # I/O module tests
├── test_cli.py           # CLI command tests
├── test_codec.py         # Core codec protocol tests
├── test_config.py        # Configuration tests
├── test_download.py      # Download functionality tests
├── test_evs.py           # EVS codec tests
├── test_exceptions.py    # Exception hierarchy tests
├── test_g722.py          # G.722 codec tests
├── test_integration.py   # Integration tests
├── test_lc3_codec.py     # LC3 codec tests
├── test_lc3plus.py       # LC3plus codec tests
├── test_main.py          # Main entry point tests
├── test_opus_codec.py    # Opus codec tests
├── test_pipeline.py      # Pipeline processing tests
├── test_platform.py      # Platform-specific tests
├── test_providers_extra.py
├── test_registry.py      # Codec registry tests
├── test_runners.py       # Runner tests
├── test_sbc_codec.py     # SBC codec tests
├── test_setup.py         # Setup command tests
├── test_setup_build.py   # Build process tests
├── test_smoke.py         # Smoke tests for all codecs
└── __init__.py
```

## Test File Organization

**Location:** Separate `tests/` directory (not co-located with source)

**Naming:** `test_*.py` prefix for all test files

**Structure:**
- Module-level docstring explaining test purpose
- `from __future__ import annotations` at top
- Imports organized: stdlib → third-party → first-party
- Test classes for grouped tests: `TestCodecName`, `TestCommand`
- Standalone functions for parameterized tests

## Test Structure

**Class-based Tests:**
```python
class TestPassthroughCodec:
    """Tests for the passthrough codec behavior."""

    def test_is_always_installed(self) -> None:
        codec = PassthroughCodec()
        assert codec.is_installed is True

    def test_encode_copies_file(self, wav_16k: Path, tmp_path: Path) -> None:
        config = CodecConfig(temp_dir=tmp_path)
        codec = PassthroughCodec(config=config)
        opts = PassthroughEncodeOptions(bitrate=0.0)
        output = codec.encode(wav_16k, opts)
        assert output.exists()
        assert output.stat().st_size == wav_16k.stat().st_size
```

**Function-based Tests (Parameterized):**
```python
@pytest.mark.parametrize("codec_name", _CODEC_NAMES)
def test_default_bitrate_roundtrip(tmp_path: Path, codec_name: str) -> None:
    """Each codec: encode → decode at default bitrate, verify output."""
    codec_cls = _get_codec(codec_name)
    codec = codec_cls()
    if not codec.is_installed:
        pytest.skip(f"{codec_name} not installed")
    # ... test logic
```

**Setup Pattern:**
- Use fixtures for shared test data
- Use `tmp_path` for temporary files (pytest builtin)
- Generate test data on-demand if not exists

**Teardown Pattern:**
- pytest handles cleanup via `tmp_path` fixture
- Session-scoped fixtures create reusable test data

**Assertion Pattern:**
- Direct `assert` statements (pytest default)
- Use `pytest.raises()` for exception testing
- Include descriptive messages in assertions

## Fixtures

**Location:** `tests/conftest.py`

**Session-scoped Fixtures:**
```python
@pytest.fixture(scope="session")
def data_dir() -> Path:
    """Return the path to the test data directory."""
    _data_dir.mkdir(exist_ok=True)
    return _data_dir


@pytest.fixture(scope="session")
def wav_8k(data_dir: Path) -> Path:
    """Create a test WAV file at 8 kHz mono."""
    path = data_dir / "test_8k.wav"
    if not path.exists():
        generate_test_wav(path, frequency=440.0, duration=0.5, sample_rate=8000)
    return path


@pytest.fixture(scope="session")
def wav_16k(data_dir: Path) -> Path:
    """Create a test WAV file at 16 kHz mono."""
    path = data_dir / "test_16k.wav"
    if not path.exists():
        generate_test_wav(path, frequency=440.0, duration=0.5, sample_rate=16000)
    return path
```

**Fixture Pattern:**
- Session scope for expensive setup (file generation)
- Lazy creation: generate only if not exists
- Return `Path` objects for type safety

## Mocking

**Framework:** pytest builtin (unittest.mock)

**Pattern in Codebase:**
- Minimal mocking — tests prefer real execution
- Skip tests when dependencies not installed:
```python
if not codec.is_installed:
    pytest.skip("evs not installed")
```

**What to Mock:**
- External systems not available in test environment
- Time-dependent behavior
- Random number generation

**What NOT to Mock:**
- Codec binaries (skip if not installed instead)
- File I/O (use `tmp_path` instead)
- Core business logic

## Test Data Generation

**Pattern:**
```python
def _generate_test_signal(
    tmp_path: Path,
    sample_rate: int,
    channels: int = 1,
    duration: float = _SIGNAL_DURATION,
) -> Path:
    """Generate a sine-wave WAV file for testing."""
    path = tmp_path / f"input_{sample_rate}hz_{channels}ch.wav"
    path.parent.mkdir(parents=True, exist_ok=True)
    n_samples = int(sample_rate * duration)
    t = np.linspace(0, duration, n_samples, endpoint=False)
    mono = (_SIGNAL_AMPLITUDE * np.sin(2 * np.pi * _SIGNAL_FREQ * t)).astype(np.float64)
    data = mono if channels == 1 else np.column_stack([mono] * channels)
    sf.write(str(path), data, sample_rate)
    return path
```

**Location:** Test helpers defined at module level in test files

## Test Commands

**Run all tests with coverage:**
```bash
mise test
# or
uv run pytest --cov=audio_codecs_suite
```

**Run specific test file:**
```bash
pytest tests/test_smoke.py -v
```

**Run specific codec tests:**
```bash
pytest tests/test_smoke.py -v -k "amr"
```

**View coverage report:**
```bash
pytest --cov=audio_codecs_suite --cov-report=term-missing
```

**Coverage outputs:**
- Terminal: `--cov-report=term-missing`
- HTML: `htmlcov/` directory
- XML: `coverage.xml` (for CI integration)

## Test Types

**Unit Tests:**
- Individual codec behavior: `test_codec.py`, `test_amr.py`
- Configuration: `test_config.py`
- Exceptions: `test_exceptions.py`
- Registry: `test_registry.py`

**Integration Tests:**
- CLI commands: `test_cli.py`
- End-to-end codec roundtrips: `test_smoke.py`
- Pipeline processing: `test_pipeline.py`

**Smoke Tests:**
- `test_smoke.py` — encode/decode roundtrip for all codecs
- Verifies binaries are operational
- Checks duration tolerance (±200ms)
- Tests all supported bitrates

**Skip Conditions:**
- Codec binaries not installed: `pytest.skip()`
- Multi-channel only for specific codecs (Opus, SBC)
- Platform-specific limitations

## Common Patterns

**Parameterized Tests:**
```python
@pytest.mark.parametrize(
    ("bitrate", "sr"),
    [
        (16.0, 8000),
        (24.0, 8000),
        (32.0, 16000),
        (48.0, 16000),
        (64.0, 48000),
        (96.0, 48000),
        (128.0, 48000),
    ],
)
def test_lc3plus_bitrate_sample_rate_combos(
    tmp_path: Path,
    bitrate: float,
    sr: int,
) -> None:
    """LC3plus: roundtrip at representative bitrate × sample-rate combos."""
```

**Expected Failure:**
```python
@pytest.mark.xfail(reason="mSBC encode works but dsbc decoder cannot parse mSBC format")
def test_sbc_msbc_roundtrip(tmp_path: Path) -> None:
    """SBC in mSBC mode (Bluetooth HFP speech): roundtrip."""
```

**Exception Testing:**
```python
def test_encode_missing_file(self, tmp_path: Path) -> None:
    codec = PassthroughCodec()
    opts = PassthroughEncodeOptions(bitrate=0.0)
    with pytest.raises(AudioFormatError, match="File not found"):
        codec.encode(tmp_path / "nonexistent.wav", opts)
```

**Roundtrip Verification:**
```python
def _assert_valid_roundtrip(
    input_path: Path,
    decoded_path: Path,
    tolerance: float = _DURATION_TOLERANCE_SEC,
) -> None:
    """Verify decoded output exists, is valid audio, duration is within tolerance."""
    assert decoded_path.is_file(), f"Decoded output not found: {decoded_path}"

    info_in = read_audio_info(input_path)
    info_out = read_audio_info(decoded_path)

    duration_diff = abs(info_out.duration - info_in.duration)
    assert duration_diff <= tolerance, (
        f"Duration mismatch: input={info_in.duration:.3f}s, output={info_out.duration:.3f}s"
    )
```

## Coverage Configuration

**Target:** 100% coverage required

**View HTML Report:**
```bash
pytest --cov=audio_codecs_suite --cov-report=html
# Open: htmlcov/index.html
```

**View Terminal Report with Missing Lines:**
```bash
pytest --cov=audio_codecs_suite --cov-report=term-missing
```

**CI Integration:**
```bash
pytest --cov=audio_codecs_suite --cov-report=xml
# Output: coverage.xml
```

---

*Testing analysis: 2026-04-10*
