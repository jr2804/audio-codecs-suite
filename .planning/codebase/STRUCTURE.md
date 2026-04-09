# Codebase Structure

**Analysis Date:** 2026-04-10

## Directory Layout

```
audio-codecs-suite/
├── src/audio_codecs_suite/   # Main package source code
├── tests/                    # Test files (co-located tests not used)
├── docs/                     # Documentation
├── docs/codecs/              # Per-codec documentation
├── patches/                  # Source code patches for codecs
├── contrib/                  # Contributed scripts or tools
├── .config/mise/             # Mise task runner configuration
├── .agents/skills/           # AI agent skills for this project
└── .planning/codebase/       # Codebase analysis documents
```

## Directory Purposes

**src/audio_codecs_suite/cli/:**
- Purpose: Command-line interface implementation
- Contains: Typer app, command functions, argument type definitions
- Key files: `cli/app.py` (Typer app), `cli/commands.py` (command implementations), `cli/args.py` (argument types)

**src/audio_codecs_suite/core/:**
- Purpose: Core abstractions and pipeline orchestration
- Contains: Codec protocol, base classes, registry, pipeline, options dataclasses
- Key files: `core/codec.py` (CodecProtocol), `core/subprocess_codec.py` (SubprocessCodec base), `core/pipeline.py` (Pipeline class), `core/registry.py` (CodecRegistry), `core/options.py` (option dataclasses), `core/runners.py` (subprocess helpers)

**src/audio_codecs_suite/codecs/:**
- Purpose: Concrete codec implementations
- Contains: One Python file per supported codec
- Key files: `codecs/amr.py`, `codecs/evs.py`, `codecs/opus.py`, `codecs/g722.py`, `codecs/sbc.py`, `codecs/passthrough.py`

**src/audio_codecs_suite/setup/:**
- Purpose: Codec download and build orchestration
- Contains: SetupManager, SetupProvider base, platform detection
- Key files: `setup/manager.py` (SetupManager, SetupProvider), `setup/platform.py` (OS detection), `setup/providers/` (per-codec providers)

**src/audio_codecs_suite/setup/providers/:**
- Purpose: Per-codec download/build recipes
- Contains: One Python file per codec requiring external setup
- Key files: `providers/amr.py`, `providers/evs.py`, `providers/opus.py`, `providers/_download.py` (download helper)

**src/audio_codecs_suite/io/:**
- Purpose: Audio file I/O and signal processing
- Contains: Read/write functions, resampling, format conversion
- Key files: `io/audio.py` (AudioData, AudioInfo, read/write functions)

**src/audio_codecs_suite/:**
- Purpose: Package root with configuration and exceptions
- Contains: Config, exceptions, package initialization
- Key files: `config.py` (CodecConfig), `exceptions.py` (custom exceptions), `__init__.py` (package init with auto-registration), `__main__.py` (CLI entry point)

## Key File Locations

**Entry Points:**
- `src/audio_codecs_suite/__main__.py`: Python module entry (`python -m audio_codecs_suite`)
- `src/audio_codecs_suite/cli/app.py`: CLI app definition (Typer)
- `src/audio_codecs_suite/__init__.py`: Package initialization with codec registration

**Configuration:**
- `src/audio_codecs_suite/config.py`: CodecConfig dataclass (cache/temp directories)
- `.config/mise/tasks.toml`: Mise task definitions (test, lint, format)
- `pyproject.toml`: Project metadata, dependencies, build configuration

**Core Logic:**
- `src/audio_codecs_suite/core/codec.py`: CodecProtocol abstract base class
- `src/audio_codecs_suite/core/subprocess_codec.py`: SubprocessCodec template implementation
- `src/audio_codecs_suite/core/pipeline.py`: Pipeline orchestration class
- `src/audio_codecs_suite/core/registry.py`: CodecRegistry singleton

**Testing:**
- `tests/`: Test directory (separate from source)
- `tests/data/`: Test audio samples and fixtures

## Naming Conventions

