# Technology Stack

**Analysis Date:** 2026-04-10

## Languages

**Primary:**
- Python 3.13+ — Core implementation language for CLI orchestration and codec wrappers

**Secondary:**
- C — Reference codec implementations (3GPP/ITU-T standards), compiled via subprocess

## Runtime

**Environment:**
- Python 3.13+ (CPython)

**Package Manager:**
- uv — Primary dependency management
- Lockfile: `uv.lock` present (125 KB, 645 lines)

## Frameworks

**Core:**
- Typer 0.12.0+ — CLI application framework with rich markup support

**Testing:**
- pytest 8.0.0+ — Test runner with verbose output
- pytest-cov 5.0.0+ — Coverage reporting (100% coverage required)

**Build/Dev:**
- hatchling — Build backend for wheel/sdist generation
- uv-dynamic-versioning — Dynamic version resolution (fallback: 0.0.0)
- ruff 0.15.9+ — Linting and formatting (replaces flake8, black, isort)
- ty — Type checking (see `ty.toml`)
- mdformat — Markdown formatting

## Key Dependencies

**Critical:**
| Package | Version | Purpose |
|---------|---------|---------|
| `niquests` | >=3.18.4 | HTTP downloads for codec source code (preferred over `requests`/`urllib`) |
| `numpy` | >=2.4.4 | Audio sample manipulation and array operations |
| `soundfile` | >=0.13.1 | Audio file I/O (WAV, raw PCM) via libsndfile |
| `soxr` | >=1.0.0 | High-quality sample rate conversion (SoX Resampler) |
| `typer` | >=0.12.0 | CLI framework with argument parsing and help generation |

**Infrastructure:**
| Package | Version | Purpose |
|---------|---------|---------|
| `cffi` | 2.0.0 | C foreign function interface (soundfile dependency) |
| `pycparser` | — | C parser for cffi (implementation_name != 'PyPy') |
| `charset-normalizer` | 3.4.7 | Text encoding detection (niquests dependency) |
| `annotated-doc` | 0.0.4 | Type annotation utilities |

## Configuration

**Environment:**
- `XDG_CACHE_HOME` — Optional override for cache directory location
- Default cache: `~/.cache/audio-codecs-suite/`
- Default temp: `~/.cache/audio-codecs-suite/tmp/`

**Build Configuration Files:**
- `pyproject.toml` — Project metadata, dependencies, tool configuration
- `uv.lock` — Deterministic dependency lockfile
- `ty.toml` — Type checker configuration
- `ruff.toml` — Linter rules and settings
- `.pre-commit-config.yaml` — Git hook configuration

**pytest Configuration:**
```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src", "tests"]
cache_dir = "tests/test-cache"
addopts = "-v --tb=short"

[tool.pytest-cov]
addopts = "--cov=audio_codecs_suite --cov-report=term-missing --cov-report=html --cov-report=xml"
fail_under = 100
```

## Platform Requirements

**Development:**
- Python 3.13+ (enforced via `requires-python = ">=3.13"`)
- uv package manager
- gcc or clang (for compiling C reference codecs)
- git (for cloning GitHub sources: LC3, LC3plus, Opus, SBC, Codec2)
- make or cmake (codec-dependent build systems)

**Production:**
- Deployment target: Local CLI installation via uv/pip
- No containerization or cloud deployment required
- Reference binaries cached per-user in `~/.cache/audio-codecs-suite/<codec>/`

## External Build Dependencies (Non-Python)

| Tool | Purpose | Required For |
|------|---------|--------------|
| gcc/clang | C compiler | 3GPP/ITU-T reference code compilation |
| git | Version control | Cloning GitHub-hosted codec sources |
| make | Build automation | Traditional Makefile-based builds |
| cmake | Build system generator | CMake-based codec projects |

## Supported Codecs

All 14 codecs supported via external reference implementations:
- AMR (Adaptive Multi-Rate)
- AMR-WB (Wideband)
- Codec2
- EVS (Enhanced Voice Services)
- G.722
- G.723.1
- G.726
- G.729
- G.729.1
- LC3 (Low Complexity Communication Codec)
- LC3plus
- Opus
- SBC/mSBC (Sub-Band Coding)

---

*Stack analysis: 2026-04-10*
