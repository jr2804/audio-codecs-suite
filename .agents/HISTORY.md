# AGENTS.md — HISTORY

Recorded decisions with git references. Read when relevant to current task.
Acts as simple long-term memory for the project.

## Format

| Date | Decision | Rationale | Git ref |
|------|----------|-----------|---------|
| YYYY-MM-DD | [description] | [why] | [commit hash/tag] |

## Guidance

- Record decisions that would be costly to rediscover.
- Note false turns and why they were rejected.
- Link to relevant commits.
- Keep entries brief — enough to reconstruct reasoning.

## Entries

| Date | Decision | Rationale | Git ref |
|------|----------|-----------|---------|
| 2026-05-31 | Identified inconsistent subprocess execution path: IVAS, LC3, Opus bypass `run_codec_command` in `core/runners.py` | Audit finding — these codecs inline `subprocess.run` with their own timeout/error handling, creating drift in error messages and security policy. Fix: migrate to `run_codec_command`. | `.planning/codebase/CONCERNS.md` (archived) |
| 2026-05-31 | Identified `_DEFAULT_DECODE_OPTS` hardcoded map in `core/subprocess_codec.py` as fragile | Only covers 3 codecs; all others fall through to a constructor probe. Fix: move default-decode-options to a `ClassVar` on each codec subclass. | `.planning/codebase/CONCERNS.md` (archived) |
| 2026-05-31 | Identified `BaseException` catch in decode cleanup path | Catches `KeyboardInterrupt`/`SystemExit` unnecessarily; bypasses ruff `BLE001` checks. | `.planning/codebase/CONCERNS.md` (archived) |
| 2026-05-31 | mSBC encode succeeds but bluez `dsbc` decoder cannot parse mSBC output | Test marked xfail; user-facing decode will fail with `CodecError`. | `.planning/codebase/CONCERNS.md` (archived) |
| 2026-05-31 | `_get_skip_bitrates()` in `tests/test_smoke.py` should be converted to xfail markers | Skip lists for known-failing bitrate×samplerate combinations are not tracked at the test level. | `.planning/codebase/CONCERNS.md` (archived) |
| 2026-05-31 | Identified need for `audio-codecs doctor` command to survey build toolchain | Currently no single command reports missing tools (gcc, make, cmake, git) before build attempts. | `.planning/codebase/CONCERNS.md` (archived) |
| 2026-05-31 | Patent licensing risk for non-Opus/non-MP3 codecs | `audio-codecs setup --show-licenses` lets users review terms; consider making it mandatory on first install. | `.planning/codebase/CONCERNS.md` (archived) |
