"""AMR-NB codec wrapper using the 3GPP TS 26.104 reference implementation.

The 3GPP AMR-NB floating-point encoder/decoder are subprocess-wrapped.
The encoder reads raw 16-bit PCM at 8 kHz and outputs AMR bitstreams.
The decoder reads AMR bitstreams and outputs raw 16-bit PCM.

This wrapper handles WAV ↔ raw PCM conversion automatically.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar, override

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
class AMRNBCodec(SubprocessCodec):
    """AMR-NB codec wrapper using 3GPP TS 26.104 reference implementation.

    Supports 8 bitrates from 4.75 to 12.2 kbps at 8 kHz sample rate.
    Requires the reference encoder/decoder to be built via ``setup amr-nb``.
    """

    name: ClassVar[str] = "amr-nb"
    supported_bitrates: ClassVar[tuple[float, ...]] = (
        4.75, 5.15, 5.9, 6.7, 7.4, 7.95, 10.2, 12.2,
    )
    supported_sample_rates: ClassVar[tuple[int, ...]] = (8000,)
    encoder_bin: ClassVar[str] = "encoder"
    decoder_bin: ClassVar[str] = "decoder"
    default_extension: ClassVar[str] = ".amr"

    @override
    def encode_args(
        self,
        bitrate: float,
        raw_input: Path,
        output: Path,
        **kwargs: object,
    ) -> list[str]:
        """Build AMR-NB encoder command.

        Args:
            bitrate: Target bitrate in kbps.
            raw_input: Path to raw PCM input file.
            output: Path for the encoded output file.
            **kwargs: Ignored (for API compatibility).

        Returns:
            Command arguments for the AMR-NB encoder.
        """
        mode = _BITRATE_TO_MODE[bitrate]
        return [str(self._encoder_path()), mode, str(raw_input), str(output)]

    @override
    def decode_args(self, encoded: Path, raw_output: Path, **kwargs: object) -> list[str]:
        """Build AMR-NB decoder command.

        Args:
            encoded: Path to the AMR bitstream file.
            raw_output: Path for the raw PCM output file.
            **kwargs: Ignored (for API compatibility).

        Returns:
            Command arguments for the AMR-NB decoder.
        """
        return [str(self._decoder_path()), str(encoded), str(raw_output)]
