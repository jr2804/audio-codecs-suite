"""Audio Codecs Suite — Setup module.

Importing this module registers all setup providers.
"""

from __future__ import annotations

from audio_codecs_suite.setup.manager import (  # noqa: F401
    SetupAllResult,
    SetupManager,
    SetupProvider,
    get_provider,
    list_provider_names,
    register_provider,
)
from audio_codecs_suite.setup.platform import (  # noqa: F401
    PlatformInfo,
    detect_build_tools,
    detect_compiler,
    detect_platform,
)
from audio_codecs_suite.setup.providers import (  # noqa: F401
    AMRNBProvider,
    AMRWBProvider,
    EVSProvider,
    G722Provider,
    LC3PlusProvider,
)

__all__ = [
    "AMRNBProvider",
    "AMRWBProvider",
    "EVSProvider",
    "G722Provider",
    "LC3PlusProvider",
    "PlatformInfo",
    "SetupAllResult",
    "SetupManager",
    "SetupProvider",
    "detect_build_tools",
    "detect_compiler",
    "detect_platform",
    "get_provider",
    "list_provider_names",
    "register_provider",
]
