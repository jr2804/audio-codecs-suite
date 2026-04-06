"""AMR-NB codec wrapper using the 3GPP TS 26.104 reference implementation.

The 3GPP AMR-NB floating-point encoder/decoder are subprocess-wrapped.
The encoder reads raw 16-bit PCM at 8 kHz and outputs AMR bitstreams.
The decoder reads AMR bitstreams and outputs raw 16-bit PCM.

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

# Required sample rate for AMR-NB
_SAMPLE_RATE = 8000


@registry.register
class AMRNBCodec(CodecProtocol):
    """AMR-NB codec wrapper using 3GPP TS 26.104 reference implementation.

    Supports 8 bitrates from 4.75 to 12.2 kbps at 8 kHz sample rate.
    Requires the reference encoder/decoder to be built via ``setup amr-nb``.
    """

    name: ClassVar[str] = "amr-nb"
    supported_bitrates: ClassVar[tuple[float, ...]] = (
        4.75, 5.15, 5.9, 6.7, 7.4, 7.95, 10.2, 12.2,
    )
    supported_sample_rates: ClassVar[tuple[int, ...]] = (_SAMPLE_RATE,)

    def __init__(self, config: CodecConfig | None = None) -> None:
        super().__init__(config)
        self._bin_dir = self._config.cache_dir / self.name / "bin"

    @override
    def _encoder_path(self) -> Path:
        return self._bin_dir / "encoder"

    @override
    def _decoder_path(self) -> Path:
        return self._bin_dir / "decoder"

    @override
    def encode(self, input_path: Path, bitrate: float, output_path: Path | None = None) -> Path:
        """Encode a WAV file to AMR-NB bitstream.

        Args:
            input_path: Path to input WAV file (must be 8 kHz mono 16-bit).
            bitrate: Target bitrate in kbps.
            output_path: Optional output path for the encoded bitstream.

        Returns:
            Path to the encoded AMR bitstream file.

        Raises:
            CodecNotInstalledError: If the encoder is not built.
            AudioFormatError: If input format is invalid.
            CodecError: If encoding fails.
        """
        if not self._encoder_path().is_file():
            raise CodecNotInstalledError(self.name)

        self.validate_bitrate(bitrate)

        mode = _BITRATE_TO_MODE[bitrate]

        # Validate input is 8 kHz mono
        info = sf.info(str(input_path))
        if info.samplerate != _SAMPLE_RATE:
            raise AudioFormatError(
                str(input_path),
                f"AMR-NB requires {_SAMPLE_RATE} Hz, got {info.samplerate} Hz",
            )

        if output_path is None:
            output_path = self._config.temp_dir / f"{input_path.stem}_{self.name}_{bitrate}.amr"

        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Read WAV and convert to raw 16-bit PCM for the reference encoder
        samples, sr = sf.read(str(input_path), dtype="int16")
        if samples.ndim > 1:
            # Mix down to mono
            samples = samples.mean(axis=1).astype(np.int16)

        # Write raw PCM to temp file
        raw_pcm = output_path.with_suffix(".raw")
        samples.tofile(str(raw_pcm))

        try:
            result = subprocess.run(  # noqa: S603
                [str(self._encoder_path()), mode, str(raw_pcm), str(output_path)],
                capture_output=True,
                text=True,
                timeout=300,
                check=False,
            )
            if result.returncode != 0:
                raise CodecError(
                    f"AMR-NB encoding failed (exit {result.returncode}): {result.stderr}"
                )
        except subprocess.TimeoutExpired:
            raise CodecError("AMR-NB encoding timed out")
        finally:
            raw_pcm.unlink(missing_ok=True)

        if not output_path.is_file():
            raise CodecError("AMR-NB encoding produced no output")

        return output_path

    @override
    def decode(self, encoded_path: Path, output_path: Path | None = None) -> Path:
        """Decode an AMR-NB bitstream back to WAV.

        Args:
            encoded_path: Path to the AMR bitstream file.
            output_path: Optional output path for the decoded WAV file.

        Returns:
            Path to the decoded WAV file.

        Raises:
            CodecNotInstalledError: If the decoder is not built.
            CodecError: If decoding fails.
        """
        if not self._decoder_path().is_file():
            raise CodecNotInstalledError(self.name)

        if not encoded_path.is_file():
            raise AudioFormatError(str(encoded_path), "Encoded file not found")

        if output_path is None:
            output_path = self._config.temp_dir / f"{encoded_path.stem}_decoded.wav"

        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Decode to raw PCM
        raw_pcm = output_path.with_suffix(".raw")

        try:
            result = subprocess.run(  # noqa: S603
                [str(self._decoder_path()), str(encoded_path), str(raw_pcm)],
                capture_output=True,
                text=True,
                timeout=300,
                check=False,
            )
            if result.returncode != 0:
                raise CodecError(
                    f"AMR-NB decoding failed (exit {result.returncode}): {result.stderr}"
                )
        except subprocess.TimeoutExpired:
            raise CodecError("AMR-NB decoding timed out")

        if not raw_pcm.is_file():
            raise CodecError("AMR-NB decoding produced no output")

        try:
            # Read raw PCM (16-bit signed, 8 kHz, mono) and write as WAV
            samples = np.fromfile(str(raw_pcm), dtype=np.int16)
            sf.write(str(output_path), samples, _SAMPLE_RATE, subtype="PCM_16")
        finally:
            raw_pcm.unlink(missing_ok=True)

        return output_path
