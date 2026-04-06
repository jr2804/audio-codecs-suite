"""G.722 codec wrapper using the sippy/libg722 reference implementation.

The G.722 encoder/decoder are subprocess-wrapped via a contrib CLI
that reads raw 16-bit PCM at 16 kHz and outputs G.722 bitstreams
(or vice versa). This wrapper handles WAV ↔ raw PCM conversion
automatically via the SubprocessCodec base class.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.subprocess_codec import SubprocessCodec

# Map bitrate (kbps) to G.722 mode index: 48→0, 56→1, 64→2
_BITRATE_TO_MODE: dict[float, int] = {
    48.0: 0,
    56.0: 1,
    64.0: 2,
}


@registry.register
class G722Codec(SubprocessCodec):
    """G.722 codec wrapper using sippy/libg722 reference implementation.

    Supports 3 bitrates: 48, 56, and 64 kbps at 16 kHz sample rate.
    Requires the reference encoder/decoder to be built via ``setup g722``.
    """

    name: ClassVar[str] = "g722"
    supported_bitrates: ClassVar[tuple[float, ...]] = (48.0, 56.0, 64.0)
    supported_sample_rates: ClassVar[tuple[int, ...]] = (16000,)
    encoder_bin: ClassVar[str] = "g722_encoder"
    decoder_bin: ClassVar[str] = "g722_decoder"
    default_extension: ClassVar[str] = ".g722"

    @override
    def encode_args(
        self,
        bitrate: float,
        raw_input: Path,
        output: Path,
        **kwargs: object,
    ) -> list[str]:
        """Build G.722 encoder command.

        Args:
            bitrate: Target bitrate in kbps.
            raw_input: Path to raw PCM input file.
            output: Path for the encoded output file.
            **kwargs: Ignored (for API compatibility).

        Returns:
            Command arguments for the G.722 encoder.
        """
        mode = _BITRATE_TO_MODE[bitrate]
        return [str(self._encoder_path()), str(mode), str(raw_input), str(output)]

    @override
    def decode_args(self, encoded: Path, raw_output: Path, **kwargs: object) -> list[str]:
        """Build G.722 decoder command.

        Args:
            encoded: Path to the G.722 bitstream file.
            raw_output: Path for the raw PCM output file.
            **kwargs: Ignored (for API compatibility).

        Returns:
            Command arguments for the G.722 decoder.
        """
        mode = _BITRATE_TO_MODE.get(
            kwargs.get("bitrate", 64.0),  # type: ignore[arg-type]
            2,
        )
        return [str(self._decoder_path()), str(mode), str(encoded), str(raw_output)]
