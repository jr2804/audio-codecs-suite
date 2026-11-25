# Architecture

## System Overview

Layered orchestrator with two parallel registries (codec wrappers + setup
providers) coordinated through a thin Typer CLI. Python is a build-and-subprocess
driver only — no DSP code lives in this repo.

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

## Key Abstractions

**`CodecProtocol`** (`src/audio_codecs_suite/core/codec.py`)

- ABC. Declares: `name`, `supported_bitrates`, `supported_sample_rates`,
  `EncodeOptions`, `DecodeOptions`, `default_extension`, `channels: ChannelRange`,
  `format_modes: tuple[FormatMode, ...]`.
- Abstract: `encode`, `decode`, `_encoder_file`, `_decoder_file`.
- Provides validation helpers (`validate_bitrate`, `validate_sample_rate`) and capability lookups.

**`SubprocessCodec`** (`src/audio_codecs_suite/core/subprocess_codec.py`)

- The single concrete base every codec inherits. Subclasses override only `encode_args` / `decode_args` and declare `ClassVar`s — no Python-side DSP work.
- Resolves `_bin_dir = config.cache_dir / name / platform.dir_name / "bin"` so installation paths are platform-aware.

**`FormatMode` / `ChannelRange`** (`src/audio_codecs_suite/core/codec.py`)

- Encode multi-mode codecs (EVS bandwidths, IVAS audio formats, Opus VOIP/AUDIO, SBC vs. mSBC) declaratively rather than with branchy code.

**Encode/Decode Options** (`src/audio_codecs_suite/core/options.py`)

- One frozen dataclass per codec per direction (e.g. `AMREncodeOptions`, `EVSDecodeOptions`).
- Composed via mixin types (`BitrateOptions`, `SampleRateOptions`).
- Discriminated-union aliases `EncodeOptions` / `DecodeOptions` give `ty` a typed surface across codecs.

**`SetupProvider`** (`src/audio_codecs_suite/setup/manager.py`)

- Mirrors `CodecProtocol` on the build side: abstract `download`, `build`, `encoder_name`, `decoder_name`, `license_text`; concrete `setup`, `is_installed`, `is_available`.
- `required_tools: ClassVar[frozenset[str]]` declares per-provider build prerequisites.

## Codec Registration Mechanism

1. `src/audio_codecs_suite/__init__.py` imports `audio_codecs_suite.codecs` for side effects.
2. `src/audio_codecs_suite/codecs/__init__.py` imports every per-codec module in alphabetical order.
3. Each module decorates its class with `@registry.register`, populating the singleton `registry` in `core/registry.py`.
4. Setup providers follow an analogous path: `__init__.py` imports `audio_codecs_suite.setup`; `setup/providers/__init__.py` triggers each `@register_provider` call.
5. A `passthrough` codec (`codecs/passthrough.py`) registers a no-op codec for testing the pipeline without external binaries.

**Implication:** Adding a codec is two files — `codecs/<name>.py` (runtime) and `setup/providers/<name>.py` (build) — plus the import line in each `__init__.py`.

## Subprocess Orchestration Model

- All external invocations funnel through `core/runners.py` (`run_codec_command`, `run_build_command`).
- `subprocess.run` with `shell=False`, `capture_output=True`, explicit `timeout`
  (300 s codec / 600 s build), `check=False`; non-zero exit codes → `CodecError` /
  `BuildError` carrying stderr.
- Codec wrappers never call `subprocess` directly — they only return argv lists from `encode_args` / `decode_args`.
- Raw PCM sidecar files (`.raw`) are created next to the encoded output and cleaned up in a `finally` block.

## Data Flow: Encode → Decode Pipeline

1. Typer dispatches `evaluate` → `cli/commands.py::evaluate`.
2. Builds `CodecConfig`, instantiates `Pipeline`.
3. `Pipeline.run` resolves codec via `registry.get(name)`.
4. Constructs the codec-specific `EncodeOptions` dataclass.
5. `SubprocessCodec.encode`:
   - `soundfile.read` → numpy float64 array
   - `io.audio.resample` (soxr) if input SR ≠ codec native SR
   - `io.audio.to_int16` → flat raw PCM written to a `.raw` sidecar
   - Subclass `encode_args(...)` builds the argv list
   - `core/runners.py::run_codec_command` executes with 300 s timeout
6. `SubprocessCodec.decode` mirrors the path: subprocess → raw int16 → `soundfile.write` as WAV.
7. Returns `CodecResult` carrying `input_file`, `encoded_file`, `decoded_file`.

## Architectural Constraints

- **Threading:** Single-threaded throughout. `subprocess.run` blocks the calling thread.
- **Global state:** Two module-level singletons by design — `registry` and `_providers`. `CodecConfig` is frozen.
- **Circular imports:** None; `core/codec.py` uses direct imports, `core/registry.py` uses `TYPE_CHECKING` for forward references.
- **No bundled binaries:** Repo contains only Python + `patches/` and `contrib/` C helpers.
- **No DSP in Python:** Resampling (`soxr`) and dtype conversion are the only signal operations.

## Anti-Patterns

### Inlining `subprocess.run` in a codec module

**Do this instead:** Inherit `SubprocessCodec`, return argv from `encode_args` / `decode_args`.

### Implementing DSP in Python

**Do this instead:** If the reference tool requires unusual input, prepare it via `soundfile`/`soxr`/`numpy` only and pass through the subprocess.

### Hard-coded cache paths or platform branches

**Do this instead:** Use `self._config.cache_dir` and `self._platform_info.dir_name`; wrap executables with `exe_name(...)`.

### Mutating the registry from anything other than `@registry.register`

**Do this instead:** Add a new module under `codecs/` and decorate; the `@registry.register` decorator is the only registration path.

## Error Handling

Domain-specific exceptions in `src/audio_codecs_suite/exceptions.py`:

- `CodecError` — generic encode/decode/registry failure.
- `CodecNotInstalledError` — raised when `_encoder_file()` / `_decoder_file()` is missing.
- `BuildError` — raised by setup providers and `run_build_command`.
- `AudioFormatError` — raised by I/O paths and missing encoded files.

Subprocess timeouts and non-zero exits are caught in `core/runners.py` and re-raised as `CodecError` / `BuildError` with stderr appended.
