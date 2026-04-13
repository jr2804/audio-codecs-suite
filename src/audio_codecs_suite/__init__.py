"""Audio codecs suite — comprehensive audio codec testing and analysis."""

from __future__ import annotations

from audio_codecs_suite import __about__
from audio_codecs_suite.core import options
from audio_codecs_suite.core.codec import CodecProtocol as Codec
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.pipeline import TranscodePipeline, TranscodeStep

# Import codecs and setup to trigger registration
import audio_codecs_suite.codecs  # noqa: F401
import audio_codecs_suite.setup  # noqa: F401

try:
    __version__ = __about__.__version__
except AttributeError:
    __version__ = "0.0.0"

__all__ = [
    "Codec",
    "registry",
    "TranscodePipeline",
    "TranscodeStep",
    *options.__all__,  # noqa: F405
]