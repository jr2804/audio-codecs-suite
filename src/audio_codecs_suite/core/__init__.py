"""Audio Codecs Suite — Core module."""

from audio_codecs_suite.core.codec import CodecProtocol
from audio_codecs_suite.core.pipeline import Pipeline
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.result import CodecResult
from audio_codecs_suite.core.runners import run_build_command, run_codec_command
from audio_codecs_suite.core.subprocess_codec import SubprocessCodec

__all__ = [
    "CodecProtocol",
    "CodecResult",
    "Pipeline",
    "SubprocessCodec",
    "registry",
    "run_build_command",
    "run_codec_command",
]
