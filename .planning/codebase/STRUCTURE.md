# Codebase Structure

**Analysis Date:** 2026-05-31

## Directory Layout

```
audio-codecs-suite/
├── AGENTS.md                       # Agent onboarding (commands, conventions, constraints)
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
├── .mise.toml                      # mise tasks: build-<codec>, test, lint, …
├── .pre-commit-config.yaml
├── .slopconfig.yaml                # stop-slop config
├── opencode.json                   # opencode workspace config
├── skills-lock.json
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
│       │   ├── __init__.py
│       │   ├── app.py              # Typer app + `main()` entry point
│       │   ├── args.py             # Reusable typed args (CacheDir, Bitrate, …)
│       │   └── commands.py         # list / setup / status / evaluate
│       │
│       ├── core/                   # Codec contract + runtime orchestration
│       │   ├── __init__.py
│       │   ├── codec.py            # `CodecProtocol` ABC, FormatMode, ChannelRange
│       │   ├── options.py          # Frozen per-codec Encode/DecodeOptions
│       │   ├── pipeline.py         # `Pipeline` (encode→decode batch + single)
│       │   ├── registry.py         # `CodecRegistry` singleton (`registry`)
│       │   ├── result.py           # `CodecResult` dataclass
│       │   ├── runners.py          # `run_codec_command`, `run_build_command`
│       │   └── subprocess_codec.py # `SubprocessCodec` concrete base
│       │
│       ├── codecs/                 # 19 wrappers + passthrough — one file each
│       │   ├── __init__.py         # Imports every wrapper to trigger @register
│       │   ├── amr.py              # 3GPP AMR (TS 26.104)
│       │   ├── amr_wb.py           # 3GPP AMR-WB (TS 26.173)
│       │   ├── codec2.py           # Codec2
│       │   ├── evs.py              # 3GPP EVS (TS 26.442)
│       │   ├── g718.py             # ITU-T G.718
│       │   ├── g719.py             # ITU-T G.719
│       │   ├── g722.py             # ITU-T G.722
│       │   ├── g7221.py            # ITU-T G.722.1
│       │   ├── g723.py             # ITU-T G.723.1
│       │   ├── g726.py             # ITU-T G.726
│       │   ├── g729.py             # ITU-T G.729
│       │   ├── g729_1.py           # ITU-T G.729.1
│       │   ├── imbe.py             # IMBE
│       │   ├── ivas.py             # 3GPP IVAS
│       │   ├── lc3.py              # Bluetooth LC3
│       │   ├── lc3plus.py          # ETSI LC3plus
│       │   ├── mp3.py              # MP3 (LAME)
│       │   ├── opus.py             # IETF Opus
│       │   ├── passthrough.py      # No-op codec for tests / pipeline smoke
│       │   └── sbc.py              # Bluetooth SBC / mSBC
│       │
│       ├── io/                     # Audio I/O layer
│       │   ├── __init__.py
│       │   └── audio.py            # soundfile read/write, soxr resample, int16
│       │
│       └── setup/                  # Build/install machinery
│           ├── __init__.py         # Imports providers package for side effects
│           ├── manager.py          # `SetupProvider` ABC, `SetupManager`, _providers
│           ├── platform.py         # detect_platform, detect_compiler, exe_name
│           └── providers/          # Per-codec download+build recipes
│               ├── __init__.py     # Imports every provider to trigger @register_provider
│               ├── _download.py    # Shared niquests download helper
│               ├── amr.py          ├── amr_wb.py     ├── codec2.py
│               ├── evs.py          ├── g718.py       ├── g719.py
│               ├── g722.py         ├── g7221.py      ├── imbe.py
│               ├── itu_codecs.py   # Shared ITU-T provider scaffolding
│               ├── ivas.py         ├── lc3.py        ├── lc3plus.py
│               ├── mp3.py          ├── opus.py       └── sbc.py
│
├── tests/                          # External test suite (pytest)
│   ├── __init__.py
│   ├── conftest.py                 # Shared fixtures (config, sample data)
│   ├── data/                       # `test_8k.wav`, `test_16k.wav`, batch_*.wav
│   ├── test_<codec>.py             # Per-codec tests (amr, evs, g722, lc3, …)
│   ├── test_codec.py               # CodecProtocol behaviour
│   ├── test_codec_capabilities.py  # FormatMode / ChannelRange
│   ├── test_registry.py            # Registry semantics
│   ├── test_pipeline.py            # `Pipeline.run` / `run_batch`
│   ├── test_transcode.py           # `TranscodePipeline`
│   ├── test_audio_io.py            # `io/audio.py`
│   ├── test_runners.py             # subprocess wrappers
│   ├── test_setup.py               # SetupManager / providers
│   ├── test_setup_build.py         # Build path coverage
│   ├── test_providers_extra.py     # Edge-case provider behaviour
│   ├── test_platform.py            # Platform detection
│   ├── test_config.py              # CodecConfig defaults / XDG
│   ├── test_exceptions.py
│   ├── test_download.py            # _download helper
│   ├── test_cli.py                 # Typer CliRunner integration
│   ├── test_main.py                # `python -m audio_codecs_suite`
│   ├── test_smoke.py               # Cross-cutting smoke
│   └── test_integration.py         # End-to-end with installed codecs
│
├── patches/                        # Patches applied during build
│   └── g723.1-typedef-gcc.patch
│
├── contrib/                        # Hand-written C glue used by some providers
│   ├── g722_cli.c                  # Minimal CLI for the ITU G.722 reference lib
│   └── Makefile.g722
│
├── docs/
│   └── codecs/                     # Per-codec reference notes
│
├── .planning/
│   └── codebase/                   # GSD codebase maps (this directory)
│
├── .agents/skills/                 # Project-specific agent skills
├── .config/mise/                   # mise per-project config
├── .vscode/                        # Editor config
└── .venv/                          # uv-managed virtualenv (gitignored)
```

