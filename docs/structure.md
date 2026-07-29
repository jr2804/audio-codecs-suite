# Codebase Structure

## Directory Layout

```text
audio-codecs-suite/
├── AGENTS.md                       # DOX root rail
├── README.md                       # User-facing overview
├── CHANGELOG.md                    # Release notes
├── CODE_OF_CONDUCT.md
├── CONTRIBUTING.md
├── LICENSE
├── PLAN.md                         # Active planning notes
├── pyproject.toml                  # hatchling build, deps, console-script entry
├── uv.lock                         # uv lockfile
├── ruff.toml                       # ruff config (PLC0415 enforced)
├── ty.toml                         # ty type-checker config
│
├── src/
│   └── audio_codecs_suite/         # Sole package (src-layout)
│       ├── __init__.py             # Triggers codec + setup auto-registration
│       ├── __about__.py            # Dynamic version (uv-dynamic-versioning)
│       ├── __main__.py             # `python -m audio_codecs_suite` entry
│       ├── config.py               # `CodecConfig` (cache/temp dirs, frozen)
│       ├── exceptions.py           # CodecError, BuildError, …
│       ├── transcode.py            # `TranscodePipeline`, `TranscodeStep`
│       │
│       ├── cli/                    # Typer CLI surface
│       │   ├── app.py              # Typer app + `main()` entry point
│       │   ├── args.py             # Reusable typed args
│       │   └── commands.py         # list / setup / status / evaluate
│       │
│       ├── core/                   # Codec contract + runtime orchestration
│       │   ├── codec.py            # `CodecProtocol` ABC, FormatMode, ChannelRange
│       │   ├── options.py          # Frozen per-codec Encode/DecodeOptions
│       │   ├── pipeline.py         # `Pipeline` (encode→decode batch + single)
│       │   ├── registry.py         # `CodecRegistry` singleton
│       │   ├── result.py           # `CodecResult` dataclass
│       │   ├── runners.py          # `run_codec_command`, `run_build_command`
│       │   └── subprocess_codec.py # `SubprocessCodec` concrete base
│       │
│       ├── codecs/                 # 19 wrappers + passthrough
│       │   ├── __init__.py         # Imports every wrapper to trigger @register
│       │   ├── amr.py … sbc.py     # One file per codec
│       │   └── passthrough.py      # No-op codec for testing
│       │
│       ├── io/                     # Audio I/O layer
│       │   └── audio.py            # soundfile read/write, soxr resample, int16
│       │
│       └── setup/                  # Build/install machinery
│           ├── manager.py          # `SetupProvider` ABC, `SetupManager`
│           ├── platform.py         # detect_platform, detect_compiler, exe_name
│           └── providers/          # Per-codec download+build recipes
│               ├── __init__.py     # Imports every provider
│               ├── _download.py    # Shared niquests download helper
│               ├── _extract.py     # Archive extraction helpers
│               ├── _git.py         # Git clone helpers
│               ├── _patch.py       # apply_patch() for unified diffs
│               ├── _itu_helpers.py # ITU-T download helpers
│               ├── _shims.py       # Platform shims
│               ├── _pkgconfig_shim.py
│               ├── amr.py … sbc.py # One provider per codec
│               └── itu_codecs.py   # Shared ITU-T provider scaffolding
│
├── tests/                          # External test suite (pytest)
│   ├── conftest.py                 # Shared fixtures
│   ├── data/                       # test_8k.wav, test_16k.wav, batch_*.wav
│   ├── test_<codec>.py             # Per-codec tests
│   ├── test_codec.py … test_*.py   # Cross-cutting tests
│   └── test_integration.py         # End-to-end with installed codecs
│
├── patches/                        # Source patches applied during build
│   └── g723.1-typedef-gcc.patch
│
├── contrib/                        # Hand-written C glue
│   ├── g722_cli.c
│   └── Makefile.g722
│
├── docs/                           # Documentation
│   ├── architecture.md             # This file
│   ├── conventions.md
│   ├── integrations.md
│   ├── stack.md
│   ├── structure.md
│   ├── testing.md
│   ├── api.md
│   ├── index.md
│   ├── setup.md
│   └── codecs/                     # Per-codec reference notes
│
├── .agents/                        # DOX hierarchy
│   ├── ONBOARDING.md
│   ├── POLICIES.md
│   ├── FILES.md
│   ├── HISTORY.md
│   ├── MAINTENANCE.md
│   └── skills/                     # Agent skills (gitignored)
│
└── .config/mise/                   # mise per-project config
    ├── config.toml
    ├── config.windows.toml
    └── conf.d/*.toml
```

