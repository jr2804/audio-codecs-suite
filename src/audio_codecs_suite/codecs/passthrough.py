"""Trivial passthrough codec for testing the pipeline.

This codec copies input to output without any actual encoding/decoding.
It exists solely to validate the core architecture (registry, pipeline, I/O)
without requiring any real codec reference implementations.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.codec import ChannelRange, CodecProtocol
from audio_codecs_suite.core.options import BitrateOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.exceptions import AudioFormatError


@dataclass(frozen=True)
class PassthroughEncodeOptions(BitrateOptions):
    """Passthrough encode options — bitrate is ignored."""


@dataclass(frozen=True)
class PassthroughDecodeOptions:
    """Passthrough decode options — no configurable parameters."""


@registry.register
class PassthroughCodec(CodecProtocol):
    """A trivial codec that copies files unchanged.

    Used for testing the pipeline without real codec implementations.
    """

    name: ClassVar[str] = "passthrough"
    supported_bitrates: ClassVar[tuple[float, ...]] = (0.0,)
    supported_sample_rates: ClassVar[tuple[int, ...]] = (8000, 16000, 32000, 48000)
    EncodeOptions = PassthroughEncodeOptions
    DecodeOptions = PassthroughDecodeOptions

    channels: ClassVar[ChannelRange] = ChannelRange(1, 999)
    default_extension: ClassVar[str] = ".wav"

    def __init__(self, config: CodecConfig | None = None) -> None:
        super().__init__(config)

    @override
    def encode(
        self,
        input_file: Path,
        opts: EncodeOptions,
        output_file: Path | None = None,
    ) -> Path:
        """'Encode' by copying the input file."""
        if not input_file.is_file():
            raise AudioFormatError(str(input_file), "File not found")

        if output_file is None:
            output_file = self._config.temp_dir / f"{input_file.stem}_encoded.wav"

        output_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(input_file, output_file)
        return output_file

    @override
    def decode(
        self,
        encoded_file: Path,
        output_file: Path | None = None,
        *,
        opts: DecodeOptions | None = None,
    ) -> Path:
        """'Decode' by copying the encoded file."""
        if not encoded_file.is_file():
            raise AudioFormatError(str(encoded_file), "File not found")

        if output_file is None:
            output_file = self._config.temp_dir / f"{encoded_file.stem}_decoded.wav"

        output_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(encoded_file, output_file)
        return output_file

    @property
    @override
    def is_installed(self) -> bool:
        """Passthrough is always 'installed'."""
        return True

    @override
    def _encoder_file(self) -> Path:
        """Passthrough doesn't need executables."""
        return Path("/bin/true")

    @override
    def _decoder_file(self) -> Path:
        """Passthrough doesn't need executables."""
        return Path("/bin/true")
