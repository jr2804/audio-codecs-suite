"""Setup providers — per-codec download and build recipes."""

from __future__ import annotations

# Re-export shared utilities for backward compatibility
from audio_codecs_suite.setup.providers.amr import (
    AMRProvider,
    detect_build_tools,
    detect_compiler,
    run_build_command,
)
from audio_codecs_suite.setup.providers.amr_wb import AMRWBProvider
from audio_codecs_suite.setup.providers.evs import EVSProvider
from audio_codecs_suite.setup.providers.g722 import G722Provider
from audio_codecs_suite.setup.providers.lc3plus import LC3PlusProvider

__all__ = [
    "AMRProvider",
    "AMRWBProvider",
    "EVSProvider",
    "G722Provider",
    "LC3PlusProvider",
    "detect_build_tools",
    "detect_compiler",
    "run_build_command",
]
