"""AMR-WB codec wrapper using the 3GPP TS 26.204 reference implementation.

The 3GPP AMR-WB floating-point encoder/decoder are subprocess-wrapped.
The encoder reads raw 16-bit PCM at 16 kHz and outputs AMR-WB bitstreams.
The decoder reads AMR-WB bitstreams and outputs raw 16-bit PCM.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.options import AMRWBDecodeOptions, AMRWBEncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.subprocess_codec import SubprocessCodec

# Map bitrate (kbps) to AMR-WB mode index used by the encoder CLI
_BITRATE_TO_MODE: dict[float, int] = {
    6.6: 0,
    8.85: 1,
    12.65: 2,
    14.25: 3,
    15.85: 4,
    18.25: 5,
    19.85: 6,
    23.05: 7,
    23.85: 8,
}


@registry.register
class AMRWBCodec(SubprocessCodec):
    """AMR-WB codec wrapper using 3GPP TS 26.204 reference implementation.

    Supports 9 bitrates from 6.6 to 23.85 kbps at 16 kHz sample rate.
    """

    name: ClassVar[str] = "amr-wb"
    default_bitrate: ClassVar[float] = 23.85
    supported_bitrates: ClassVar[tuple[float, ...]] = (
        6.6,
        8.85,
        12.65,
        14.25,
        15.85,
        18.25,
        19.85,
        23.05,
        23.85,
    )
    supported_sample_rates: ClassVar[tuple[int, ...]] = (16000,)
    EncodeOptions = AMRWBEncodeOptions
    DecodeOptions = AMRWBDecodeOptions

    encoder_bin: ClassVar[str] = "encoder"
    decoder_bin: ClassVar[str] = "decoder"
    default_extension: ClassVar[str] = ".amr"

    @override
    def encode_args(
        self,
        opts: AMRWBEncodeOptions,
        raw_input: Path,
        output: Path,
    ) -> list[str]:
        """Build AMR-WB encode command: encoder MODE input.raw output.amr."""
        mode = _BITRATE_TO_MODE[opts.bitrate]
        return [str(self._encoder_file()), str(mode), str(raw_input), str(output)]

    @override
    def decode_args(
        self,
        encoded: Path,
        raw_output: Path,
        *,
        opts: AMRWBDecodeOptions | None = None,
    ) -> list[str]:
        """Build AMR-WB decode command: decoder input.amr output.raw."""
        return [str(self._decoder_file()), str(encoded), str(raw_output)]
