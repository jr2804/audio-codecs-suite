<!-- refreshed: 2026-05-31 -->
# Architecture

**Analysis Date:** 2026-05-31

## System Overview

```text
┌─────────────────────────────────────────────────────────────────┐
│                          CLI Layer (Typer)                       │
│  `src/audio_codecs_suite/cli/app.py`  `cli/commands.py`          │
│  Commands: list · setup · status · evaluate                      │
└──────────────┬──────────────────────────────────┬───────────────┘
               │                                  │
               ▼                                  ▼
┌──────────────────────────┐      ┌──────────────────────────────┐
│   Pipeline / Transcode   │      │      SetupManager            │
│   `core/pipeline.py`     │      │   `setup/manager.py`         │
│   `transcode.py`         │      │   download → build → install │
└──────────────┬───────────┘      └──────────────┬───────────────┘
               │                                  │
               ▼                                  ▼
┌──────────────────────────┐      ┌──────────────────────────────┐
│      Codec Registry      │      │     Provider Registry        │
│   `core/registry.py`     │      │   `setup/manager.py`         │
│   name → CodecProtocol   │      │   name → SetupProvider       │
└──────────────┬───────────┘      └──────────────┬───────────────┘
               │                                  │
               ▼                                  ▼
┌──────────────────────────┐      ┌──────────────────────────────┐
│   SubprocessCodec base   │      │   SetupProvider subclasses   │
│  `core/subprocess_codec` │      │  `setup/providers/*.py`      │
│  ┌────────────────────┐  │      │  download() / build()        │
│  │ encode → resample  │  │      └──────────────┬───────────────┘
│  │ → int16 → raw PCM  │  │                     │
│  │ → run subprocess   │  │                     ▼
│  └────────┬───────────┘  │      ┌──────────────────────────────┐
│           │               │      │  ~/.cache/audio-codecs-suite/│
│           ▼               │      │  <codec>/<platform>/bin/     │
│  `core/runners.py`        │◀─────┤  encoder(.exe)  decoder(.exe)│
│  subprocess.run(timeout)  │      └──────────────────────────────┘
└──────────────┬───────────┘
               │
               ▼
┌──────────────────────────────────────────────────────────────────┐
│        External SDO Reference C Binary (3GPP / ITU-T / IETF)     │
│        gcc/clang-built per-platform; never bundled in repo       │
└──────────────────────────────────────────────────────────────────┘
```

## Component Responsibilities

| Component | Responsibility | File |
|-----------|----------------|------|
| Typer app | CLI entry, version flag, registers commands | `src/audio_codecs_suite/cli/app.py` |
| CLI commands | `list` / `setup` / `status` / `evaluate` handlers | `src/audio_codecs_suite/cli/commands.py` |
| CLI args | Typed annotations for typer Options/Arguments | `src/audio_codecs_suite/cli/args.py` |
| `CodecConfig` | Cache/temp dir resolution (XDG-aware, frozen) | `src/audio_codecs_suite/config.py` |
| `CodecProtocol` | ABC defining encode/decode contract + capabilities | `src/audio_codecs_suite/core/codec.py` |
| `SubprocessCodec` | Concrete base: read → resample → int16 → exec | `src/audio_codecs_suite/core/subprocess_codec.py` |
| `CodecRegistry` | Name → codec class lookup, instantiation, listing | `src/audio_codecs_suite/core/registry.py` |
| Encode/Decode Options | Frozen per-codec dataclasses (composed by mixins) | `src/audio_codecs_suite/core/options.py` |
| `Pipeline` | Single/batch encode→decode orchestration | `src/audio_codecs_suite/core/pipeline.py` |
| `TranscodePipeline` | Sequential multi-codec transcoding | `src/audio_codecs_suite/transcode.py` |
| `run_codec_command` / `run_build_command` | `subprocess.run` wrappers with timeout + error mapping | `src/audio_codecs_suite/core/runners.py` |
| Audio I/O | `soundfile` read/write, `soxr` resample, int16 conversion | `src/audio_codecs_suite/io/audio.py` |
| `SetupProvider` | ABC for download/build recipes per codec | `src/audio_codecs_suite/setup/manager.py` |
| `SetupManager` | Iterates providers, runs `setup_all` / `setup_codec` | `src/audio_codecs_suite/setup/manager.py` |
| Platform detection | `detect_platform`, `detect_compiler`, `exe_name` | `src/audio_codecs_suite/setup/platform.py` |
| Exceptions | `CodecError`, `BuildError`, `CodecNotInstalledError`, `AudioFormatError` | `src/audio_codecs_suite/exceptions.py` |

## Pattern Overview

**Overall:** Layered orchestrator with two parallel registries (codec wrappers + setup providers) coordinated through a thin Typer CLI. Python is a build-and-subprocess driver only — no DSP code lives in this repo.

**Key Characteristics:**
- Two-registry split: runtime (`core/registry.py`) vs. build-time (`setup/manager.py::_providers`).
- Auto-registration on import via decorator `@registry.register` (codecs) and `@register_provider` (setup providers).
- Single abstract surface (`CodecProtocol`) with one concrete base (`SubprocessCodec`) covering all 19 codecs.
- Every per-codec module is small and declarative: `ClassVar`s + `encode_args` / `decode_args` overrides.
- Strict separation between repo (Python only) and platform-specific built binaries (`~/.cache/audio-codecs-suite/<codec>/<platform>/bin/`).

## Layers

**CLI layer** (`src/audio_codecs_suite/cli/`)
- Purpose: Surface user commands via Typer; format with Rich.
- Depends on: `core.pipeline`, `core.registry`, `setup.manager`, `config`.
- Used by: console-script entry `audio-codecs` (declared in `pyproject.toml`).

**Core orchestration layer** (`src/audio_codecs_suite/core/`)
- Purpose: Codec contract, registry, encode/decode pipeline, subprocess plumbing.
- Depends on: `io.audio`, `config`, `exceptions`, `setup.platform` (for `exe_name`/`detect_platform`).
- Used by: codecs, CLI, transcode.

**Codec wrappers layer** (`src/audio_codecs_suite/codecs/`)
- Purpose: One module per codec — declares capabilities and builds CLI args.
- Depends on: `core.subprocess_codec`, `core.options`, `core.registry`.
- Used by: registry singleton (populated at import time).

**Setup layer** (`src/audio_codecs_suite/setup/`)
- Purpose: Download sources (`niquests`, `git clone`), apply patches, run `make`/`cmake`, place binaries.
- Depends on: `core.runners` (`run_build_command`), `setup.platform`, `exceptions`.
- Used by: `audio-codecs setup` CLI command.

**I/O layer** (`src/audio_codecs_suite/io/`)
- Purpose: Wraps `soundfile` + `soxr`; produces/consumes int16 raw PCM the C codecs expect.
- Depends on: only `numpy`, `soundfile`, `soxr`, `exceptions`.
- Used by: `SubprocessCodec`, `TranscodePipeline`.

## Data Flow

### Encode → decode pipeline (the `evaluate` command)

1. Typer dispatches `evaluate` → `cli/commands.py::evaluate` (`src/audio_codecs_suite/cli/commands.py:107`).
2. Builds `CodecConfig`, instantiates `Pipeline` (`src/audio_codecs_suite/core/pipeline.py:31`).
3. `Pipeline.run` resolves codec via `registry.get(name)` (`src/audio_codecs_suite/core/registry.py:48`).
4. Constructs the codec-specific `EncodeOptions` dataclass (`core/pipeline.py::_build_encode_opts`).
5. `SubprocessCodec.encode` (`src/audio_codecs_suite/core/subprocess_codec.py:122`):
   - `soundfile.read` → numpy float64 array
   - `io.audio.resample` (soxr) if input SR ≠ codec native SR
   - `io.audio.to_int16` → flat raw PCM written to a `.raw` sidecar
   - Subclass `encode_args(...)` builds the argv list
   - `core/runners.py::run_codec_command` executes with 300 s timeout
6. `SubprocessCodec.decode` mirrors the path: subprocess → raw int16 → `soundfile.write` as WAV.
7. Returns `CodecResult` (`src/audio_codecs_suite/core/result.py`) carrying `input_file`, `encoded_file`, `decoded_file`.

### Setup flow (the `setup` command)

1. `cli/commands.py::setup` builds a `SetupManager` (`src/audio_codecs_suite/setup/manager.py:238`).
2. `SetupProvider.setup` short-circuits if `is_installed()` (`setup/manager.py:123`).
3. Otherwise tries `download_prebuilt()`; falls back to `download()` + `build()`.
4. Build commands run via `core/runners.py::run_build_command` (600 s timeout, `BuildError` on non-zero).
5. Resulting executables land in `<cache_dir>/<codec>/<platform_dir>/bin/`, where `CodecProtocol.is_installed` later finds them.

**State:** No mutable global state beyond the two module-level singletons (`registry` in `core/registry.py:98` and `_providers` in `setup/manager.py:192`). `CodecConfig` is a frozen dataclass.

## Key Abstractions

**`CodecProtocol`** (`src/audio_codecs_suite/core/codec.py:176`)
- ABC. Declares: `name`, `supported_bitrates`, `supported_sample_rates`, `EncodeOptions`, `DecodeOptions`, `default_extension`, `channels: ChannelRange`, `format_modes: tuple[FormatMode, ...]`.
- Abstract: `encode`, `decode`, `_encoder_file`, `_decoder_file`.
- Provides validation helpers (`validate_bitrate`, `validate_sample_rate`) and capability lookups (`get_channel_range`, `get_format_mode`, `supports_channel_count`).

**`SubprocessCodec`** (`src/audio_codecs_suite/core/subprocess_codec.py:47`)
- The single concrete base every codec inherits. Subclasses override only `encode_args` / `decode_args` and declare `ClassVar`s — no Python-side DSP work.
- Resolves `_bin_dir = config.cache_dir / name / platform.dir_name / "bin"` so installation paths are platform-aware automatically.

**`FormatMode` / `ChannelRange` / `MetadataRequirement`** (`src/audio_codecs_suite/core/codec.py`)
- Encode multi-mode codecs (EVS bandwidths, IVAS audio formats, Opus VOIP/AUDIO, SBC vs. mSBC) declaratively rather than with branchy code.

**Encode/Decode Options** (`src/audio_codecs_suite/core/options.py`)
- One frozen dataclass per codec per direction (e.g. `AMREncodeOptions`, `EVSDecodeOptions`).
- Composed via mixin types (`BitrateOptions`, `SampleRateOptions`) so `SubprocessCodec` can use `isinstance(opts, SampleRateOptions)` to extract the target sample rate.
- Discriminated-union aliases `EncodeOptions` / `DecodeOptions` give `ty` a typed surface across codecs.

**`SetupProvider`** (`src/audio_codecs_suite/setup/manager.py:27`)
- Mirrors `CodecProtocol` on the build side: abstract `download`, `build`, `encoder_name`, `decoder_name`, `license_text`; concrete `setup`, `is_installed`, `is_available`.
- `required_tools: ClassVar[frozenset[str]]` declares per-provider build prerequisites (`make` vs `cmake`).

## Codec Registration Mechanism

1. Top-level `src/audio_codecs_suite/__init__.py:6` imports `audio_codecs_suite.codecs` for side effects.
2. `src/audio_codecs_suite/codecs/__init__.py` imports every per-codec module in alphabetical order (`amr`, `amr_wb`, `codec2`, …, `sbc`).
3. Each module decorates its class with `@registry.register` (e.g. `src/audio_codecs_suite/codecs/amr.py:30`), populating the singleton `registry` in `core/registry.py:98`.
4. Setup providers follow an analogous path: `__init__.py:7` imports `audio_codecs_suite.setup`; `setup/providers/__init__.py` triggers each `@register_provider` call (`setup/manager.py:195`).
5. A `passthrough` codec (`codecs/passthrough.py`) registers a no-op codec for testing the pipeline without external binaries.

**Implication:** Adding a codec is two files — `codecs/<name>.py` (runtime) and `setup/providers/<name>.py` (build) — plus the import line in each `__init__.py`. No central registry edit beyond the import.

## Subprocess Orchestration Model

- All external invocations funnel through `core/runners.py` (`run_codec_command`, `run_build_command`).
- `subprocess.run` is called with `shell=False`, `capture_output=True`, explicit `timeout` (300 s codec / 600 s build), and `check=False`; non-zero exit codes are translated to `CodecError` / `BuildError` carrying stderr.
- The `# noqa: S603` markers in `runners.py:32` and `:68` document that input is constructed from typed args, not user strings.
- Codec wrappers never call `subprocess` directly — they only return argv lists from `encode_args` / `decode_args`. This keeps timeout/error handling centralized.
- Raw PCM sidecar files (`.raw`) are created next to the encoded output, fed to the C tool, and unconditionally `unlink(missing_ok=True)`-ed in a `finally` block (`subprocess_codec.py:170`).

## CLI Command Structure

Entry point declared in `pyproject.toml` as console script `audio-codecs = "audio_codecs_suite.cli.app:main"`. Module-runnable via `python -m audio_codecs_suite` (`src/audio_codecs_suite/__main__.py`).

| Command | Handler | Purpose |
|---------|---------|---------|
| `list` | `cli/commands.py:19` | Rich table of all registered codecs + install status |
| `setup [codec] [--all] [--show-licenses]` | `cli/commands.py:39` | Run a `SetupProvider` (one or all) |
| `status` | `cli/commands.py:144` | Plain-text count of installed codecs |
| `evaluate <input> <codec> --bitrate ...` | `cli/commands.py:106` | Single file or directory batch encode→decode |

Note: AGENTS.md mentions `encode` / `decode` subcommands, but only `list`, `setup`, `status`, and `evaluate` are wired up in `cli/commands.py` today. Direct encode-only / decode-only access is via the Python API (`registry.get(name).encode(...)`).

## Architectural Constraints

- **Threading:** Single-threaded throughout. `subprocess.run` blocks the calling thread; no asyncio, no thread pools.
- **Global state:** Two module-level singletons by design — `registry` (`core/registry.py:98`) and `_providers` (`setup/manager.py:192`). `CodecConfig` is frozen.
- **Circular imports:** None; `core/codec.py` uses `from audio_codecs_suite.core.options import ...` directly, and `core/registry.py` uses `TYPE_CHECKING` to forward-reference `CodecProtocol` and `CodecConfig`.
- **No bundled binaries:** Repo contains only Python + a small `patches/` and `contrib/` set of C helpers; binaries always live in `~/.cache/audio-codecs-suite/`.
- **Linter rule `PLC0415`:** Imports must be top-of-module; the only exceptions are deliberate import-for-side-effect lines after `app` is created in `cli/app.py:49`.
- **No DSP in Python:** Resampling (`soxr`) and dtype conversion are the only signal operations; everything else is a subprocess call.

## Anti-Patterns

### Inlining `subprocess.run` in a codec module

**What happens:** A new codec calls `subprocess.run` directly to invoke its reference binary.
**Why it's wrong:** Bypasses the timeout, error translation, and stderr-capture done in `core/runners.py`; produces inconsistent error UX.
**Do this instead:** Inherit `SubprocessCodec`, return argv from `encode_args` / `decode_args`. See `src/audio_codecs_suite/codecs/amr.py:57`.

### Implementing DSP in Python

**What happens:** A wrapper does its own bit-packing, framing, or perceptual coding in Python.
**Why it's wrong:** Project core principle is that the SDO reference C code is the source of truth. Python-side DSP would diverge from the standard.
**Do this instead:** If the reference tool requires unusual input, prepare it via `soundfile`/`soxr`/`numpy` only and pass through the subprocess. The transcode path in `transcode.py` shows how to chain codecs without DSP.

### Hard-coded cache paths or platform branches

**What happens:** A provider hard-codes `~/.cache/...` or `if sys.platform == "win32"`.
**Why it's wrong:** Ignores `CodecConfig.cache_dir` (XDG-aware) and `setup.platform.detect_platform()`/`exe_name()`.
**Do this instead:** Use `self._config.cache_dir` and `self._platform_info.dir_name`; wrap executables with `exe_name(...)` (`src/audio_codecs_suite/setup/platform.py`).

### Mutating the registry from anything other than `@registry.register`

**What happens:** Code reaches into `registry._codecs` or re-registers under a different name.
**Why it's wrong:** Breaks the import-time invariant that names are unique (`core/registry.py:42` raises `CodecError` on duplicates) and undermines the auto-discovery contract.
**Do this instead:** Add a new module under `codecs/` and decorate; the `_register()` pattern referenced in AGENTS.md is implemented as the `@registry.register` decorator.

## Error Handling

**Strategy:** Domain-specific exceptions in `src/audio_codecs_suite/exceptions.py`:
- `CodecError` — generic encode/decode/registry failure.
- `CodecNotInstalledError` — raised when `_encoder_file()` / `_decoder_file()` is missing (`subprocess_codec.py:133`).
- `BuildError` — raised by setup providers and `run_build_command`.
- `AudioFormatError` — raised by I/O paths and missing encoded files.

Subprocess timeouts and non-zero exits are caught in `core/runners.py` and re-raised as `CodecError` / `BuildError` with stderr appended.

## Cross-Cutting Concerns

**Logging:** `logging.getLogger(__name__)` in modules that need it (e.g. `subprocess_codec.py:37`). Only a `logger.warning` for non-standard resampling is currently emitted.
**Validation:** Centralized in `CodecProtocol.validate_bitrate` / `validate_sample_rate` (`core/codec.py:319`).
**Authentication:** Not applicable — no network services beyond unauthenticated source downloads via `niquests`.
**Configuration:** Single source of truth is `CodecConfig` (`config.py`); platform info is computed on demand via `setup/platform.py::detect_platform`. No env var leaks beyond `XDG_CACHE_HOME`.

---

*Architecture analysis: 2026-05-31*
