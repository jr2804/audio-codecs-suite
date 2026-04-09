"""Codec 2 wrapper using David Rowe's reference implementation.

Codec 2 is an open-source low-bitrate speech codec (LGPL 2.1) supporting
multiple modes from 700 to 3200 bit/s. The c2enc/c2dec CLI tools are
subprocess-wrapped.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar

from audio_codecs_suite.core.options import Codec2DecodeOptions, Codec2EncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.subprocess_codec import SubprocessCodec


@registry.register
class Codec2Codec(SubprocessCodec):
    """Codec 2 wrapper using drowe67/codec2 reference implementation.

    Codec 2 supports multiple modes at various bitrates. The exact modes
    depend on the built version. The most commonly used mode is 1300 bit/s.
    """

    name: ClassVar[str] = "codec2"
    encoder_bin: ClassVar[str] = "c2enc"
    decoder_bin: ClassVar[str] = "c2dec"
    # Note: supported bitrates depend on the compiled Codec 2 build.
    # The most commonly used modes are listed here.
    default_bitrate: ClassVar[float] = 1.3
    supported_bitrates: ClassVar[tuple[float, ...]] = (
        0.7,  # 700 bit/s
        1.2,  # 1200 bit/s
        1.3,  # 1300 bit/s (most used mode)
        2.0,  # 2000 bit/s
        2.4,  # 2400 bit/s
        3.2,  # 3200 bit/s
    )
    supported_sample_rates: ClassVar[tuple[int, ...]] = (8000,)
    EncodeOptions = Codec2EncodeOptions
    DecodeOptions = Codec2DecodeOptions

    def encode_args(
        self,
        opts: Codec2EncodeOptions,
        raw_input: Path,
        output: Path,
    ) -> list[str]:
        return [
            str(self._encoder_path()),
            str(opts.bitrate),  # mode as bitrate float
            str(raw_input),
            str(output),
        ]

    def decode_args(
        self,
        encoded: Path,
        raw_output: Path,
        *,
        opts: Codec2DecodeOptions | None = None,
    ) -> list[str]:
        return [str(self._decoder_path()), str(encoded), str(raw_output)]