## Directory Purposes

**`src/audio_codecs_suite/`** — Sole package, src-layout. Wheel target declared in `pyproject.toml` under `[tool.hatch.build.targets.wheel]`. Importing the package triggers codec + provider registration through the two side-effect imports in `__init__.py:6-7`.

**`src/audio_codecs_suite/cli/`** — Typer command surface. `app.py` defines the Typer app and `main()`; `commands.py` registers `list`/`setup`/`status`/`evaluate`; `args.py` exposes reusable annotated argument types so commands stay declarative.

**`src/audio_codecs_suite/core/`** — Stable contracts and runtime plumbing that codecs depend on but never import in reverse. `codec.py` is the protocol; `subprocess_codec.py` is the only concrete base; `registry.py` and `runners.py` are infrastructure singletons.

**`src/audio_codecs_suite/codecs/`** — One file per codec. Each file declares `ClassVar`s, overrides `encode_args` / `decode_args`, and decorates with `@registry.register`. No file here should reach outside the `core/` layer or call `subprocess` directly.

**`src/audio_codecs_suite/io/`** — Thin wrappers around `soundfile` (any-format reader/writer) and `soxr` (resampler). The only place where DSP-adjacent operations are allowed.

**`src/audio_codecs_suite/setup/`** — Mirrors `codecs/` for the build/install side. `manager.py` houses the `SetupProvider` ABC and `SetupManager`; `platform.py` resolves OS/arch into `<platform_dir>` and `.exe` suffixing; `providers/` contains one recipe module per codec.

**`tests/`** — External (not co-located) pytest suite. AGENTS.md mentions co-located `module_test.py`; the actual layout is the conventional `tests/` tree with `test_*.py` modules and `conftest.py`. Sample WAVs live in `tests/data/`.

**`patches/`** — Source patches applied during build (e.g. fixing typedef collisions in the G.723.1 reference). Referenced from setup providers.

