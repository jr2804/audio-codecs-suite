"""Audio Codecs Suite — Codec wrappers module.

Importing this module registers all available codec wrappers.
"""

from __future__ import annotations

# AMR-NB is imported conditionally — it needs the reference codec built
# to be functional, but it always registers itself.
from audio_codecs_suite.codecs.amr import AMRCodec  # noqa: F401
from audio_codecs_suite.codecs.amr_wb import AMRWBCodec  # noqa: F401
from audio_codecs_suite.codecs.codec2 import Codec2Codec  # noqa: F401
from audio_codecs_suite.codecs.evs import EVSCodec  # noqa: F401
from audio_codecs_suite.codecs.g718 import G718Codec  # noqa: F401
from audio_codecs_suite.codecs.g719 import G719Codec  # noqa: F401
from audio_codecs_suite.codecs.g722 import G722Codec  # noqa: F401
from audio_codecs_suite.codecs.g723 import G723Codec  # noqa: F401
from audio_codecs_suite.codecs.g726 import G726Codec  # noqa: F401
from audio_codecs_suite.codecs.g729 import G729Codec  # noqa: F401
from audio_codecs_suite.codecs.g729_1 import G729_1Codec  # noqa: F401
from audio_codecs_suite.codecs.g7221 import G7221Codec  # noqa: F401
from audio_codecs_suite.codecs.imbe import IMBECodec  # noqa: F401
from audio_codecs_suite.codecs.ivas import IVASCodec  # noqa: F401
from audio_codecs_suite.codecs.lc3 import LC3Codec  # noqa: F401
from audio_codecs_suite.codecs.lc3plus import LC3PlusCodec  # noqa: F401
from audio_codecs_suite.codecs.mp3 import MP3Codec  # noqa: F401
from audio_codecs_suite.codecs.opus import OpusCodec  # noqa: F401
from audio_codecs_suite.codecs.passthrough import PassthroughCodec  # noqa: F401
from audio_codecs_suite.codecs.sbc import SBCCodec  # noqa: F401

__all__ = [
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
