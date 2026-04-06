"""EVS codec wrapper using the 3GPP TS 26.443 reference implementation.

The 3GPP EVS floating-point encoder/decoder are subprocess-wrapped.
The encoder (EVS_cod) reads raw 16-bit PCM at 8/16/32/48 kHz and outputs
EVS bitstreams in G.192 format. The decoder (EVS_dec) reads EVS bitstreams
and outputs raw 16-bit PCM at the specified sample rate.

This wrapper handles WAV ↔ raw PCM conversion automatically.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.subprocess_codec import SubprocessCodec
from audio_codecs_suite.exceptions import AudioFormatError

# EVS native bitrates in kbps
_NATIVE_BITRATES = (5.9, 7.2, 8.0, 9.6, 13.2, 16.4, 24.4, 32.0, 48.0, 64.0, 96.0, 128.0)

# AMR-WB IO bitrates in kbps
_AMRWB_IO_BITRATES = (6.6, 8.85, 12.65, 14.25, 15.85, 18.25, 19.85, 23.05, 23.85)

# All supported sample rates in Hz
_SAMPLE_RATES = (8000, 16000, 32000, 48000)

# Map sample rate to kHz string used by EVS CLI
_SR_TO_KHZ: dict[int, int] = {
    8000: 8,
    16000: 16,
    32000: 32,
    48000: 48,
}

# Map kbps → bps for the encoder CLI
_KBPS_TO_BPS: dict[float, int] = {br: int(br * 1000) for br in _NATIVE_BITRATES + _AMRWB_IO_BITRATES}


@registry.register
class EVSCodec(SubprocessCodec):
    """EVS codec wrapper using 3GPP TS 26.443 reference implementation.

    Supports EVS native modes (5.9–128 kbps) and AMR-WB IO modes (6.6–23.85 kbps)
    at sample rates of 8, 16, 32, and 48 kHz.
    Requires the reference encoder/decoder to be built via ``setup evs``.
    """

    name: ClassVar[str] = "evs"
    supported_bitrates: ClassVar[tuple[float, ...]] = _NATIVE_BITRATES + _AMRWB_IO_BITRATES
    supported_sample_rates: ClassVar[tuple[int, ...]] = _SAMPLE_RATES
    encoder_bin: ClassVar[str] = "EVS_cod"
    decoder_bin: ClassVar[str] = "EVS_dec"
    default_extension: ClassVar[str] = ".evs"

    @override
    def encode_args(
        self,
        bitrate: float,
        raw_input: Path,
        output: Path,
        **kwargs: object,
    ) -> list[str]:
        """Build EVS encoder command.

        Args:
            bitrate: Target bitrate in kbps.
            raw_input: Path to raw PCM input file.
            output: Path for the encoded output file.
            **kwargs: Must include 'sample_rate' (int) for input sample rate.

        Returns:
            Command arguments for the EVS encoder.
        """
        bps = _KBPS_TO_BPS[bitrate]
        sample_rate = kwargs.get("sample_rate", 16000)
        if sample_rate not in _SR_TO_KHZ:
            supported = ", ".join(str(s) for s in _SAMPLE_RATES)
            msg = (
                f"EVS supports {supported} Hz, "
                f"got {sample_rate} Hz"
            )
            raise AudioFormatError(str(raw_input), msg)
        fs_khz = _SR_TO_KHZ[sample_rate]
        return [str(self._encoder_path()), str(bps), str(fs_khz), str(raw_input), str(output)]

    @override
    def decode_args(self, encoded: Path, raw_output: Path, **kwargs: object) -> list[str]:
        """Build EVS decoder command.

        Args:
            encoded: Path to the EVS bitstream file.
            raw_output: Path for the raw PCM output file.
            **kwargs: Must include 'sample_rate' (int) for output sample rate.

        Returns:
            Command arguments for the EVS decoder.

        Raises:
            AudioFormatError: If sample_rate is not supported.
        """
        sample_rate = kwargs.get("sample_rate", 16000)
        if sample_rate not in _SR_TO_KHZ:
            supported = ", ".join(str(s) for s in _SAMPLE_RATES)
            msg = (
                f"EVS decode supports {supported} Hz, "
                f"got {sample_rate} Hz"
            )
            raise AudioFormatError(str(encoded), msg)

        fs_khz = _SR_TO_KHZ[sample_rate]
        return [str(self._decoder_path()), str(fs_khz), str(encoded), str(raw_output)]
