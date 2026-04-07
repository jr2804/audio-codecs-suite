"""Core codec protocol definition."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import ClassVar

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.options import (
    AMRDecodeOptions,
    AMREncodeOptions,
    AMRWBDecodeOptions,
    AMRWBEncodeOptions,
    EVSDecodeOptions,
    EVSEncodeOptions,
    G722DecodeOptions,
    G722EncodeOptions,
    LC3PlusDecodeOptions,
    LC3PlusEncodeOptions,
)

# Type alias: per-codec option types are frozen dataclasses
EncodeOptions = (
    AMREncodeOptions
    | AMRWBEncodeOptions
    | EVSEncodeOptions
    | G722EncodeOptions
    | LC3PlusEncodeOptions
)

DecodeOptions = (
    AMRDecodeOptions
    | AMRWBDecodeOptions
    | EVSDecodeOptions
    | G722DecodeOptions
    | LC3PlusDecodeOptions
)


class CodecProtocol(ABC):
    """Abstract base class defining the interface for all codec wrappers.

    Every codec implementation must provide encode and decode methods that
    wrap the SDO reference implementation executables via subprocess calls.

    Attributes:
        name: Unique identifier for the codec (e.g. 'amr').
        supported_bitrates: Tuple of valid bitrates in kbps.
        supported_sample_rates: Tuple of valid sample rates in Hz.
        EncodeOptions: The composed option type for encoding.
        DecodeOptions: The composed option type for decoding.
    """

    name: ClassVar[str]
    supported_bitrates: ClassVar[tuple[float, ...]]
    supported_sample_rates: ClassVar[tuple[int, ...]]
    EncodeOptions: ClassVar[type]
    DecodeOptions: ClassVar[type]

    def __init__(self, config: CodecConfig | None = None) -> None:
        self._config = config or CodecConfig()

    @property
    def config(self) -> CodecConfig:
        """Return the codec configuration."""
        return self._config

    @property
    def is_installed(self) -> bool:
        """Check if the codec's reference implementation is installed.

        Returns:
            True if both encoder and decoder executables are found.
        """
        return self._encoder_path().is_file() and self._decoder_path().is_file()

    @abstractmethod
    def encode(
        self,
        input_path: Path,
        opts: EncodeOptions,
        output_path: Path | None = None,
    ) -> Path:
        """Encode an audio file using the codec's reference encoder.

        Args:
            input_path: Path to the input audio file.
            opts: Encode options (bitrate, DTX, bandwidth, etc.).
            output_path: Optional output path. If None, uses temp dir.

        Returns:
            Path to the encoded output file.

        Raises:
            CodecNotInstalledError: If the encoder is not installed.
            AudioFormatError: If the input format is invalid.
            CodecError: If encoding fails.
        """

    @abstractmethod
    def decode(
        self,
        encoded_path: Path,
        output_path: Path | None = None,
        *,
        opts: DecodeOptions | None = None,
    ) -> Path:
        """Decode an encoded file back to WAV.

        Args:
            encoded_path: Path to the encoded file.
            output_path: Optional output path. If None, uses temp dir.
            opts: Decode options. If None, uses codec defaults.

        Returns:
            Path to the decoded WAV file.

        Raises:
            CodecNotInstalledError: If the decoder is not installed.
            CodecError: If decoding fails.
        """

    @abstractmethod
    def _encoder_path(self) -> Path:
        """Return the path to the encoder executable."""

    @abstractmethod
    def _decoder_path(self) -> Path:
        """Return the path to the decoder executable."""

    def validate_bitrate(self, bitrate: float) -> None:
        """Validate that the bitrate is supported by this codec.

        Args:
            bitrate: Bitrate in kbps.

        Raises:
            ValueError: If the bitrate is not supported.
        """
        if bitrate not in self.supported_bitrates:
            supported = ", ".join(f"{b}" for b in self.supported_bitrates)
            msg = (
                f"Unsupported bitrate {bitrate} for codec '{self.name}'. "
                f"Supported bitrates: {supported}"
            )
            raise ValueError(msg)

    def validate_sample_rate(self, sample_rate: int) -> None:
        """Validate that the sample rate is supported by this codec.

        Args:
            sample_rate: Sample rate in Hz.

        Raises:
            ValueError: If the sample rate is not supported.
        """
        if sample_rate not in self.supported_sample_rates:
            supported = ", ".join(f"{sr}" for sr in self.supported_sample_rates)
            msg = (
                f"Unsupported sample rate {sample_rate} for codec '{self.name}'. "
                f"Supported rates: {supported}"
            )
            raise ValueError(msg)
