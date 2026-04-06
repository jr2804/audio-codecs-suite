"""audio_codecs_suite package."""

from __future__ import annotations

import importlib.metadata

try:
    __version__ = importlib.metadata.version(__name__)
except importlib.metadata.PackageNotFoundError:
    __version__ = "0.0.0"  # Fallback for development mode

# Import codecs and setup to trigger registration
import audio_codecs_suite.codecs  # noqa: F401
import audio_codecs_suite.setup  # noqa: F401
