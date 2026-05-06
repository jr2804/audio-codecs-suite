# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Initial project structure from [copier-uv-plus](https://github.com/OpenClaw/copier-uv-plus).

### Quality Assurance

- Added cytoscnpy analysis task with clone detection, dead code, and security scanning.
- Added sloppylint quality check task with strict mode.
- Added ai-slop-detector quality check task (via uvx) for AI-generated code analysis.

### Fixed

- Fixed `slop-detect` mise task: corrected command name from `slop-detector` to `ai-slop-detector` and wrapped with `uvx` for hermetic execution.
- Refactored single-method test classes to standalone functions across 6 test files (sloppylint fix).
- Extracted deeply nested conditional blocks in `ivas.py` into helper methods to reduce nesting from 7+ to 2 levels.
- Extracted nested bitrate-skip logic in `test_smoke.py` into a helper function.
- Fixed overconfident comment in `test_smoke.py`.

### Build

- G.723.1, G.729, G.729.1 — all now build successfully on Linux x86_64 (previously listed as not working).
- 18/20 codecs installed and verified on current platform.
- IMBE blocked until `libsndfile1-dev` is installed.
- Opus blocked until `autoconf`, `automake`, `libtool`, `pkg-config`, `file`, and `libopusfile-dev` are installed.
