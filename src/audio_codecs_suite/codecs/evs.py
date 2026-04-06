"""EVS codec wrapper using the 3GPP TS 26.443 reference implementation.

The 3GPP EVS floating-point encoder/decoder are subprocess-wrapped.
The encoder (EVS_cod) reads raw 16-bit PCM at 8/16/32/48 kHz and outputs
EVS bitstreams in G.192 format. The decoder (EVS_dec) reads EVS bitstreams
and outputs raw 16-bit PCM at the specified sample rate.

This wrapper handles WAV ↔ raw PCM conversion automatically.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import ClassVar, override

import numpy as np
import soundfile as sf

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.codec import CodecProtocol
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.exceptions import (
    AudioFormatError,
    CodecError,
    CodecNotInstalledError,
)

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
class EVSCodec(CodecProtocol):
    """EVS codec wrapper using 3GPP TS 26.443 reference implementation.

    Supports EVS native modes (5.9–128 kbps) and AMR-WB IO modes (6.6–23.85 kbps)
    at sample rates of 8, 16, 32, and 48 kHz.
    Requires the reference encoder/decoder to be built via ``setup evs``.
    """

    name: ClassVar[str] = "evs"
    supported_bitrates: ClassVar[tuple[float, ...]] = _NATIVE_BITRATES + _AMRWB_IO_BITRATES
    supported_sample_rates: ClassVar[tuple[int, ...]] = _SAMPLE_RATES

    def __init__(self, config: CodecConfig | None = None) -> None:
        super().__init__(config)
        self._bin_dir = self._config.cache_dir / self.name / "bin"

    @override
    def _encoder_path(self) -> Path:
        return self._bin_dir / "EVS_cod"

    @override
    def _decoder_path(self) -> Path:
        return self._bin_dir / "EVS_dec"

    @override
    def encode(self, input_path: Path, bitrate: float, output_path: Path | None = None) -> Path:
        """Encode a WAV file to EVS bitstream.

        Args:
            input_path: Path to input WAV file (8/16/32/48 kHz mono 16-bit).
            bitrate: Target bitrate in kbps.
            output_path: Optional output path for the encoded bitstream.

        Returns:
            Path to the encoded EVS bitstream file.

        Raises:
            CodecNotInstalledError: If the encoder is not built.
            AudioFormatError: If input format is invalid.
            CodecError: If encoding fails.
        """
        if not self._encoder_path().is_file():
            raise CodecNotInstalledError(self.name)

        self.validate_bitrate(bitrate)

        # Validate input sample rate
        info = sf.info(str(input_path))
        sr = info.samplerate
        if sr not in _SR_TO_KHZ:
            raise AudioFormatError(
                str(input_path),
                f"EVS supports {', '.join(str(s) for s in _SAMPLE_RATES)} Hz, got {sr} Hz",
            )

        if output_path is None:
            output_path = self._config.temp_dir / f"{input_path.stem}_{self.name}_{bitrate}.evs"

        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Read WAV and convert to raw 16-bit PCM
        samples, _sr = sf.read(str(input_path), dtype="int16")
        if samples.ndim > 1:
            samples = samples.mean(axis=1).astype(np.int16)

        # Write raw PCM to temp file
        raw_pcm = output_path.with_suffix(".raw")
        samples.tofile(str(raw_pcm))

        bps = _KBPS_TO_BPS[bitrate]
        fs_khz = _SR_TO_KHZ[sr]

        try:
            result = subprocess.run(  # noqa: S603
                [str(self._encoder_path()), str(bps), str(fs_khz), str(raw_pcm), str(output_path)],
                capture_output=True,
                text=True,
                timeout=600,
                check=False,
            )
            if result.returncode != 0:
                raise CodecError(
                    f"EVS encoding failed (exit {result.returncode}): {result.stderr}"
                )
        except subprocess.TimeoutExpired:
            raise CodecError("EVS encoding timed out")
        finally:
            raw_pcm.unlink(missing_ok=True)

        if not output_path.is_file():
            raise CodecError("EVS encoding produced no output")

        return output_path

    @override
    def decode(
        self,
        encoded_path: Path,
        output_path: Path | None = None,
        sample_rate: int = 16000,
    ) -> Path:
        """Decode an EVS bitstream back to WAV.

        Args:
            encoded_path: Path to the EVS bitstream file.
            output_path: Optional output path for the decoded WAV file.
            sample_rate: Output sample rate in Hz (8/16/32/48 kHz).

        Returns:
            Path to the decoded WAV file.

        Raises:
            CodecNotInstalledError: If the decoder is not built.
            AudioFormatError: If input is missing or sample rate is invalid.
            CodecError: If decoding fails.
        """
        if not self._decoder_path().is_file():
            raise CodecNotInstalledError(self.name)

        if not encoded_path.is_file():
            raise AudioFormatError(str(encoded_path), "Encoded file not found")

        if sample_rate not in _SR_TO_KHZ:
            raise AudioFormatError(
                str(encoded_path),
                f"EVS decode supports {', '.join(str(s) for s in _SAMPLE_RATES)} Hz, got {sample_rate} Hz",
            )

        if output_path is None:
            output_path = self._config.temp_dir / f"{encoded_path.stem}_decoded.wav"

        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Decode to raw PCM
        raw_pcm = output_path.with_suffix(".raw")

        fs_khz = _SR_TO_KHZ[sample_rate]

        try:
            result = subprocess.run(  # noqa: S603
                [str(self._decoder_path()), str(fs_khz), str(encoded_path), str(raw_pcm)],
                capture_output=True,
                text=True,
                timeout=600,
                check=False,
            )
            if result.returncode != 0:
                raise CodecError(
                    f"EVS decoding failed (exit {result.returncode}): {result.stderr}"
                )
        except subprocess.TimeoutExpired:
            raise CodecError("EVS decoding timed out")

        if not raw_pcm.is_file():
            raise CodecError("EVS decoding produced no output")

        try:
            # Read raw PCM (16-bit signed, specified sample rate, mono) and write as WAV
            samples = np.fromfile(str(raw_pcm), dtype=np.int16)
            sf.write(str(output_path), samples, sample_rate, subtype="PCM_16")
        finally:
            raw_pcm.unlink(missing_ok=True)

        return output_path
