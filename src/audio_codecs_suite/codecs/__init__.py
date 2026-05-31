"""Audio Codecs Suite — Codec wrappers module.

Importing this module registers all available codec wrappers.
Each import is isolated: a broken codec dependency never prevents the
rest from loading. Failed codecs are tracked in ``_FAILED_CODECS``.
"""

from __future__ import annotations

import logging

_logger = logging.getLogger(__name__)

_FAILED_CODECS: list[str] = []

try:
    from audio_codecs_suite.codecs.amr import AMRCodec
except Exception:
    _logger.warning("Codec AMR failed to load and will be unavailable", exc_info=True)
    AMRCodec = None  # type: ignore
    _FAILED_CODECS.append("AMRCodec")

try:
    from audio_codecs_suite.codecs.amr_wb import AMRWBCodec
except Exception:
    _logger.warning("Codec AMR-WB failed to load and will be unavailable", exc_info=True)
    AMRWBCodec = None  # type: ignore
    _FAILED_CODECS.append("AMRWBCodec")

try:
    from audio_codecs_suite.codecs.codec2 import Codec2Codec
except Exception:
    _logger.warning("Codec Codec2 failed to load and will be unavailable", exc_info=True)
    Codec2Codec = None  # type: ignore
    _FAILED_CODECS.append("Codec2Codec")

try:
    from audio_codecs_suite.codecs.evs import EVSCodec
except Exception:
    _logger.warning("Codec EVS failed to load and will be unavailable", exc_info=True)
    EVSCodec = None  # type: ignore
    _FAILED_CODECS.append("EVSCodec")

try:
    from audio_codecs_suite.codecs.g718 import G718Codec
except Exception:
    _logger.warning("Codec G.718 failed to load and will be unavailable", exc_info=True)
    G718Codec = None  # type: ignore
    _FAILED_CODECS.append("G718Codec")

try:
    from audio_codecs_suite.codecs.g719 import G719Codec
except Exception:
    _logger.warning("Codec G.719 failed to load and will be unavailable", exc_info=True)
    G719Codec = None  # type: ignore
    _FAILED_CODECS.append("G719Codec")

try:
    from audio_codecs_suite.codecs.g722 import G722Codec
except Exception:
    _logger.warning("Codec G.722 failed to load and will be unavailable", exc_info=True)
    G722Codec = None  # type: ignore
    _FAILED_CODECS.append("G722Codec")

try:
    from audio_codecs_suite.codecs.g723 import G723Codec
except Exception:
    _logger.warning("Codec G.723.1 failed to load and will be unavailable", exc_info=True)
    G723Codec = None  # type: ignore
    _FAILED_CODECS.append("G723Codec")

try:
    from audio_codecs_suite.codecs.g726 import G726Codec
except Exception:
    _logger.warning("Codec G.726 failed to load and will be unavailable", exc_info=True)
    G726Codec = None  # type: ignore
    _FAILED_CODECS.append("G726Codec")

try:
    from audio_codecs_suite.codecs.g729 import G729Codec
except Exception:
    _logger.warning("Codec G.729 failed to load and will be unavailable", exc_info=True)
    G729Codec = None  # type: ignore
    _FAILED_CODECS.append("G729Codec")

try:
    from audio_codecs_suite.codecs.g729_1 import G729_1Codec
except Exception:
    _logger.warning("Codec G.729.1 failed to load and will be unavailable", exc_info=True)
    G729_1Codec = None  # type: ignore
    _FAILED_CODECS.append("G729_1Codec")

try:
    from audio_codecs_suite.codecs.g7221 import G7221Codec
except Exception:
    _logger.warning("Codec G.722.1 failed to load and will be unavailable", exc_info=True)
    G7221Codec = None  # type: ignore
    _FAILED_CODECS.append("G7221Codec")

try:
    from audio_codecs_suite.codecs.imbe import IMBECodec
except Exception:
    _logger.warning("Codec IMBE failed to load and will be unavailable", exc_info=True)
    IMBECodec = None  # type: ignore
    _FAILED_CODECS.append("IMBECodec")

try:
    from audio_codecs_suite.codecs.ivas import IVASCodec
except Exception:
    _logger.warning("Codec IVAS failed to load and will be unavailable", exc_info=True)
    IVASCodec = None  # type: ignore
    _FAILED_CODECS.append("IVASCodec")

try:
    from audio_codecs_suite.codecs.lc3 import LC3Codec
except Exception:
    _logger.warning("Codec LC3 failed to load and will be unavailable", exc_info=True)
    LC3Codec = None  # type: ignore
    _FAILED_CODECS.append("LC3Codec")

try:
    from audio_codecs_suite.codecs.lc3plus import LC3PlusCodec
except Exception:
    _logger.warning("Codec LC3plus failed to load and will be unavailable", exc_info=True)
    LC3PlusCodec = None  # type: ignore
    _FAILED_CODECS.append("LC3PlusCodec")

try:
    from audio_codecs_suite.codecs.mp3 import MP3Codec
except Exception:
    _logger.warning("Codec MP3 failed to load and will be unavailable", exc_info=True)
    MP3Codec = None  # type: ignore
    _FAILED_CODECS.append("MP3Codec")

try:
    from audio_codecs_suite.codecs.opus import OpusCodec
except Exception:
    _logger.warning("Codec Opus failed to load and will be unavailable", exc_info=True)
    OpusCodec = None  # type: ignore
    _FAILED_CODECS.append("OpusCodec")

try:
    from audio_codecs_suite.codecs.passthrough import PassthroughCodec
except Exception:
    _logger.warning("Codec Passthrough failed to load and will be unavailable", exc_info=True)
    PassthroughCodec = None  # type: ignore
    _FAILED_CODECS.append("PassthroughCodec")

try:
    from audio_codecs_suite.codecs.sbc import SBCCodec
except Exception:
    _logger.warning("Codec SBC failed to load and will be unavailable", exc_info=True)
    SBCCodec = None  # type: ignore
    _FAILED_CODECS.append("SBCCodec")

_ALL_CODEC_NAMES = [
    "AMRCodec",
    "AMRWBCodec",
    "Codec2Codec",
    "EVSCodec",
    "G718Codec",
    "G719Codec",
    "G722Codec",
    "G723Codec",
    "G726Codec",
    "G729Codec",
    "G729_1Codec",
    "G7221Codec",
    "IMBECodec",
    "IVASCodec",
    "LC3Codec",
    "LC3PlusCodec",
    "MP3Codec",
    "OpusCodec",
    "PassthroughCodec",
    "SBCCodec",
]

__all__ = [name for name in _ALL_CODEC_NAMES if globals().get(name) is not None]
