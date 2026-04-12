"""ITU-T G.723.1 codec wrapper using ITU-T reference implementation.

G.723.1 is a dual-rate speech coder at 5.3 kbps (ACELP) or 6.3 kbps (MP-MLQ).
The encoder reads raw 16-bit PCM at 8 kHz and outputs G.723.1 bitstreams.
The decoder reads G.723.1 bitstreams and outputs raw 16-bit PCM.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.options import G723DecodeOptions, G723EncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.subprocess_codec import SubprocessCodec

# G.723.1 supports two bitrates: 5.3 and 6.3 kbps
_BITRATE_TO_RATE: dict[float, str] = {
    5.3: "-r53",  # ACELP 5.3 kbps
    6.3: "-r63",  # MP-MLQ 6.3 kbps
}


@registry.register
class G723Codec(SubprocessCodec):
    """G.723.1 codec wrapper using ITU-T reference implementation.

    G.723.1 supports two bitrates: 5.3 kbps (ACELP) and 6.3 kbps (MP-MLQ).
    Sample rate is 8 kHz (narrowband).

    CLI: ``lbccodec -c [-r53|-r63] input.raw output.g723``
    CLI: ``lbccodec -d input.g723 output.raw``
    """

    name: ClassVar[str] = "g723"
    encoder_bin: ClassVar[str] = "coder"
    decoder_bin: ClassVar[str] = "decoder"
    default_extension: ClassVar[str] = ".g723"
    supported_bitrates: ClassVar[tuple[float, ...]] = (5.3, 6.3)
    supported_sample_rates: ClassVar[tuple[int, ...]] = (8000,)
    EncodeOptions = G723EncodeOptions
    DecodeOptions = G723DecodeOptions
    default_bitrate: ClassVar[float] = 6.3

    @override
    def encode_args(
        self,
        opts: G723EncodeOptions,
        raw_input: Path,
        output: Path,
    ) -> list[str]:
        rate_flag = _BITRATE_TO_RATE.get(opts.bitrate)
        if rate_flag is None:
            msg = f"Unsupported G.723.1 bitrate: {opts.bitrate} kbps"
            raise ValueError(msg)
        return [
            str(self._encoder_file()),
            "-c",
            rate_flag,
            str(raw_input),
            str(output),
        ]

    @override
    def decode_args(
        self,
        encoded: Path,
        raw_output: Path,
        *,
        opts: G723DecodeOptions | None = None,
    ) -> list[str]:
        return [str(self._decoder_file()), "-d", str(encoded), str(raw_output)]
