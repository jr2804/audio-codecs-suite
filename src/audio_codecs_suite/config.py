"""Configuration for Audio Codecs Suite."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _default_cache_dir() -> Path:
    """Determine the default cache directory for codec artifacts.

    Returns:
        Path to the cache directory (~/.cache/audio-codecs-suite/).
    """
    xdg = os.environ.get("XDG_CACHE_HOME")
    base = Path(xdg) if xdg else Path.home() / ".cache"
    return base / "audio-codecs-suite"


def _default_temp_dir() -> Path:
    """Determine the default temp directory for intermediate files.

    Returns:
        Path to the temp directory (inside cache dir).
    """
    return _default_cache_dir() / "tmp"


@dataclass(frozen=True)
class CodecConfig:
    """Immutable configuration for the audio codecs suite.

    Attributes:
        cache_dir: Directory where downloaded/built codec artifacts are stored.
        temp_dir: Directory for temporary intermediate files.
        keep_temp: Whether to keep temporary files after processing.
    """

    cache_dir: Path = field(default_factory=_default_cache_dir)
    temp_dir: Path = field(default_factory=_default_temp_dir)
    keep_temp: bool = False

    def ensure_dirs(self) -> None:
        """Create cache and temp directories if they don't exist."""
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.temp_dir.mkdir(parents=True, exist_ok=True)
