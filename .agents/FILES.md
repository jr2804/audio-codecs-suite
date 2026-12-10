# AGENTS.md — FILES

Single source of truth for paths, config keys, and naming conventions.
Kept compact — agents hallucinate less when they know where definitions live.

## Pattern

- One file owns each class of definition (paths, config defaults, enums).
- Import from that file. Never hard-code values in other modules.
- Variables that address files get `_file` suffix; directories get `_dir`.

## Project-specific sources of truth

| What | Where | Key names |
|------|-------|-----------|
| Cache/temp dir defaults, `CodecConfig` | `src/audio_codecs_suite/config.py` | `_default_cache_dir()`, `_default_temp_dir()`, `CodecConfig` |
| Codec registry & auto-registration | `src/audio_codecs_suite/__init__.py` + `codecs/__init__.py` | `import .codecs` triggers each module's `_register()` |
| Per-codec orchestration (encode/decode/evaluate) | `src/audio_codecs_suite/codecs/<codec>.py` | one module per codec + `passthrough.py` |
| Per-codec provider (download + build) | `src/audio_codecs_suite/setup/providers/<codec>.py` | `_register()`, `_patch_*()` methods |
| Build helpers: download/extract/git/patch | `src/audio_codecs_suite/setup/_download.py`, `_extract.py`, `_git.py`, `_patch.py`, `_itu_helpers.py`, `_shims.py`, `_pkgconfig_shim.py` | `apply_patch()` lives in `_patch.py` |
| Platform detection (make/compiler/exe suffix) | `src/audio_codecs_suite/setup/platform.py` | `make_command()`, `exe_name()`, `detect_compiler()`, `make_parallel()` |
| CLI app + commands + args | `src/audio_codecs_suite/cli/` | `app.py` (Typer app), `commands.py`, `args.py` |
| Transcoding pipeline | `src/audio_codecs_suite/transcode.py` | — |
| Audio I/O (soxr resample, sndfile) | `src/audio_codecs_suite/io/` | — |
| Core types/exceptions | `src/audio_codecs_suite/core/`, `exceptions.py` | — |
| Build backend config | `pyproject.toml` | `[tool.hatch.build.targets.wheel]`, uv-dynamic-versioning |
| Mise tasks & tools | `.config/mise/config.toml`, `.config/mise/conf.d/*.toml`, `.config/mise/config.windows.toml` | `os = "windows"` for Windows-only entries |
| Provider C-source patches | `patches/` | unified diff files, applied at build time |
| README banner          | `assets/readme/banner.png`                                    | 1680×360 PNG, referenced from the README header |
| Reference binary install location | `~/.cache/audio-codecs-suite/<codec>/` (NOT in repo) | per-codec subdir |

## Naming conventions

- **Codec module file names** use the base codec name: `amr.py`, `amr_wb.py`,
  `g7221.py`, `lc3plus.py`, `g729_1.py`. CLI codec *arguments* use display
  names like `amr-nb`, `amr-wb`, `lc3+` (see `cli/args.py`).
- **Provider modules** mirror codec modules under `setup/providers/`.
- **Patch files** live in `patches/` as unified diffs.
- **Build tasks** are `mise run build-<codec>` (hyphenated, e.g. `build-amr-wb`,
  `build-g722-1`, `build-lc3plus`).
