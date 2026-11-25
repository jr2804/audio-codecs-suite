# src/audio_codecs_suite/setup/providers/AGENTS.md

Local contract for per-codec providers (download + build reference binaries).
Parent: root `AGENTS.md`.

## Purpose

One provider module per codec (`<codec>.py`) that knows how to download and
build that codec's official SDO reference C implementation into
`~/.cache/audio-codecs-suite/<codec>/`. Python orchestrates; it never
implements codec logic.

## Ownership

- Each `<codec>.py` owns its codec's full build lifecycle: download → extract →
  patch → compile → install binary.
- Shared helpers are owned by the parent `setup/` package, not here:
  `_download.py`, `_extract.py`, `_git.py`, `_patch.py` (`apply_patch()`),
  `_itu_helpers.py`, `_shims.py`, `_pkgconfig_shim.py`, `platform.py`
  (`make_command()`, `exe_name()`, `detect_compiler()`).

## Local Contracts

- **`_register()` at module import** — each provider registers itself so the
  setup layer can discover it (mirrors the codec-side registration pattern).
- **Pre-built binaries preferred** — use shipped binaries for the target
  platform when available; source build is the fallback.
- **Patches** — provider-specific C source patches go in `patches/` as unified
  diff files, applied via `apply_patch()` from `_patch.py`. Small inline
  patches use Python string replacement in the provider's `_patch_*()` method.
- **MSYS2 + MinGW only on Windows** — MSVC unsupported. GCC CFLAGS
  (`-fcommon`, `-Wall`, `-Wno-*`, `-O4`) are intentional for this toolchain.
  Use `make_command()` from `platform.py` (detects `mingw32-make`).
- **Subprocess calls** — `shell=False`, list argv only; any `# noqa: S603` must
  state why (e.g. `# noqa: S603 shell=False, list argv only`).
- **Downloads via `niquests`** (from `_download.py`) — never `urllib`/`requests`.

## Work Guidance

- Add a new codec: create `<codec>.py` here with a `_register()` call, a
  matching `codecs/<codec>.py` orchestration module, and a `mise run build-<codec>`
  task in `.config/mise/`.
- Keep build logic in the provider; keep encode/decode/evaluate orchestration in
  `codecs/<codec>.py`. Do not mix the two concerns.

## Verification

```bash
mise run build-<codec>   # build one codec's reference binary
mise run status          # show which codecs are installed
mise run build-all       # build all 19 codecs
```

## Child DOX Index

(none — leaf directory)
