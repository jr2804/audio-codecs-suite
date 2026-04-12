"""G.719 codec wrapper using the ITU-T fixed-point reference implementation.

Wraps the G.719 encoder/decoder CLI executables from the ITU-T
software package (2008-06 Release 1.0a, fixed-point).

G.719 is a low-complexity fullband audio codec operating at
16, 32, or 48 kHz sample rate with bitrates of 32, 48, and 64 kbps.

CLI usage::

    encoder: encoder -q -r <rate> -i <input.raw> -o <output.bs>
    decoder: decoder -q -i <input.bs> -o <output.raw>

Rate is in bps (32000, 48000, 64000).
Input/output is raw PCM 16-bit LE, G.192 bitstream format.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.codec import ChannelRange, FormatMode
from audio_codecs_suite.core.options import G719DecodeOptions, G719EncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.subprocess_codec import SubprocessCodec


@registry.register
class G719Codec(SubprocessCodec):
    """G.719 codec wrapper — fullband audio at 32/48/64 kbps.

    Mono, supports 16/32/48 kHz sample rates.
    Uses raw PCM 16-bit LE for CLI I/O.
    """

    name: ClassVar[str] = "g719"
    supported_bitrates: ClassVar[tuple[float, ...]] = (32.0, 48.0, 64.0)
    supported_sample_rates: ClassVar[tuple[int, ...]] = (16000, 32000, 48000)
    default_bitrate: ClassVar[float | None] = 48.0
    EncodeOptions = G719EncodeOptions
    DecodeOptions = G719DecodeOptions

    encoder_bin: ClassVar[str] = "encoder"
    decoder_bin: ClassVar[str] = "decoder"
    default_extension: ClassVar[str] = ".g719"

    channels: ClassVar[ChannelRange] = ChannelRange(1, 1)
    format_modes: ClassVar[tuple[FormatMode, ...]] = (
        FormatMode(
            "32kbps",
            "32 kbps mode",
            channels=ChannelRange(1, 1),
            bitrates=(32.0,),
        ),
        FormatMode(
            "48kbps",
            "48 kbps mode (default)",
            channels=ChannelRange(1, 1),
            bitrates=(48.0,),
        ),
        FormatMode(
            "64kbps",
            "64 kbps mode",
            channels=ChannelRange(1, 1),
            bitrates=(64.0,),
        ),
    )

    @override
    def encode_args(
        self,
        opts: G719EncodeOptions,
        raw_input: Path,
        output: Path,
    ) -> list[str]:
        """Build G.719 encode command."""
        bitrate_bps = int(opts.bitrate * 1000)
        return [
            str(self._encoder_file()),
            "-q",
            "-r",
            str(bitrate_bps),
            "-i",
            str(raw_input),
            "-o",
            str(output),
        ]

    @override
    def decode_args(
        self,
        encoded: Path,
        raw_output: Path,
        *,
        opts: G719DecodeOptions | None = None,
    ) -> list[str]:
        """Build G.719 decode command."""
        return [
            str(self._decoder_file()),
            "-q",
            "-i",
            str(encoded),
            "-o",
            str(raw_output),
        ]