**Files:**
- Snake case: `amr.py`, `subprocess_codec.py`, `audio.py`
- Test files: Not co-located — separate `tests/` directory
- Provider files: `providers/<codec>.py` (e.g., `providers/amr.py`)

**Directories:**
- Lowercase with underscores: `audio_codecs_suite`, `setup`, `core`
- Codec implementations: `codecs/`
- Setup providers: `setup/providers/`

**Classes:**
- PascalCase: `CodecProtocol`, `SubprocessCodec`, `SetupManager`, `Pipeline`
- Dataclasses: `CodecConfig`, `AudioData`, `AudioInfo`, `CodecResult`
- Exceptions: `<ErrorType>Error` (e.g., `CodecError`, `BuildError`)

**Functions:**
- Snake case: `run_codec_command()`, `read_audio()`, `resample()`
- Private methods: Leading underscore (e.g., `_encoder_path()`, `_run_codec()`)

## Where to Add New Code

**New Codec Implementation:**
- Primary code: `src/audio_codecs_suite/codecs/<codec_name>.py`
- Setup provider (if needs download/build): `src/audio_codecs_suite/setup/providers/<codec_name>.py`
- Options dataclass: `src/audio_codecs_suite/core/options.py` (add new composed dataclass)
- Register codec: Use `@registry.register` decorator on codec class
- Register provider: Use `@register_provider` decorator on provider class

**New Utilities:**
- Audio I/O helpers: `src/audio_codecs_suite/io/audio.py`
- Subprocess helpers: `src/audio_codecs_suite/core/runners.py`
- Platform detection: `src/audio_codecs_suite/setup/platform.py`

**New CLI Commands:**
- Command function: `src/audio_codecs_suite/cli/commands.py` (add function with `@app.command()` decorator)
- Argument types: `src/audio_codecs_suite/cli/args.py` (add type alias with Typer options)

**New Exceptions:**
- Location: `src/audio_codecs_suite/exceptions.py`
- Pattern: Inherit from `CodecError` base class

## Special Directories

**~/.cache/audio-codecs-suite/:**
- Purpose: Storage for downloaded/built codec binaries
- Generated: Yes — created at runtime
- Committed: No — in `.gitignore`
- Structure: `<codec>/<platform>/bin/` (e.g., `amr/linux-x64/bin/encoder`)

**patches/:**
- Purpose: Source code patches applied during codec builds
- Generated: No — maintained manually
- Committed: Yes
- Usage: Referenced by setup providers when building codecs

**docs/codecs/:**
- Purpose: Per-codec documentation (supported bitrates, sample rates, notes)
- Generated: No — maintained manually
- Committed: Yes

**tests/data/:**
- Purpose: Test audio samples and fixtures
- Generated: No — maintained manually
- Committed: Yes (small files only)

## Module Dependencies

```
cli/
  ├── depends on: core/, setup/, io/, config/
  └── imports: Pipeline, registry, SetupManager, CodecConfig

codecs/
  ├── depends on: core/, io/, config/
  └── imports: SubprocessCodec, registry, options dataclasses

core/
  ├── depends on: io/, config/, setup/, exceptions/
  └── imports: audio functions, CodecConfig, runners

setup/
  ├── depends on: core/, config/, exceptions/
  └── imports: runners, platform detection, download helpers

io/
  ├── depends on: exceptions/
  └── imports: soundfile, numpy, soxr (external only)
```

## Cross-Module Registration

**Codec Registration:**
- File: `src/audio_codecs_suite/__init__.py`
- Mechanism: `import audio_codecs_suite.codecs` triggers module-level `@registry.register` decorators
- Result: All codecs in `codecs/` auto-register on package import

**Provider Registration:**
- File: `src/audio_codecs_suite/setup/__init__.py`
- Mechanism: `import audio_codecs_suite.setup` triggers `@register_provider` decorators
- Result: All providers in `setup/providers/` auto-register on package import

---

*Structure analysis: 2026-04-10*
