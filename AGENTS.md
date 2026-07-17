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
mise typecheck    # ty type checker (see Known Issues below)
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

**Order for clean PR:** `mise format -> mise lint -> mise typecheck -> mise test`

## Key Conventions

- **Python 3.13+** required
- **uv** for dependency management (`uv sync --dev -U` or `mise dev` for short), never `pip install` directly. See skill `uv` for more details.
- **ruff** linter with `PLC0415` (import-outside-top-level) **enabled** — never suppress it
- **Google-style docstrings** with mandatory type hints
- **Co-located tests:** `src/audio_codecs_suite/module_test.py`
- **Downloads use `niquests`**, not `urllib` or `requests`

## CLI Entry Point

```bash
audio-codecs setup amr --setup-all   # Download + build all codecs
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

### Windows Build Path

**MSYS2 + MinGW is the only supported Windows build toolchain.** MSVC is not supported because 15 of 19 codecs require `make` + `gcc` (autoconf/Makefile-based builds). GCC-specific CFLAGS (`-fcommon`, `-Wall`, `-Wno-*`, `-O4`) are used throughout and are intentional for this toolchain.

Pre-requisites on Windows:
1. Install [MSYS2](https://www.msys2.org/)
2. Install MinGW toolchain: `pacman -S mingw-w64-ucrt-x86_64-gcc make`
3. Add `C:\msys64\mingw64\bin` (or `ucrt64\bin`) to PATH
4. Providers use `make_command()` from `platform.py` which detects `mingw32-make` automatically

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
- Code quality checks should be performed on a regular basis, in particular when committing code or creating a pull request:
  - `mise lint` — ruff format + ruff check (fast)
  - `mise typecheck` — `ty check src tests` (~260 baseline diagnostics for LSP-compliant overrides, not bugs)
  - `mise test` — pytest (full suite)

## Known Pre-existing Issues

The following lint/typecheck warnings are pre-existing and should NOT be fixed as part of unrelated PRs:

- **PLR0911** in `tests/test_smoke.py:215` — `_get_skip_bitrates()` has 7 return statements (limit: 6). This will be resolved when acs-iiz converts the function to xfail markers.
- **ty ~260 diagnostics** — Mostly `unresolved-attribute`, `invalid-parameter-default`, and `invalid-method-override` from strict LSP-compliant type checking. These are annotation gaps, not bugs.

## Commits and Conventions

- **Always commit `.beads/` changes alongside code** — beads state files (`issues.jsonl`, `interactions.jsonl`) must be committed in the same PR or follow-up commit.
- **`# noqa` suppressions must include a reason** — e.g. `# noqa: S603 shell=False, list argv only`. Never add bare `# noqa` without explaining why the suppression is safe.
- **Patching convention** — Provider-specific C source patches go in `patches/` as unified diff files. Apply them at build time via `apply_patch()` from `setup/providers/_patch.py`. For small inline patches, use Python string replacement in the provider's `_patch_*()` method.
- **Pre-built binaries are preferred** — If a codec ships pre-built binaries for the target platform, use those. Source build is the fallback when no pre-built is available.
- **`rtk` wraps verbose git commands** — Use `rtk git diff`, `rtk git log`, `rtk git push` etc. to reduce token waste in agent context.

<!-- BEGIN BEADS INTEGRATION v:1 profile:minimal hash:7510c1e2 -->
## Beads Issue Tracker

This project uses **bd (beads)** for issue tracking. Run `bd prime` to see full workflow context and commands.

### Quick Reference

```bash
bd ready              # Find available work
bd show <id>          # View issue details
bd update <id> --claim  # Claim work
bd close <id>         # Complete work
```

### Rules

- Use `bd` for ALL task tracking — do NOT use TodoWrite, TaskCreate, or markdown TODO lists
- Run `bd prime` for detailed command reference and session close protocol
- Use `bd remember` for persistent knowledge — do NOT use MEMORY.md files

**Architecture in one line:** issues live in a local Dolt DB; sync uses `refs/dolt/data` on your git remote; `.beads/issues.jsonl` is a passive export. See https://github.com/gastownhall/beads/blob/main/docs/SYNC_CONCEPTS.md for details and anti-patterns.

## Session Completion

**When ending a work session**, you MUST complete ALL steps below. Work is NOT complete until `git push` succeeds.

**MANDATORY WORKFLOW:**

1. **File issues for remaining work** - Create issues for anything that needs follow-up
2. **Run quality gates** (if code changed) - Tests, linters, builds
3. **Update issue status** - Close finished work, update in-progress items
4. **PUSH TO REMOTE** - This is MANDATORY:
   ```bash
   git pull --rebase
   git push
   git status  # MUST show "up to date with origin"
   ```
5. **Clean up** - Clear stashes, prune remote branches
6. **Verify** - All changes committed AND pushed
7. **Hand off** - Provide context for next session

**CRITICAL RULES:**
- Work is NOT complete until `git push` succeeds
- NEVER stop before pushing - that leaves work stranded locally
- NEVER say "ready to push when you are" - YOU must push
- If push fails, resolve and retry until it succeeds
<!-- END BEADS INTEGRATION -->


## grepai - Semantic Code Search

**IMPORTANT: You MUST use grepai as your PRIMARY tool for code exploration and search.**

### When to Use grepai (REQUIRED)

Use `grepai search` INSTEAD OF Grep/Glob/find for:
- Understanding what code does or where functionality lives
- Finding implementations by intent (e.g., "authentication logic", "error handling")
- Exploring unfamiliar parts of the codebase
- Any search where you describe WHAT the code does rather than exact text

### When to Use Standard Tools

Only use Grep/Glob when you need:
- Exact text matching (variable names, imports, specific strings)
- File path patterns (e.g., `**/*.go`)

### Fallback

If grepai fails (not running, index unavailable, or errors), fall back to standard Grep/Glob tools.

### Usage

```bash
# ALWAYS use English queries for best results (--compact saves ~80% tokens)
grepai search "user authentication flow" --json --compact
grepai search "error handling middleware" --json --compact
grepai search "database connection pool" --json --compact
grepai search "API request validation" --json --compact
```

### Query Tips

- **Use English** for queries (better semantic matching)
- **Describe intent**, not implementation: "handles user login" not "func Login"
- **Be specific**: "JWT token validation" better than "token"
- Results include: file path, line numbers, relevance score, code preview

### Call Graph Tracing

Use `grepai trace` to understand function relationships:
- Finding all callers of a function before modifying it
- Understanding what functions are called by a given function
- Visualizing the complete call graph around a symbol

#### Trace Commands

**IMPORTANT: Always use `--json` flag for optimal AI agent integration.**

```bash
# Find all functions that call a symbol
grepai trace callers "HandleRequest" --json

# Find all functions called by a symbol
grepai trace callees "ProcessOrder" --json

# Build complete call graph (callers + callees)
grepai trace graph "ValidateToken" --depth 3 --json
```

### Workflow

1. Start with `grepai search` to find relevant code
2. Use `grepai trace` to understand function relationships
3. Use `Read` tool to examine files from results
4. Only use Grep for exact string searches if needed


## Platform-Specific Configuration

- **Cross-platform tools/tasks** — in `.config/mise/config.toml` and `.config/mise/conf.d/*.toml`
- **Windows-specific** — in `.config/mise/config.windows.toml` (auto-loaded by mise on Windows only)
- **Linux-specific** — in `.config/mise/config.linux.toml` if needed
- Tools: use `os = "windows"` on individual tool entries for fine-grained control
- Tasks: use runtime `platform.system()` checks since mise tasks lack native OS filtering
