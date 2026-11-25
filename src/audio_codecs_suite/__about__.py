"""Version information for Audio Codecs Suite."""

from __future__ import annotations

import importlib.metadata

try:
    __version__ = importlib.metadata.version("audio_codecs_suite")
except importlib.metadata.PackageNotFoundError:
    __version__ = "0.0.0"

__title__ = "audio_codecs_suite"
__description__ = "Standardized speech codec evaluation toolkit using official SDO reference implementations"
__author__ = "OpenClaw"
__email__ = "openclaw@reimes.ws"
__license__ = "MIT"
__copyright__ = "Copyright 2026, OpenClaw"
