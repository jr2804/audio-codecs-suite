"""Setup providers — per-codec download and build recipes."""

from __future__ import annotations

from audio_codecs_suite.core.runners import run_build_command

# Re-export platform utilities for backward compatibility
from audio_codecs_suite.setup.platform import detect_build_tools, detect_compiler
from audio_codecs_suite.setup.providers.amr import AMRProvider
from audio_codecs_suite.setup.providers.amr_wb import AMRWBProvider
from audio_codecs_suite.setup.providers.codec2 import Codec2Provider
from audio_codecs_suite.setup.providers.evs import EVSProvider
from audio_codecs_suite.setup.providers.g718 import G718Provider
from audio_codecs_suite.setup.providers.g719 import G719Provider
from audio_codecs_suite.setup.providers.g722 import G722Provider
from audio_codecs_suite.setup.providers.g723 import G723Provider
from audio_codecs_suite.setup.providers.g726 import G726Provider
from audio_codecs_suite.setup.providers.g729 import G729Provider
from audio_codecs_suite.setup.providers.g729_1 import G729_1Provider
from audio_codecs_suite.setup.providers.g7221 import G7221Provider
from audio_codecs_suite.setup.providers.imbe import IMBEProvider
from audio_codecs_suite.setup.providers.ivas import IVASProvider
from audio_codecs_suite.setup.providers.lc3 import LC3Provider
from audio_codecs_suite.setup.providers.lc3plus import LC3PlusProvider
from audio_codecs_suite.setup.providers.mp3 import MP3Provider
from audio_codecs_suite.setup.providers.opus import OpusProvider
from audio_codecs_suite.setup.providers.sbc import SBCProvider

__all__ = [
    "AMRProvider",
    "AMRWBProvider",
    "Codec2Provider",
    "EVSProvider",
    "G718Provider",
    "G719Provider",
    "G722Provider",
    "G723Provider",
    "G726Provider",
    "G729Provider",
    "G729_1Provider",
    "G7221Provider",
    "IMBEProvider",
    "IVASProvider",
    "LC3PlusProvider",
    "LC3Provider",
    "MP3Provider",
    "OpusProvider",
    "SBCProvider",
    "detect_build_tools",
    "detect_compiler",
    "run_build_command",
]
