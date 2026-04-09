# Codebase Concerns

**Analysis Date:** 2026-04-10

## Security Considerations

### Subprocess Input Validation (Medium)

**Files:** `src/audio_codecs_suite/core/runners.py`, `src/audio_codecs_suite/core/subprocess_codec.py`

**Risk:** While `subprocess.run()` is called with `shell=False` (safe), there's no validation or sanitization of file paths before passing them to codec executables. Malicious filenames could potentially exploit codec binary vulnerabilities.

**Current Mitigation:**
- Uses `shell=False` explicitly (line 32 in `runners.py`)
- Paths are converted via `Path` objects

**Recommendations:**
- Add path validation to reject paths with shell metacharacters
- Consider using `shlex.quote()` for any string arguments passed to subprocess
- Validate that input files exist and are readable before passing to subprocess

**Example:**
```python
# In runners.py, add before subprocess.run():
import re
if any(re.search(r'[;&|`$]', str(arg)) for arg in cmd):
    raise CodecError("Invalid characters in command arguments")
```

### Download Security (Low)

**Files:** `src/audio_codecs_suite/setup/providers/_download.py`

**Risk:** Download function falls back to curl if niquests fails. While HTTPS is enforced, the fallback mechanism could mask SSL certificate issues.

**Current Mitigation:**
- HTTPS URLs enforced (line 29)
- niquests handles SSL via certifi (line 40-45)

**Recommendations:**
- Log SSL certificate validation failures explicitly before falling back to curl
- Consider adding certificate pinning for critical downloads (3GPP sources)

## Technical Debt

### Unused Configuration Option (Low)

**Files:** `src/audio_codecs_suite/config.py`, `src/audio_codecs_suite/core/subprocess_codec.py`

**Issue:** The `keep_temp` configuration option (line 35 in `config.py`) is defined but never actually used to control temporary file cleanup. Temporary PCM files are always deleted in `finally` blocks regardless of this setting.

**Impact:** Confusing API — users cannot preserve intermediate files for debugging.

**Fix Approach:**
1. Pass `config.keep_temp` to encode/decode methods
2. Conditionally skip cleanup in `finally` blocks:
```python
# In subprocess_codec.py encode():
finally:
    if not self._config.keep_temp:
        raw_pcm.unlink(missing_ok=True)
```

### Fixed Timeout Values (Medium)

**Files:** `src/audio_codecs_suite/core/runners.py`

**Issue:** Hardcoded timeouts (300s for codec operations, 600s for builds) may not accommodate all scenarios:
- Large audio files may exceed 300s encoding time
- Complex builds on slow systems may exceed 600s

**Impact:** Premature termination of valid operations.

**Fix Approach:**
1. Make timeouts configurable via `CodecConfig`
2. Add per-codec timeout overrides for known slow codecs (e.g., EVS, Codec2)
3. Consider progress-based timeouts instead of fixed duration

```python
# In config.py:
@dataclass(frozen=True)
class CodecConfig:
    codec_timeout: int = field(default=300, kw_only=True)
    build_timeout: int = field(default=600, kw_only=True)
```

### No Streaming Support for Large Files (Medium)

**Files:** `src/audio_codecs_suite/io/audio.py`, `src/audio_codecs_suite/core/subprocess_codec.py`

**Issue:** All audio I/O loads entire files into memory:
- `read_audio()` (line 96-135) loads full file via soundfile
- `encode()` (line 119-170) reads entire file before processing
- No chunked/streaming processing for files >1GB

**Impact:** Memory exhaustion with large audio files (e.g., hour-long recordings).

**Fix Approach:**
1. Implement streaming read/write for WAV files
2. Process audio in chunks (e.g., 10-second segments)
3. Use soxr's streaming resampling API instead of batch resampling

## Performance Bottlenecks

### Sequential Batch Processing (Medium)

**Files:** `src/audio_codecs_suite/core/pipeline.py`

**Issue:** `run_batch()` (line 105-139) processes files sequentially in a simple for-loop. No parallelization despite each file being independent.

**Impact:** Poor utilization on multi-core systems. Processing 100 files takes 100× single-file time instead of N× where N is core count.

**Fix Approach:**
```python
# In pipeline.py run_batch():
from concurrent.futures import ProcessPoolExecutor

