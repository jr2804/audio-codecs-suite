# Architecture

**Analysis Date:** 2026-04-10

## Pattern Overview

**Overall:** Subprocess Orchestration Pattern

The Audio Codecs Suite is a Python wrapper that orchestrates external C reference implementations via subprocess calls. Python never implements codec algorithms — it manages download, build, and execution of official SDO (Standards Development Organization) reference code.

**Key Characteristics:**
- Subprocess-based codec execution (C binaries via CLI)
- Provider pattern for codec setup (download/build recipes)
- Registry pattern for codec discovery and instantiation
- Composition over inheritance for codec options
- Layered architecture with clear module boundaries

## Layers

**CLI Layer:**
- Purpose: Command-line interface for user interaction
- Location: `src/audio_codecs_suite/cli/`
- Contains: Typer app, command implementations, argument definitions
- Depends on: Core layer (Pipeline, Registry), Setup layer (SetupManager)
- Used by: End users via `audio-codecs` command

**Core Layer:**
- Purpose: Codec protocol definition and pipeline orchestration
- Location: `src/audio_codecs_suite/core/`
- Contains: CodecProtocol, SubprocessCodec base, Pipeline, Registry, options dataclasses
- Depends on: IO layer, Config, Exceptions
- Used by: CLI layer, external code using the package

**Codec Implementation Layer:**
- Purpose: Concrete codec wrappers implementing CodecProtocol
- Location: `src/audio_codecs_suite/codecs/`
- Contains: One file per codec (AMR, EVS, G.722, Opus, etc.)
- Depends on: Core layer (SubprocessCodec, registry), IO layer
- Used by: Core layer via registry

**Setup Layer:**
- Purpose: Download and build external reference implementations
- Location: `src/audio_codecs_suite/setup/`
- Contains: SetupManager, SetupProvider base, per-codec providers
- Depends on: Platform detection, runners for build commands
- Used by: CLI layer for `audio-codecs setup` command

**IO Layer:**
- Purpose: Audio file I/O and signal processing utilities
- Location: `src/audio_codecs_suite/io/`
- Contains: Audio read/write, resampling (soxr), format conversion
- Depends on: soundfile, numpy, soxr libraries
- Used by: Core layer (SubprocessCodec) for audio preprocessing

## Data Flow

**Encode/Decode Pipeline:**

1. CLI receives command (`audio-codecs evaluate input.wav amr --bitrate 12.2`)
2. `Pipeline.run()` instantiates codec from registry
3. `SubprocessCodec.encode()` executes:
   - Read audio file via `soundfile` → float64 numpy array
   - Resample to codec's native rate via `soxr` (if needed)
   - Convert to int16 PCM → write raw `.raw` file
   - Build codec-specific CLI command via `encode_args()`
   - Execute subprocess → encoded bitstream file
   - Clean up temporary raw PCM file
4. `SubprocessCodec.decode()` executes:
   - Build codec-specific CLI command via `decode_args()`
   - Execute subprocess → raw PCM output
   - Read raw PCM → write WAV file
   - Clean up temporary raw PCM file
5. Return `CodecResult` with paths to encoded and decoded files

**Setup/Build Flow:**

1. CLI receives command (`audio-codecs setup amr`)
2. `SetupManager.setup_codec()` retrieves provider from registry
3. `SetupProvider.setup()` executes:
   - Check if already installed → return early if yes
   - Try pre-built binaries (if provider supports)
   - Download source code via `download()`
   - Build via `build()` using `make`/`cmake`
   - Move executables to `~/.cache/audio-codecs-suite/<codec>/<platform>/bin/`
4. Return path to binary directory

## Key Abstractions

**CodecProtocol:**
- Purpose: Interface contract for all codec implementations
- Examples: `src/audio_codecs_suite/core/codec.py`
- Pattern: Abstract base class with `encode()`, `decode()`, `_encoder_path()`, `_decoder_path()`

**SubprocessCodec:**
- Purpose: Base class handling audio I/O pipeline for subprocess-based codecs
- Examples: `src/audio_codecs_suite/core/subprocess_codec.py`
- Pattern: Template method pattern — subclasses implement `encode_args()` and `decode_args()` only

**SetupProvider:**
- Purpose: Interface for codec download/build recipes
- Examples: `src/audio_codecs_suite/setup/manager.py`, `src/audio_codecs_suite/setup/providers/amr.py`
- Pattern: Strategy pattern — each provider knows how to build its specific codec

**CodecRegistry:**
- Purpose: Central registry for codec discovery and instantiation
- Examples: `src/audio_codecs_suite/core/registry.py`
- Pattern: Singleton registry with decorator-based registration

**Options Dataclasses:**
- Purpose: Type-safe encode/decode parameters
- Examples: `src/audio_codecs_suite/core/options.py`
- Pattern: Composition over inheritance — mix in option groups (BitrateOptions, DtxOptions, etc.)

## Entry Points

**CLI Entry Point:**
- Location: `src/audio_codecs_suite/cli/app.py`
- Triggers: `audio-codecs` command invocation
- Responsibilities: Typer app setup, command registration, version display

**Python Entry Point:**
- Location: `src/audio_codecs_suite/__main__.py`
- Triggers: `python -m audio_codecs_suite`
- Responsibilities: Import and call `main()` from CLI app

**Package Initialization:**
- Location: `src/audio_codecs_suite/__init__.py`
- Triggers: `import audio_codecs_suite`
- Responsibilities: Import codecs and setup modules to trigger auto-registration

## Error Handling

**Strategy:** Custom exception hierarchy with context-rich messages

**Patterns:**
- `CodecError` — Base exception for all codec operations
- `CodecNotInstalledError` — Codec not built/installed, includes setup hint
- `AudioFormatError` — Invalid input file format or parameters
- `BuildError` — Download or build failure, includes codec name and detail

**Exception Flow:**
```python
try:
    result = subprocess.run(cmd, capture_output=True, text=True)
except subprocess.TimeoutExpired:
    raise CodecError(f"{codec_name} encoding timed out") from None

if result.returncode != 0:
    raise CodecError(f"{codec_name} encoding failed: {result.stderr}")
```

## Cross-Cutting Concerns

**Logging:** Console output via Rich (CLI only). No application logging framework — errors surfaced via exceptions.

**Validation:** 
- Bitrate validation: `codec.validate_bitrate(bitrate)` against `supported_bitrates`
- Sample rate validation: `codec.validate_sample_rate(sample_rate)` against `supported_sample_rates`
- File existence checks before operations

**Authentication:** Not applicable — all sources are public (3GPP, ITU-T, GitHub)

**Configuration:** 
- `CodecConfig` dataclass controls cache directory, temp directory, cleanup behavior
- Environment variable `XDG_CACHE_HOME` respected for cache location
- Platform-aware paths for Windows/Linux/macOS

---

*Architecture analysis: 2026-04-10*
