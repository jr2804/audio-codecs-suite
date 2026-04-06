"""LC3plus codec wrapper using the ETSI TS 103 634 reference implementation.

The LC3plus executable handles both encoding and decoding via ``-E`` and ``-D``
flags. Unlike other codecs, LC3plus reads/writes WAV files directly, so this
wrapper bypasses the raw PCM conversion in the SubprocessCodec base class.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.codec import CodecProtocol
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.runners import run_codec_command
from audio_codecs_suite.exceptions import (
    AudioFormatError,
    CodecError,
    CodecNotInstalledError,
)
from audio_codecs_suite.setup.platform import detect_platform

# Common bitrates in kbps
_COMMON_BITRATES = (16.0, 24.0, 32.0, 48.0, 64.0, 96.0, 128.0)

# Supported sample rates in Hz
_SAMPLE_RATES = (8000, 16000, 24000, 32000, 44100, 48000, 96000)


@registry.register
class LC3PlusCodec(CodecProtocol):
    """LC3plus codec wrapper using ETSI TS 103 634 reference implementation.

    Supports common bitrates from 16 to 128 kbps at sample rates from
    8 kHz to 96 kHz. The LC3plus executable reads/writes WAV files directly,
    so the encode/decode methods bypass the raw PCM pipeline.

    Requires the reference codec to be built via ``setup lc3plus``.
    """

    name: ClassVar[str] = "lc3plus"
    supported_bitrates: ClassVar[tuple[float, ...]] = _COMMON_BITRATES
    supported_sample_rates: ClassVar[tuple[int, ...]] = _SAMPLE_RATES
    default_extension: ClassVar[str] = ".lc3"

    def __init__(self, config: CodecConfig | None = None) -> None:
        super().__init__(config)
        platform_info = detect_platform()
        self._bin_dir = (
            self._config.cache_dir / self.name / platform_info.dir_name / "bin"
        )

    @property
    def _exe_path(self) -> Path:
        """Path to the LC3plus executable."""
        return self._bin_dir / "LC3plus"

    @override
    def _encoder_path(self) -> Path:
        """Return the path to the encoder executable."""
        return self._exe_path

    @override
    def _decoder_path(self) -> Path:
        """Return the path to the decoder executable."""
        return self._exe_path

    @override
    def encode(self, input_path: Path, bitrate: float, output_path: Path | None = None) -> Path:
        """Encode a WAV file using LC3plus.

        Args:
            input_path: Path to input WAV file.
            bitrate: Target bitrate in kbps.
            output_path: Optional output path for the encoded file.

        Returns:
            Path to the encoded output file.

        Raises:
            CodecNotInstalledError: If the encoder is not installed.
            CodecError: If encoding fails.
        """
        if not self._exe_path.is_file():
            raise CodecNotInstalledError(self.name)

        self.validate_bitrate(bitrate)

        if output_path is None:
            output_path = (
                self._config.temp_dir
                / f"{input_path.stem}_{self.name}_{bitrate}{self.default_extension}"
            )

        output_path.parent.mkdir(parents=True, exist_ok=True)

        bitrate_bps = int(bitrate * 1000)
        cmd = [
            str(self._exe_path),
            "-E",
            str(input_path),
            str(output_path),
            str(bitrate_bps),
        ]
        run_codec_command(cmd, operation="encoding", codec_name=self.name)

        if not output_path.is_file():
            msg = f"{self.name} encoding produced no output"
            raise CodecError(msg)

        return output_path

    @override
    def decode(self, encoded_path: Path, output_path: Path | None = None, **kwargs: int) -> Path:
        """Decode an LC3plus file back to WAV.

        Args:
            encoded_path: Path to the encoded file.
            output_path: Optional output path for the decoded WAV.
            **kwargs: Ignored (for API compatibility).

        Returns:
            Path to the decoded WAV file.

        Raises:
            CodecNotInstalledError: If the decoder is not installed.
            CodecError: If decoding fails.
        """
        if not self._exe_path.is_file():
            raise CodecNotInstalledError(self.name)

        if not encoded_path.is_file():
            raise AudioFormatError(str(encoded_path), "Encoded file not found")

        if output_path is None:
            output_path = self._config.temp_dir / f"{encoded_path.stem}_decoded.wav"

        output_path.parent.mkdir(parents=True, exist_ok=True)

        cmd = [
            str(self._exe_path),
            "-D",
            str(encoded_path),
            str(output_path),
        ]
        run_codec_command(cmd, operation="decoding", codec_name=self.name)

        if not output_path.is_file():
            msg = f"{self.name} decoding produced no output"
            raise CodecError(msg)

        return output_path
