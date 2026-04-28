# AGENTS.md — Audio Codecs Suite

## Project Overview

Python package + CLI that wraps official SDO reference C implementations via subprocess.
**Core principle:** Python never implements codecs — it orchestrates external reference code.
**Out of scope:** Quality metrics / scoring.

## Project Structure

Run `rg --files | tree-cli --fromfile` to get a nice tree view of the project files.

## Developer Commands

```bash
mise up           # Update all mise tools / dev dependencies to latest versions - run before starting work!
mise test         # pytest with coverage (100% requirement)
mise lint         # ruff check
mise format       # ruff format
mise type-check   # ty check
mise format-md    # mdformat for Markdown files

# Build individual codecs
mise run build-amr       # AMR
mise run build-amr-wb    # AMR-WB
mise run build-evs       # EVS
mise run build-g722      # G.722
mise run build-g722-1    # G.722.1
mise run build-g723      # G.723.1
mise run build-g726      # G.726
mise run build-g729      # G.729
mise run build-g729-1    # G.729.1
mise run build-g718      # G.718
mise run build-g719      # G.719
mise run build-lc3       # LC3
mise run build-lc3plus   # LC3plus
mise run build-opus      # Opus
mise run build-sbc       # SBC/mSBC
mise run build-ivas      # IVAS
mise run build-imbe      # IMBE
mise run build-mp3      # MP3
mise run build-codec2    # Codec2

mise run build-all       # Build ALL codecs (depends on all above)
mise run status          # Show which codecs are installed
```

**Order for clean PR:** `mise format -> mise lint -> mise type-check -> mise test`

## Key Conventions

- **Python 3.13+** required
- **uv** for dependency management (`uv sync --dev -U` or `mise dev` for short), never `pip install` directly. See skill `uv` for more details.
- **ruff** linter with `PLC0415` (import-outside-top-level) **enabled** — never suppress it
- **Google-style docstrings** with mandatory type hints
- **Co-located tests:** `src/audio_codecs_suite/module_test.py`
- **Downloads use `niquests`**, not `urllib` or `requests`

## CLI Entry Point

```bash
audio-codecs setup amr --all   # Download + build all codecs
audio-codecs list              # Show all codecs + install status
audio-codecs encode in.wav amr --bitrate 12.2
audio-codecs decode in.amr amr --output out.wav
audio-codecs evaluate ./samples/ amr --bitrate 12.2 --output ./results/
```

## Codec Registration

Codecs auto-register via `import audio_codecs_suite.codecs` in `__init__.py`. Each codec module has a `_register()` function called at module import time.

## External Build Dependencies

- **gcc/clang** — for 3GPP/ITU-T C reference code
- **git** — for cloning GitHub sources (LC3, LC3plus, Opus, SBC, Codec2)
- **make or cmake** — depending on codec

## Important Constraints

- Reference binaries live in `~/.cache/audio-codecs-suite/<codec>/` — never in the repo
- Multi-channel audio is preserved (no mono mixdown)
- Auto-resampling to codec native rate via `soxr`
- All 19 codecs supported: AMR, AMR-WB, EVS, G.722, G.722.1, G.723.1, G.726, G.729, G.729.1, G.718, G.719, LC3, LC3plus, Opus, SBC/mSBC, IVAS, IMBE, MP3, Codec2

## Build System

- **Build backend:** hatchling (`[tool.hatch.build.targets.wheel]`)
- **Dynamic versioning:** uv-dynamic-versioning (fallback: 0.0.0)
- **Package:** `src/audio_codecs_suite/` (not root package)

## Quality assurance

- For any Python code, guidelines from skill `python-ultimate` must be followed.
- When updating `AGENTS.md`, apply skill `agent-rules` to ensure the new content adheres to the defined structure and conventions for agent documentation.
- Code quality checks should be performed on a regular basis, in particular when committing code or creating a pull request. The following commands and skills should be used:
  - `mise lint` to check for linting issues
  - `mise type-check` to check for relevant/critical type errors
  - `mise cytoscnpy` to run the cytoscnpy analysis for code quality, anti-pattern detection, and refactoring suggestions
  - `mise sloppylint` to run SloppyLint for detecting common anti-patterns and code smells
  - `mise slop-detect` to run AI slop detector analysis for identifying and addressing sloppiness in the codebase
  - skills `stop-slop`, `code-deuplication`, and `deslopify` should be applied to detect commonly used anti-patterns and code duplication, and to refactor code to be more maintainable.
