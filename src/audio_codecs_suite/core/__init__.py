"""Audio Codecs Suite — Core module."""

from audio_codecs_suite.core.codec import CodecProtocol, DecodeOptions, EncodeOptions
from audio_codecs_suite.core.options import (
    AMRDecodeOptions,
    AMREncodeOptions,
    AMRWBDecodeOptions,
    AMRWBEncodeOptions,
    BandwidthLimitOptions,
    BitrateOptions,
    BitstreamFormatOptions,
    DelayCompensationOptions,
    DtxOptions,
    EVSDecodeOptions,
    EVSEncodeOptions,
    FrameDurationOptions,
    G722DecodeOptions,
    G722EncodeOptions,
    LC3PlusDecodeOptions,
    LC3PlusEncodeOptions,
    SampleRateOptions,
    VoipOptions,
)
from audio_codecs_suite.core.pipeline import Pipeline
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.result import CodecResult
from audio_codecs_suite.core.runners import run_build_command, run_codec_command
from audio_codecs_suite.core.subprocess_codec import SubprocessCodec

__all__ = [
    "AMRDecodeOptions",
    "AMREncodeOptions",
    "AMRWBDecodeOptions",
    "AMRWBEncodeOptions",
    "BandwidthLimitOptions",
    "BitrateOptions",
    "BitstreamFormatOptions",
    "CodecProtocol",
    "CodecResult",
    "DecodeOptions",
    "DelayCompensationOptions",
    "DtxOptions",
    "EVSDecodeOptions",
    "EVSEncodeOptions",
    "EncodeOptions",
    "FrameDurationOptions",
    "G722DecodeOptions",
    "G722EncodeOptions",
    "LC3PlusDecodeOptions",
    "LC3PlusEncodeOptions",
    "Pipeline",
    "SampleRateOptions",
    "SubprocessCodec",
    "VoipOptions",
    "registry",
    "run_build_command",
    "run_codec_command",
]
