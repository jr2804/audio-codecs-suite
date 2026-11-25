"""Configuration for Audio Codecs Suite."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

__all__ = ["CodecConfig"]


@dataclass
class CodecConfig:
    """Configuration for the audio codecs suite.

    Pass ``cache_dir=None`` / ``temp_dir=None`` (or omit them) to use computed
    defaults. The fields are declared ``Path | None`` to model construction,
    but are always concrete :class:`~pathlib.Path` after ``__post_init__``
    resolves them.

    Attributes:
        cache_dir: Directory where downloaded/built codec artifacts are stored.
        temp_dir: Directory for temporary intermediate files.
        keep_temp: Whether to keep temporary files after processing.
    """

    cache_dir: Path | None = None
    temp_dir: Path | None = None
    keep_temp: bool = False

    def __post_init__(self) -> None:
        self.cache_dir = self.cache_dir or self._default_cache_dir()
        self.temp_dir = self.temp_dir or self.cache_dir / "tmp"

    def ensure_dirs(self) -> None:
        """Create cache and temp directories if they don't exist."""
        if self.cache_dir is None:
            raise RuntimeError("cache_dir must be resolved before ensure_dirs()")
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        if self.temp_dir is None:
            raise RuntimeError("temp_dir must be resolved before ensure_dirs()")
        self.temp_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _default_cache_dir() -> Path:
        """Resolve the default cache directory.

        Returns:
            ``$XDG_CACHE_HOME/audio-codecs-suite`` or
            ``~/.cache/audio-codecs-suite``.
        """
        xdg = os.environ.get("XDG_CACHE_HOME")
        base = Path(xdg) if xdg else Path.home() / ".cache"
        return base / "audio-codecs-suite"
