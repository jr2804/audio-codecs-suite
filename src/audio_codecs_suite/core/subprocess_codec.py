"""Base class for subprocess-based codec wrappers.

Handles the full encode/decode pipeline:
- Read any format via soundfile (or raw PCM with explicit params)
- Resample to codec's required sample rate using soxr
- Convert to int16 for the codec subprocess
- Run the codec CLI executable
- Write decoded output as WAV in the decoder's native bit depth
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar, override

import numpy as np
import soundfile as sf

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.codec import CodecProtocol
from audio_codecs_suite.core.runners import run_codec_command
from audio_codecs_suite.exceptions import (
    AudioFormatError,
    CodecError,
    CodecNotInstalledError,
)
from audio_codecs_suite.io.audio import resample, to_int16
from audio_codecs_suite.setup.platform import detect_platform


class SubprocessCodec(CodecProtocol):
    """Base class for codecs that wrap CLI executables via subprocess.

    Subclasses only need to declare ClassVar configuration and implement
    ``encode_args`` and ``decode_args``. The base class handles:
    - Reading any format via soundfile
    - Resampling to the codec's required sample rate
    - Converting to int16 for the codec subprocess
    - Subprocess execution with timeout and error handling
    - Writing decoded output as WAV

    Attributes:
        encoder_bin: Executable filename for the encoder.
        decoder_bin: Executable filename for the decoder.
        default_extension: File extension for encoded output files.
    """

    encoder_bin: ClassVar[str]
    decoder_bin: ClassVar[str]
    default_extension: ClassVar[str]

    def __init__(self, config: CodecConfig | None = None) -> None:
        super().__init__(config)
        platform_info = detect_platform()
        self._bin_dir = (
            self._config.cache_dir / self.name / platform_info.dir_name / "bin"
        )

    @property
    def sample_rate(self) -> int:
        """Default sample rate (first supported rate).

        Returns:
            The first sample rate in supported_sample_rates.
        """
        return self.supported_sample_rates[0]

    @override
    def _encoder_path(self) -> Path:
        """Resolve encoder path in platform-aware cache directory."""
        return self._bin_dir / self.encoder_bin

    @override
    def _decoder_path(self) -> Path:
        """Resolve decoder path in platform-aware cache directory."""
        return self._bin_dir / self.decoder_bin

    def encode_args(
        self,
        bitrate: float,
        raw_input: Path,
        output: Path,
        **kwargs: object,
    ) -> list[str]:
        """Build the CLI command for encoding.

        Args:
            bitrate: Target bitrate in kbps.
            raw_input: Path to raw PCM input file (16-bit signed int).
            output: Path for the encoded output file.
            **kwargs: Additional arguments (e.g. sample_rate for EVS).

        Returns:
            Command arguments list including the encoder binary.
        """
        msg = "Subclasses must implement encode_args"
        raise NotImplementedError(msg)

    def decode_args(self, encoded: Path, raw_output: Path, **kwargs: object) -> list[str]:
        """Build the CLI command for decoding.

        Args:
            encoded: Path to the encoded input file.
            raw_output: Path for the raw PCM output file.
            **kwargs: Additional arguments (e.g. sample_rate for EVS).

        Returns:
            Command arguments list including the decoder binary.
        """
        msg = "Subclasses must implement decode_args"
        raise NotImplementedError(msg)

    def _run_codec(self, cmd: list[str], operation: str) -> None:
        """Run a codec subprocess command.

        Args:
            cmd: Full command to execute.
            operation: Description for error messages (e.g. "encoding").

        Raises:
            CodecError: If the command fails.
        """
        run_codec_command(cmd, operation=operation, codec_name=self.name)

    def _resolve_sample_rate(self, input_sr: int) -> int:
        """Find the best matching supported sample rate for encoding.

        If the input rate is directly supported, return it.
        Otherwise return the closest supported rate (for resampling).

        Args:
            input_sr: Input sample rate in Hz.

        Returns:
            The target sample rate for the codec.
        """
        if input_sr in self.supported_sample_rates:
            return input_sr
        # Pick the closest supported rate
        return min(self.supported_sample_rates, key=lambda sr: abs(sr - input_sr))

    @override
    def encode(self, input_path: Path, bitrate: float, output_path: Path | None = None) -> Path:
        """Encode an audio file using the codec's reference encoder.

        Pipeline: read → resample if needed → convert to int16 →
                  write raw PCM → subprocess encode → verify output.

        Args:
            input_path: Path to input audio file (any format soundfile supports).
            bitrate: Target bitrate in kbps.
            output_path: Optional output path for the encoded file.

        Returns:
            Path to the encoded output file.

        Raises:
            CodecNotInstalledError: If the encoder is not installed.
            CodecError: If encoding fails.
        """
        if not self._encoder_path().is_file():
            raise CodecNotInstalledError(self.name)

        self.validate_bitrate(bitrate)

        if output_path is None:
            output_path = (
                self._config.temp_dir
                / f"{input_path.stem}_{self.name}_{bitrate}{self.default_extension}"
            )

        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Read audio (preserves channels)
        samples, sr = sf.read(str(input_path), always_2d=False, dtype="float64")

        # Determine target sample rate and resample if needed
        target_sr = self._resolve_sample_rate(int(sr))
        samples_2d = samples.reshape(-1, 1) if samples.ndim == 1 else samples

        if target_sr != int(sr):
            samples_2d = resample(samples_2d, int(sr), target_sr)

        # Convert to int16
        pcm_int16 = to_int16(samples_2d)
        # Flatten for raw file: interleave channels
        pcm_flat = pcm_int16.flatten()

        # Write raw PCM to temp file
        raw_pcm = output_path.with_suffix(".raw")
        pcm_flat.tofile(str(raw_pcm))

        try:
            cmd = self.encode_args(bitrate, raw_pcm, output_path, sample_rate=target_sr)
            self._run_codec(cmd, "encoding")
        finally:
            raw_pcm.unlink(missing_ok=True)

        if not output_path.is_file():
            msg = f"{self.name} encoding produced no output"
            raise CodecError(msg)

        return output_path

    @override
    def decode(self, encoded_path: Path, output_path: Path | None = None, **kwargs: int) -> Path:
        """Decode an encoded file back to WAV.

        Pipeline: subprocess decode → read raw PCM → write WAV.

        Args:
            encoded_path: Path to the encoded file.
            output_path: Optional output path for the decoded WAV.
            **kwargs: Additional arguments passed to decode_args
                (e.g. sample_rate for EVS).

        Returns:
            Path to the decoded WAV file (PCM_16).

        Raises:
            CodecNotInstalledError: If the decoder is not installed.
            AudioFormatError: If encoded file not found.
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
            cmd = self.decode_args(encoded_path, raw_pcm, **kwargs)
            self._run_codec(cmd, "decoding")
        except BaseException:
            raw_pcm.unlink(missing_ok=True)
            raise

        if not raw_pcm.is_file():
            msg = f"{self.name} decoding produced no output"
            raise CodecError(msg)

        try:
            out_sr = kwargs.get("sample_rate", self.sample_rate)
            samples = np.fromfile(str(raw_pcm), dtype=np.int16)
            sf.write(str(output_path), samples, out_sr, subtype="PCM_16")
        finally:
            raw_pcm.unlink(missing_ok=True)

        return output_path