## Directory Purposes

| Directory | Purpose |
|-----------|---------|
| `src/audio_codecs_suite/` | Sole package, src-layout. Importing triggers codec + provider registration. |
| `src/audio_codecs_suite/cli/` | Typer command surface. `app.py` defines the app; `commands.py` registers commands; `args.py` exposes reusable argument types. |
| `src/audio_codecs_suite/core/` | Stable contracts and runtime plumbing. `codec.py` is the protocol; `subprocess_codec.py` is the concrete base; `registry.py` and `runners.py` are infrastructure singletons. |
| `src/audio_codecs_suite/codecs/` | One file per codec. Each declares `ClassVar`s, overrides `encode_args`/`decode_args`, and decorates with `@registry.register`. |
| `src/audio_codecs_suite/io/` | Thin wrappers around `soundfile` and `soxr`. The only place where DSP-adjacent operations are allowed. |
| `src/audio_codecs_suite/setup/` | Mirrors `codecs/` for the build/install side. `manager.py` houses `SetupProvider` ABC and `SetupManager`; `platform.py` resolves OS/arch; `providers/` contains one recipe per codec. |
| `tests/` | External pytest suite. Sample WAVs in `tests/data/`. |
| `patches/` | Source patches applied during build (e.g. fixing typedef collisions). |
| `contrib/` | Hand-written C scaffolding (e.g. CLI front-end for ITU G.722 reference library). |
| `docs/` | Reference documentation. |
| `.agents/` | DOX hierarchy — agent instructions and project knowledge. |

## Key File Locations

**Entry Points:**

- `src/audio_codecs_suite/cli/app.py` — `main()` for the `audio-codecs` console script
- `src/audio_codecs_suite/__main__.py` — `python -m audio_codecs_suite`
- `src/audio_codecs_suite/__init__.py` — Public API surface

**Configuration:**

- `pyproject.toml` — deps, hatchling target, console script
- `ruff.toml` — lint rules; `PLC0415` enforced
- `ty.toml` — type checker config
- `.config/mise/config.toml` — mise tools
- `.config/mise/conf.d/*.toml` — mise tasks
- `src/audio_codecs_suite/config.py` — `CodecConfig` (single source of truth for cache/temp paths)

**Core Logic:**

- `src/audio_codecs_suite/core/codec.py` — `CodecProtocol` ABC + capability types
- `src/audio_codecs_suite/core/subprocess_codec.py` — concrete encode/decode pipeline
- `src/audio_codecs_suite/core/registry.py` — `registry` singleton
- `src/audio_codecs_suite/core/pipeline.py` — `Pipeline` orchestrator
- `src/audio_codecs_suite/setup/manager.py` — `SetupProvider` + `SetupManager`
- `src/audio_codecs_suite/transcode.py` — multi-step transcode pipeline

## Where to Add New Code

**New codec wrapper (runtime side):**

- File: `src/audio_codecs_suite/codecs/<name>.py`
- Inherit `SubprocessCodec`, decorate with `@registry.register`
- Add import in `codecs/__init__.py`
- Add `<Name>EncodeOptions` / `<Name>DecodeOptions` to `core/options.py` and the unions in `core/codec.py`
- Tests: `tests/test_<name>.py`

**New build/setup recipe:**

- File: `src/audio_codecs_suite/setup/providers/<name>.py`
- Inherit `SetupProvider`, decorate with `@register_provider`
- Implement `download()`, `build()`, `encoder_name`, `decoder_name`, `license_text()`
- Add import to `setup/providers/__init__.py`
- Add `mise run build-<name>` task in `.config/mise/conf.d/build.toml`
- Tests: extend `tests/test_setup.py` or `tests/test_providers_extra.py`

**New CLI command:**

- Add `@app.command()` function in `cli/commands.py`
- Reuse argument annotations from `cli/args.py`
- Tests: `tests/test_cli.py` using `typer.testing.CliRunner`

**Shared utilities:**

- Audio/DSP helpers → `io/audio.py`
- Subprocess plumbing → `core/runners.py` (do not call `subprocess.run` elsewhere)
- Platform/OS detection → `setup/platform.py`
- Custom errors → `exceptions.py`
