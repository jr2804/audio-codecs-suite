"""AMR-WB codec wrapper using the 3GPP TS 26.204 reference implementation.

The 3GPP AMR-WB floating-point encoder/decoder are subprocess-wrapped.
The encoder reads raw 16-bit PCM at 16 kHz and outputs AMR-WB bitstreams.
The decoder reads AMR-WB bitstreams and outputs raw 16-bit PCM.

This wrapper handles WAV ↔ raw PCM conversion automatically.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar, override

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
    Requires the reference encoder/decoder to be built via ``setup amr-wb``.
    """

    name: ClassVar[str] = "amr-wb"
    supported_bitrates: ClassVar[tuple[float, ...]] = (
        6.6, 8.85, 12.65, 14.25, 15.85, 18.25, 19.85, 23.05, 23.85,
    )
    supported_sample_rates: ClassVar[tuple[int, ...]] = (16000,)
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
        """Build AMR-WB encoder command.

        Args:
            bitrate: Target bitrate in kbps.
            raw_input: Path to raw PCM input file.
            output: Path for the encoded output file.
            **kwargs: Ignored (for API compatibility).

        Returns:
            Command arguments for the AMR-WB encoder.
        """
        mode = _BITRATE_TO_MODE[bitrate]
        return [str(self._encoder_path()), str(mode), str(raw_input), str(output)]

    @override
    def decode_args(self, encoded: Path, raw_output: Path, **kwargs: object) -> list[str]:
        """Build AMR-WB decoder command.

        Args:
            encoded: Path to the AMR-WB bitstream file.
            raw_output: Path for the raw PCM output file.
            **kwargs: Ignored (for API compatibility).

        Returns:
            Command arguments for the AMR-WB decoder.
        """
        return [str(self._decoder_path()), str(encoded), str(raw_output)]
