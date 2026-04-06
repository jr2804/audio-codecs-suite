"""Audio Codecs Suite — Core module."""

from audio_codecs_suite.core.codec import CodecProtocol
from audio_codecs_suite.core.pipeline import Pipeline
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.result import CodecResult

__all__ = ["CodecProtocol", "CodecResult", "Pipeline", "registry"]
