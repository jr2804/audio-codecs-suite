# tests/AGENTS.md

Local contract for the test suite. Parent: root `AGENTS.md`.

## Purpose

pytest test suite for `audio-codecs-suite`. Co-located unit tests live next to
their modules (`src/audio_codecs_suite/<module>_test.py`); broader/integration
tests live here in `tests/`.

## Ownership

- Co-located unit tests: `src/audio_codecs_suite/**/*_test.py` (owned by the
  nearest module, not this directory).
- This directory owns cross-cutting tests: smoke, integration, pipeline,
  registry, transcode, setup/build, doctor, config, platform, CLI (`test_main`).

## Local Contracts

- **100% coverage required** — `mise test` enforces it.
- **Smoke/integration tests skip when reference binaries are missing** — they
  build/download on demand via the setup layer; never assume binaries exist in CI.
- **Runtime validation replaces xfail lists** — codecs validate bitrate/
sample-rate/bandwidth consistency in `encode_args()` or `encode()` and raise
`CodecError` *before* invoking the encoder. The test suite iterates
`format_modes` (or `supported_bitrates`) and tests every valid combination;
there are no xfail markers for bitrate/bandwidth conflicts anymore.
- **One test file per codec concern** in `tests/` (e.g. `test_evs.py`,
  `test_opus_codec.py`); codec orchestration unit tests stay co-located.

## Work Guidance

- Follow `python-ultimate` skill guidelines for all test code.
- Update only directly affected tests when changing source — no unrelated test churn.
- Google-style docstrings + mandatory type hints apply to tests too.
- `# noqa` suppressions need a reason, same as source.

## Verification

```bash
mise test          # pytest with coverage (100% requirement)
```

## Child DOX Index

(none — leaf directory)
