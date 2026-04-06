"""Trivial passthrough codec for testing the pipeline.

This codec copies input to output without any actual encoding/decoding.
It exists solely to validate the core architecture (registry, pipeline, I/O)
without requiring any real codec reference implementations.
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.codec import CodecProtocol
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.exceptions import AudioFormatError


@registry.register
class PassthroughCodec(CodecProtocol):
    """A trivial codec that copies files unchanged.

    Used for testing the pipeline without real codec implementations.
    """

    name: ClassVar[str] = "passthrough"
    supported_bitrates: ClassVar[tuple[float, ...]] = (0.0,)
    supported_sample_rates: ClassVar[tuple[int, ...]] = (8000, 16000, 32000, 48000)

    def __init__(self, config: CodecConfig | None = None) -> None:
        super().__init__(config)

    def encode(self, input_path: Path, bitrate: float, output_path: Path | None = None) -> Path:
        """'Encode' by copying the input file.

        Args:
            input_path: Path to the input WAV file.
            bitrate: Ignored for passthrough.
            output_path: Optional output path.

        Returns:
            Path to the 'encoded' file (actually a copy).
        """
        if not input_path.is_file():
            raise AudioFormatError(str(input_path), "File not found")

        if output_path is None:
            output_path = self._config.temp_dir / f"{input_path.stem}_encoded.wav"

        output_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(input_path, output_path)
        return output_path

    def decode(self, encoded_path: Path, output_path: Path | None = None) -> Path:
        """'Decode' by copying the encoded file.

        Args:
            encoded_path: Path to the encoded file.
            output_path: Optional output path.

        Returns:
            Path to the 'decoded' file (actually a copy).
        """
        if not encoded_path.is_file():
            raise AudioFormatError(str(encoded_path), "File not found")

        if output_path is None:
            output_path = self._config.temp_dir / f"{encoded_path.stem}_decoded.wav"

        output_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(encoded_path, output_path)
        return output_path

    @override
    def _encoder_path(self) -> Path:
        """Passthrough doesn't need executables."""
        return Path("/bin/true")

    @override
    def _decoder_path(self) -> Path:
        """Passthrough doesn't need executables."""
        return Path("/bin/true")

    @property
    @override
    def is_installed(self) -> bool:
        """Passthrough is always 'installed'."""
        return True