def _process_single(args):
    return self.run(*args)

with ProcessPoolExecutor() as executor:
    tasks = [(wav, codec_name, bitrate, output_dir) for wav in wav_files]
    results = list(executor.map(_process_single, tasks))
```

### No Resampling Cache (Low)

**Files:** `src/audio_codecs_suite/core/subprocess_codec.py`

**Issue:** Every encode operation resamples audio even if the same input file is processed multiple times with different bitrates. No caching of resampled intermediate results.

**Impact:** Redundant CPU work when evaluating multiple bitrates on same input.

**Fix Approach:**
- Cache resampled PCM in temp directory with hash-based filename
- Check cache before resampling
- Implement cache invalidation strategy

## Fragile Areas

### Bitrate Mapping Tables (Medium)

**Files:** `src/audio_codecs_suite/codecs/amr.py` (line 17-26), `src/audio_codecs_suite/codecs/evs.py` (line 18-49)

**Issue:** Bitrate-to-mode mappings are hardcoded dictionaries. No validation that mappings match codec capabilities. If codec CLI changes, these tables become stale.

**Files Affected:**
- `_BITRATE_TO_MODE` in `amr.py`
- `_SR_TO_KHZ` and `_KBPS_TO_BPS` in `evs.py`

**Why Fragile:** Silent failures if codec reference implementation changes accepted values.

**Safe Modification:**
- Add runtime validation against codec help output
- Create integration tests that verify each mapping works
- Document source of each mapping (which spec version)

### Platform-Specific Build Paths (Medium)

**Files:** `src/audio_codecs_suite/setup/manager.py`, `src/audio_codecs_suite/setup/platform.py`

**Issue:** Build directories are platform-specific (`linux-x86_64`, `windows-x86_64`, etc.), but no validation that build tools match the expected platform. Cross-platform builds could produce broken binaries.

**Why Fragile:** WSL, cross-compilation, or container environments could confuse platform detection.

**Safe Modification:**
- Validate that built executables match expected platform (check PE/ELF/Mach-O headers)
- Add platform verification tests in CI
- Document supported build environments explicitly

## Test Coverage Gaps

### Subprocess Error Scenarios (High)

**Files:** `src/audio_codecs_suite/core/runners.py`, `tests/test_runners.py`

**What's Not Tested:**
- Codec subprocess returning non-zero with empty stderr
- Timeout handling under load
- Unicode characters in file paths
- Path length limits on Windows (MAX_PATH = 260 chars)

**Risk:** Production failures with edge-case inputs not caught by tests.

**Priority:** High — affects all codec operations

### Download Failure Modes (Medium)

**Files:** `src/audio_codecs_suite/setup/providers/_download.py`, `tests/test_download.py`

**What's Not Tested:**
- Partial download recovery (interrupted downloads)
- HTTP redirect handling
- Proxy server configurations
- Certificate validation failures

**Risk:** Build failures in corporate environments with proxies.

**Priority:** Medium — affects setup/installation only

### Multi-Channel Audio Preservation (Medium)

**Files:** `src/audio_codecs_suite/io/audio.py`, `src/audio_codecs_suite/core/subprocess_codec.py`

**What's Not Tested:**
- Stereo and multi-channel encoding/decoding round-trip
- Channel ordering preservation (L,R vs R,L)
- soxr resampling with multi-channel audio

**Risk:** Silent channel corruption or downmixing to mono.

**Priority:** Medium — core functionality gap

## Missing Critical Features

### No Progress Reporting for Long Operations (Medium)

**Files:** `src/audio_codecs_suite/core/pipeline.py`, `src/audio_codecs_suite/cli/commands.py`

**Problem:** Batch operations and long encodes provide no progress feedback. Users see no output for minutes during batch processing.

**Blocks:** User experience for large-scale evaluations (100+ files)

**Recommendation:**
- Add optional callback for progress reporting
- Integrate with `rich.progress` for CLI
- Emit log messages at configurable intervals

### No Audio Format Validation Before Processing (Low)

**Files:** `src/audio_codecs_suite/core/subprocess_codec.py`

**Problem:** Invalid audio files only fail during read attempt. No pre-validation of file format, sample rate, or bit depth before starting encode pipeline.

**Blocks:** Early failure detection, clearer error messages

**Recommendation:**
- Add `validate_audio_input()` function in `io/audio.py`
- Check file magic bytes before processing
- Verify sample rate is within codec capabilities before resampling

## Dependencies at Risk

### soxr Resampler (Low)

**Files:** `src/audio_codecs_suite/io/audio.py` (line 16), `pyproject.toml` (line 20)

**Risk:** soxr is a critical dependency for resampling. No fallback if soxr fails to install or produces poor quality on edge cases.

**Impact:** Cannot process audio at non-native sample rates without soxr.

**Migration Plan:**
- Document soxr as hard requirement in README
- Consider adding librosa.resample as optional fallback
- Add quality tests comparing soxr output to reference resampling

### niquests HTTP Client (Low)

**Files:** `src/audio_codecs_suite/setup/providers/_download.py` (line 9), `pyproject.toml` (line 16)

**Risk:** niquests is less common than requests. May have compatibility issues in constrained environments.

**Current Mitigation:** Falls back to curl (line 49-69)

**Recommendation:** Document niquests requirement clearly; consider standardizing on requests for broader support

## Code Complexity Concerns

### EVS Codec Option Handling (Medium)

**Files:** `src/audio_codecs_suite/codecs/evs.py` (lines 96-169)

**Issue:** `encode_args()` and `decode_args()` have complex option handling with multiple conditionals. Growing complexity as more options are added.

**Current Complexity:** 8 conditionals in encode_args, 2 in decode_args

**Recommendation:**
- Extract option validation into separate method
- Use builder pattern for command construction
- Add comprehensive unit tests for each option combination

### SubprocessCodec Base Class (Low)

**Files:** `src/audio_codecs_suite/core/subprocess_codec.py`

**Issue:** Base class handles encode/decode pipelines but has multiple extension points that subclasses must coordinate:
- `encode_args()` / `decode_args()` (required)
- `encoder_bin` / `decoder_bin` (ClassVar)
- `sample_rate` property
- Option types (EncodeOptions/DecodeOptions)

**Risk:** Subclass authors may miss subtle interactions (e.g., sample rate handling in `_get_target_sr()` vs `_decode_sample_rate()`)

**Recommendation:**
- Add template method tests verifying base class flow
- Document extension points with examples
- Consider composition over inheritance for future codecs

## Error Handling Gaps

### Silent File Deletion Failures (Low)

**Files:** `src/audio_codecs_suite/core/subprocess_codec.py`

**Issue:** Temporary file cleanup uses `unlink(missing_ok=True)` (lines 166, 218). Failures due to permissions or locks are silently ignored.

**Impact:** Disk space leaks if temp files cannot be deleted.

**Recommendation:**
- Log cleanup failures at DEBUG level
- Track temp files for batch cleanup on exit
- Use tempfile module for automatic cleanup

### Exception Chaining Inconsistency (Low)

**Files:** Throughout codebase

**Issue:** Some exceptions use `from exc` (e.g., `AudioFormatError` line 88 in `audio.py`), others use `from None` (e.g., `CodecError` line 41 in `runners.py`).

**Impact:** Inconsistent debugging experience; lost context in some error paths.

**Recommendation:**
- Standardize on `from exc` for all wrapped exceptions
- Use `from None` only when original exception is irrelevant
- Add linting rule for exception chaining

---

*Concerns audit: 2026-04-10*
