"""AMR codec wrapper using the 3GPP TS 26.104 reference implementation.

The 3GPP AMR floating-point encoder/decoder are subprocess-wrapped.
The encoder reads raw 16-bit PCM at 8 kHz and outputs AMR bitstreams.
The decoder reads AMR bitstreams and outputs raw 16-bit PCM.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.options import AMRDecodeOptions, AMREncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.subprocess_codec import SubprocessCodec

# Map bitrate (kbps) to AMR mode string used by the encoder CLI
_BITRATE_TO_MODE: dict[float, str] = {
    4.75: "MR475",
    5.15: "MR515",
    5.9: "MR59",
    6.7: "MR67",
    7.4: "MR74",
    7.95: "MR795",
    10.2: "MR102",
    12.2: "MR122",
}


@registry.register
class AMRCodec(SubprocessCodec):
    """AMR codec wrapper using 3GPP TS 26.104 reference implementation.

    Supports 8 bitrates from 4.75 to 12.2 kbps at 8 kHz sample rate.
    """

    name: ClassVar[str] = "amr"
    default_bitrate: ClassVar[float] = 12.2
    supported_bitrates: ClassVar[tuple[float, ...]] = (
        4.75,
        5.15,
        5.9,
        6.7,
        7.4,
        7.95,
        10.2,
        12.2,
    )
    supported_sample_rates: ClassVar[tuple[int, ...]] = (8000,)
    EncodeOptions = AMREncodeOptions
    DecodeOptions = AMRDecodeOptions

    encoder_bin: ClassVar[str] = "encoder"
    decoder_bin: ClassVar[str] = "decoder"
    default_extension: ClassVar[str] = ".amr"

    @override
    def encode_args(
        self,
        opts: AMREncodeOptions,
        raw_input: Path,
        output: Path,
    ) -> list[str]:
        """Build AMR encode command: encoder MODE input.raw output.amr."""
        mode = _BITRATE_TO_MODE[opts.bitrate]
        return [str(self._encoder_file()), mode, str(raw_input), str(output)]

    @override
    def decode_args(
        self,
        encoded: Path,
        raw_output: Path,
        *,
        opts: AMRDecodeOptions | None = None,
    ) -> list[str]:
        """Build AMR decode command: decoder input.amr output.raw."""
        return [str(self._decoder_file()), str(encoded), str(raw_output)]
