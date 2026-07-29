# AGENTS.md — POLICIES

Always applicable. Boundaries, priorities, verification, checklist.

## Priorities

1. Correctness
2. Evidence
3. Safety
4. Minimal changes
5. Consistency
6. Performance

## Boundaries

- NEVER fabricate paths, commits, APIs, config keys, env vars, test results,
  or benchmark numbers. If you don't know, say so.
- NEVER guess at command names, flags, or paths. Read source or run `--help`.
- NEVER add secrets, API keys, or tokens to files. Use env vars.
- NEVER run destructive commands (`rm -rf`, `git reset --hard`,
  `git push --force`) without explicit confirmation.
- NEVER delete or move files without explicit instruction.
- NEVER create temp files in project root. Use dedicated temp dir.

## Change constraints

- Minimal, surgical edits. Preserve existing style.
- No new dependencies without explicit instruction.
- No unrelated refactoring while fixing a bug.
- When changing tests, update only directly affected tests.

## Code quality

- **Python 3.13+**, **Google-style docstrings** with mandatory type hints.
- **`uv` for deps** (`uv sync --dev -U` / `mise dev`) — never `pip install` directly.
- **`ruff` with `PLC0415` enabled** — imports stay at module top level; never suppress it.
- **`# noqa` must include a reason** — e.g. `# noqa: S603 shell=False, list argv only`.
  Never bare `# noqa`.
- **Downloads use `niquests`** — never `urllib` or `requests`.
- **Co-located tests:** `src/audio_codecs_suite/module_test.py` next to the module.
- Universal defaults (SRP, DRY, Rule of Three, no premature abstraction) apply.

## Project-specific boundaries

- **Python never implements codecs.** It only orchestrates external reference
  C binaries via subprocess. Quality metrics/scoring are out of scope.
- **Reference binaries live in `~/.cache/audio-codecs-suite/<codec>/`** — never
  commit binaries into the repo.
- **Multi-channel audio is preserved** (no mono mixdown); auto-resample to codec
  native rate via `soxr`.
- **MSYS2 + MinGW is the only supported Windows toolchain.** MSVC is not
  supported. GCC-specific CFLAGS (`-fcommon`, `-Wall`, `-Wno-*`, `-O4`) are
  intentional for this toolchain.
- **Pre-built binaries are preferred** over source builds when the codec ships
  them for the target platform.
- **Provider C-source patches** go in `patches/` as unified diffs, applied via
  `apply_patch()` from `setup/providers/_patch.py`. Small inline patches use
  string replacement in the provider's `_patch_*()` method.

## Content rules (keep AGENTS.md lean)

- **No tree views.** Generate on demand with `rg --files | tree-cli --fromfile`.
- **No history.** Git log has it. Record only decisions costly to rediscover
  (in `.agents/HISTORY.md` with commit refs).
- **No TODO lists.** Use `bd` (beads) issue tracker.

## Completion checklist

- Change solves the stated problem
- `mise format -> mise lint -> mise typecheck -> mise test` ran clean (or gaps stated)
- `.beads/` changes committed alongside code (same PR or follow-up commit)
- 100% coverage maintained
- No unintended side effects; multi-channel audio path preserved
- No secrets added or exposed

## Verification

```bash
mise format     # ruff format
mise lint       # ruff format + ruff check
mise typecheck  # ty check src tests (~260 baseline diagnostics — not bugs)
mise test       # pytest with coverage (100% requirement)
mise format-md  # rumdl for Markdown
```

Pre-existing warnings to leave alone (not fixed in unrelated PRs):

- `PLR0911` in `tests/test_smoke.py:215` — `_get_skip_bitrates()` (7 returns).
- `ty ~260 diagnostics` — `unresolved-attribute` / `invalid-parameter-default`
  / `invalid-method-override` annotation gaps, not bugs.

## Response format

Concise and specific. No filler, intros, or restated requirements.
Answer direct questions directly.

For review/debugging/analysis: findings with references, conclusion,
approach. Mention caveats.

## Closeout

1. Run verification
2. Update `.beads/` and DOX chain if contracts changed
3. `git pull --rebase && git push` — work is not complete until push succeeds
4. Report docs intentionally left unchanged and why