**`contrib/`** — Hand-written C scaffolding (e.g. a CLI front-end for the ITU G.722 reference library, which doesn't ship with one).

**`docs/codecs/`** — Per-codec reference notes (bitrates, frame sizes, sample rates) used during wrapper development.

**`.planning/codebase/`** — GSD codebase-map outputs. Consumed by `/gsd-plan-phase` and `/gsd-execute-phase`.

## Key File Locations

**Entry Points:**
- `src/audio_codecs_suite/cli/app.py:43` — `main()` for the `audio-codecs` console script
- `src/audio_codecs_suite/__main__.py` — `python -m audio_codecs_suite`
- `src/audio_codecs_suite/__init__.py` — Public API surface (`Codec`, `registry`, `TranscodePipeline`)

**Configuration:**
- `pyproject.toml` — deps, hatchling target, console script `audio-codecs = "audio_codecs_suite.cli.app:main"`
- `.mise.toml` — `mise run build-<codec>`, `mise test`, `mise lint`, `mise typecheck`
- `ruff.toml` — lint rules; `PLC0415` enforced (no late imports)
- `ty.toml` — type checker config (~106 expected diagnostics)
- `src/audio_codecs_suite/config.py` — `CodecConfig` (single source of truth for cache/temp paths)

**Core Logic:**
- `src/audio_codecs_suite/core/codec.py` — `CodecProtocol` ABC + capability types
- `src/audio_codecs_suite/core/subprocess_codec.py` — concrete encode/decode pipeline
- `src/audio_codecs_suite/core/registry.py` — `registry` singleton
- `src/audio_codecs_suite/core/pipeline.py` — `Pipeline` orchestrator for `evaluate`
- `src/audio_codecs_suite/setup/manager.py` — `SetupProvider` + `SetupManager` + `_providers`
- `src/audio_codecs_suite/transcode.py` — multi-step transcode pipeline

**Testing:**
- `tests/conftest.py` — shared fixtures
- `tests/data/` — `test_8k.wav`, `test_16k.wav`, `batch_*.wav`
- `tests/test_integration.py` — end-to-end tests requiring built codecs

## Naming Conventions

**Files:**
- One module per codec; lowercase + underscores: `amr_wb.py`, `g729_1.py`, `g7221.py` (no dot in filename — module names cannot contain dots).
- Tests: `tests/test_<unit>.py` (the `module_test.py` style mentioned in AGENTS.md is not currently in use).

**Directories:**
- All-lowercase, single word per layer: `cli`, `core`, `codecs`, `io`, `setup`, `setup/providers`.

**Classes:**
- Codec wrappers: `<Name>Codec` (e.g. `AMRCodec`, `LC3PlusCodec`, `G729_1Codec`).
- Setup providers: `<Name>Provider` (e.g. `AMRProvider`, `EVSProvider`).
- Options dataclasses: `<Name>EncodeOptions` / `<Name>DecodeOptions`.

**Cache paths (runtime):**
- `~/.cache/audio-codecs-suite/<codec_name>/<platform_dir>/bin/<encoder|decoder>(.exe)`
- Resolved via `CodecConfig.cache_dir` + `setup.platform.detect_platform().dir_name` + `exe_name(...)`.

## Where to Add New Code

**New codec wrapper (runtime side):**
- File: `src/audio_codecs_suite/codecs/<name>.py`
- Inherit `SubprocessCodec` from `src/audio_codecs_suite/core/subprocess_codec.py`
- Decorate the class with `@registry.register`
- Add an import in `src/audio_codecs_suite/codecs/__init__.py` and an entry in its `__all__`
- Add `<Name>EncodeOptions` / `<Name>DecodeOptions` to `src/audio_codecs_suite/core/options.py` and to the `EncodeOptions` / `DecodeOptions` unions in `core/codec.py:58`/`:80`
- Tests: `tests/test_<name>.py`

**New build/setup recipe:**
- File: `src/audio_codecs_suite/setup/providers/<name>.py`
- Inherit `SetupProvider` from `src/audio_codecs_suite/setup/manager.py`
- Decorate with `@register_provider`
- Implement `download()`, `build()`, `encoder_name`, `decoder_name`, `license_text()`
- Add an import to `src/audio_codecs_suite/setup/providers/__init__.py` (and to `setup/__init__.py` if you want a public re-export)
- Add a `mise run build-<name>` task in `.mise.toml`
- Tests: extend `tests/test_setup.py` or `tests/test_providers_extra.py`

**New CLI command:**
- Add a `@app.command()` function in `src/audio_codecs_suite/cli/commands.py`
- Reuse argument annotations from `src/audio_codecs_suite/cli/args.py`; add new ones there if needed
- Tests: `tests/test_cli.py` using `typer.testing.CliRunner`

**Shared utilities:**
- Audio/DSP helpers → `src/audio_codecs_suite/io/audio.py`
- Subprocess plumbing → `src/audio_codecs_suite/core/runners.py` (do not call `subprocess.run` elsewhere)
- Platform/OS detection → `src/audio_codecs_suite/setup/platform.py`
- Custom errors → `src/audio_codecs_suite/exceptions.py`

**Documentation:**
- Per-codec reference notes → `docs/codecs/<name>.md`
- Architecture / planning artefacts → `.planning/`

## Special Directories

**`~/.cache/audio-codecs-suite/`** (not in repo)
- Purpose: Built reference binaries, downloaded sources, temp WAV/raw sidecars.
- Generated: Yes (by `audio-codecs setup`).
- Committed: No — controlled by `CodecConfig.cache_dir`; respects `XDG_CACHE_HOME`.

**`.venv/`** — uv-managed virtualenv. Generated, gitignored.

**`.ruff_cache/`** — ruff's incremental-lint cache. Generated, gitignored.

**`patches/`** — Source patches. Generated: No. Committed: Yes. Applied by setup providers during the `build()` step.

**`contrib/`** — Hand-written C glue committed alongside Python. Compiled into binaries by the corresponding setup provider.

---

*Structure analysis: 2026-05-31*
