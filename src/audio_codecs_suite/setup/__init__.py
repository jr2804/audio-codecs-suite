"""Audio Codecs Suite — Setup module.

Importing this module registers all setup providers.
"""

from __future__ import annotations

from audio_codecs_suite.setup.manager import (  # noqa: F401
    SetupManager,
    SetupProvider,
    get_provider,
    list_provider_names,
    register_provider,
)
from audio_codecs_suite.setup.providers import AMRNBProvider, AMRWBProvider, EVSProvider  # noqa: F401

__all__ = [
    "AMRNBProvider",
    "AMRWBProvider",
    "EVSProvider",
    "SetupManager",
    "SetupProvider",
    "get_provider",
    "list_provider_names",
    "register_provider",
]
