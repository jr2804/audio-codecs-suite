# Coding Conventions

**Analysis Date:** 2026-04-10

## Language & Version

**Python:** 3.13+ required

**Package Manager:** uv
- Use `uv sync --dev -U` or `mise dev` for dependency installation
- Never use `pip install` directly

## Linting & Formatting

**Linter:** ruff with preview mode enabled

**Configuration:** `ruff.toml`

**Enabled Rules:**
- `E` — pycodestyle errors
- `F` — Pyflakes
- `C4` — flake8-comprehensions
- `C90` — mccabe complexity
- `D` — pydocstyle (Google convention)
- `I` — isort imports
- `PT` — flake8-pytest-style
- `PL` — Pylint (including `PLC0415` import-outside-top-level)
- `SIM` — flake8-simplify
- `UP` — pyupgrade
- `W` — pycodestyle warnings
- `S` — flake8-bandit security
- `ANN` — flake8-annotations (type hints)
- `B` — flake8-bugbear
- `NPY` — NumPy-specific rules

**Critical Rule:** `PLC0415` (import-outside-top-level) is **enabled and must never be suppressed**. This applies to both source and test files.

**Line Length:** 160 characters

**Formatter:** ruff format
- Docstring code formatting enabled
- Docstring code line length: 160

**Import Sorting:**
- First-party module: `audio_codecs_suite`
- Use `undersort` for method ordering within classes

## Type Hints

**Requirement:** Mandatory type hints for all functions

**Configuration:** `ty.toml`
- Python version: 3.13
- Sources: `src/`, `tests/`
- Error on warning: true

**Ignored Annotation Rules:**
- `ANN002` — *args without type hint
- `ANN003` — **kwargs without type hint
- `ANN204` — dynamically typed expressions
- `ANN401` — Any type usage

## Documentation

**Docstring Style:** Google-style

**Configuration:**
```toml
[lint.pydocstyle]
convention = "google"
```

**Ignored Docstring Rules:**
- `D100` — Missing docstring in public module
- `D101` — Missing docstring in public class
- `D102` — Missing docstring in public method
- `D103` — Missing docstring in public function
- `D104` — Missing docstring in public package
- `D105` — Missing docstring in magic method
- `D107` — Missing docstring in __init__
- `D200` — One-line docstring should fit on one line
- `D205` — Blank line required between summary and description
- `D212` — Multi-line docstring summary should start at first line
- `D415` — First line should end with period

**When to Document:**
- All public modules, classes, and functions
- Type hints are mandatory even when docstrings are optional
- Complex logic should have inline comments

## Naming Conventions

**Files:**
- Lowercase with underscores: `test_codec.py`, `audio_io.py`
- Test files prefixed with `test_`: `test_*.py`

**Functions & Methods:**
- snake_case: `generate_test_signal()`, `validate_bitrate()`
- Private methods: single underscore prefix `_generate_test_signal()`
- Magic methods: standard Python dunder names `__init__`, `__str__`

**Classes:**
- PascalCase: `PassthroughCodec`, `AMRCodec`, `CodecConfig`
- Test classes: `TestPassthroughCodec`, `TestSetupCommand`

**Variables:**
- snake_case: `sample_rate`, `input_path`
- Constants: UPPER_SNAKE_CASE `_SIGNAL_DURATION`, `_CODEC_NAMES`
- Private variables: single underscore prefix `_test_dir`

**Type Variables & Generics:**
- PascalCase: `T`, `T_Co` (following Python typing conventions)

## Import Organization

**Order:**
1. Future imports: `from __future__ import annotations`
2. Standard library imports
3. Third-party imports
4. First-party imports (`audio_codecs_suite`)

**Example:**
```python
from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from audio_codecs_suite.io.audio import read_audio_info
```

**Path Aliases:** None configured beyond standard isort behavior

## Code Style

**Function Design:**
- Maximum locals: 20 (pylint configuration)
- Avoid complex structures (C901 ignored but keep functions focused)
- Use type hints for all parameters and return values

**Class Design:**
- Method ordering: public → protected (`_`) → private (`__`)
- Within visibility: instance → class → static methods
- Use `@dataclass(frozen=True)` for immutable configuration

**Error Handling:**
- Custom exception hierarchy in `src/audio_codecs_suite/exceptions.py`
- Base: `CodecError`
- Specific: `CodecNotInstalledError`, `AudioFormatError`, `BuildError`
- Include context in exception messages

**Logging:**
- Not detected in current codebase
- Use standard `logging` module when needed

## Forbidden Patterns

**Never:**
- Suppress `PLC0415` (import-outside-top-level) — applies to tests too
- Use `urllib` or `requests` — use `niquests` for HTTP
- Use `pip install` directly — use `uv` only
- Add `# noqa` comments to bypass linter rules
- Place reference binaries in repo — use `~/.cache/audio-codecs-suite/`

**Test Files:**
- `S101` (assert statements) allowed — pytest default behavior
- `PLR6301` (no-self-use) ignored for test methods

## Commands

```bash
mise format       # Format code (undersort, ruff format, isort)
mise lint         # Run linter (ruff check)
mise type-check   # Run type checker (ty check)
mise format-md    # Format Markdown files
mise spell        # Run spell checker (codespell)
```

**PR Order:** `mise format → mise lint → mise type-check → mise test`

---

*Convention analysis: 2026-04-10*
