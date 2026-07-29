# AGENTS.md — ONBOARDING

Read this when starting a new session. After first read, only revisit when
project structure or tooling changes significantly.

## Project

Python package + CLI that wraps official SDO reference C codec implementations
(AMR, EVS, G.7xx, Opus, LC3, IVAS, MP3, Codec2, ...) via subprocess.
**Python never implements codecs — it orchestrates external reference binaries.**
Full user docs at `README.md` and `docs/`.

## Quick start

```bash
mise up                 # update mise tools / dev deps — run before starting work
mise test               # pytest with coverage (100% requirement)
mise lint               # ruff format + ruff check
mise typecheck          # ty check src tests (~260 baseline diagnostics, not bugs)
mise format-md          # rumdl for Markdown
uv sync --dev -U        # (or `mise dev`) sync Python deps — never `pip install`
audio-codecs list       # show all codecs + install status
mise run build-amr      # build one codec's reference binary
mise run build-all      # build all 19 codecs
```

Clean PR order: `mise format -> mise lint -> mise typecheck -> mise test`.

## Entry points (read these first)

| File | Why |
|------|-----|
| `AGENTS.md` | Root rail — rules + `.agents/` index |
| `.agents/POLICIES.md` | Boundaries, priorities, verification |
| `.agents/FILES.md` | Source-of-truth locations for paths/config/enums |
| `src/audio_codecs_suite/__init__.py` | Codec auto-registration via `import .codecs` |
| `src/audio_codecs_suite/cli/app.py` | Typer app entry point |

## Where to dig deeper

- `docs/codecs/` — per-codec usage docs
- `.agents/HISTORY.md` — past decisions and rationale
- `src/audio_codecs_suite/setup/providers/` — one provider module per codec (download + build)
- `src/audio_codecs_suite/codecs/` — one module per codec (encode/decode/evaluate orchestration)
- Source-tree AGENTS.md files — local contracts for each area

## Available tools

- **grepai** — semantic code search by intent (`grepai search "..." --json --compact`);
  fallback to `rg`/`grep` for exact-text searches
- **bd (beads)** — issue tracking; run `bd prime` for workflow, `bd ready` for work
- **rtk** — wraps verbose git commands (`rtk git diff`, `rtk git log`) to cut context tokens
- **mise** — task runner for build/test/lint/typecheck and per-codec builds
