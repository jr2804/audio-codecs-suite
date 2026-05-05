"""Core codec protocol definition.

Defines the ``CodecProtocol`` ABC that all codec wrappers must implement,
plus shared types for channel constraints and metadata requirements.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import ClassVar

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.options import (
    AMRDecodeOptions,
    AMREncodeOptions,
    AMRWBDecodeOptions,
    AMRWBEncodeOptions,
    Codec2DecodeOptions,
    Codec2EncodeOptions,
    EVSDecodeOptions,
    EVSEncodeOptions,
    G718DecodeOptions,
    G718EncodeOptions,
    G719DecodeOptions,
    G719EncodeOptions,
    G722DecodeOptions,
    G722EncodeOptions,
    G723DecodeOptions,
    G723EncodeOptions,
    G726DecodeOptions,
    G726EncodeOptions,
    G729_1DecodeOptions,
    G729_1EncodeOptions,
    G729DecodeOptions,
    G729EncodeOptions,
    G7221DecodeOptions,
    G7221EncodeOptions,
    IMBEDecodeOptions,
    IMBEEncodeOptions,
    IVASDecodeOptions,
    IVASEncodeOptions,
    LC3DecodeOptions,
    LC3EncodeOptions,
    LC3PlusDecodeOptions,
    LC3PlusEncodeOptions,
    MP3DecodeOptions,
    MP3EncodeOptions,
    OpusDecodeOptions,
    OpusEncodeOptions,
    SBCDecodeOptions,
    SBCEncodeOptions,
)

# Type alias: per-codec option types are frozen dataclasses
EncodeOptions = (
    AMREncodeOptions
    | AMRWBEncodeOptions
    | Codec2EncodeOptions
    | EVSEncodeOptions
    | G718EncodeOptions
    | G719EncodeOptions
    | G722EncodeOptions
    | G7221EncodeOptions
    | G723EncodeOptions
    | G726EncodeOptions
    | G729EncodeOptions
    | G729_1EncodeOptions
    | IMBEEncodeOptions
    | IVASEncodeOptions
    | LC3EncodeOptions
    | LC3PlusEncodeOptions
    | MP3EncodeOptions
    | OpusEncodeOptions
    | SBCEncodeOptions
)

DecodeOptions = (
    AMRDecodeOptions
    | AMRWBDecodeOptions
    | Codec2DecodeOptions
    | EVSDecodeOptions
    | G718DecodeOptions
    | G719DecodeOptions
    | G722DecodeOptions
    | G7221DecodeOptions
    | G723DecodeOptions
    | G726DecodeOptions
    | G729DecodeOptions
    | G729_1DecodeOptions
    | IMBEDecodeOptions
    | IVASDecodeOptions
    | LC3DecodeOptions
    | LC3PlusDecodeOptions
    | MP3DecodeOptions
    | OpusDecodeOptions
    | SBCDecodeOptions
)


# ── Channel constraints ──────────────────────────────────────────────────


@dataclass(frozen=True)
class ChannelRange:
    """Describes the channel count constraints for a codec or format mode.

    Attributes:
        min: Minimum number of audio channels.
        max: Maximum number of audio channels.
    """

    min: int = 1
    max: int = 1

    def __contains__(self, count: int) -> bool:
        """Check if a channel count is within range."""
        return self.min <= count <= self.max

    def __repr__(self) -> str:
        if self.min == self.max:
            return f"ChannelRange({self.min})"
        return f"ChannelRange({self.min}–{self.max})"


# ── Metadata requirements ────────────────────────────────────────────────


class MetadataRequirement(Enum):
    """Whether a codec format mode requires or accepts metadata."""

    NONE = "none"
    """No metadata files involved."""

    OPTIONAL = "optional"
    """Metadata files enhance the encode/decode but are not required."""

    REQUIRED = "required"
    """Encode/decode cannot proceed without metadata files."""


# ── Format mode descriptor ───────────────────────────────────────────────


@dataclass(frozen=True)
class FormatMode:
    """Describes a single format mode that a codec supports.

    Many codecs have sub-modes beyond bitrate/sample rate. For example:
    - EVS has bandwidth modes (NB/WB/SWB/FB)
    - IVAS has 8 audio format families (mono, stereo, ISM, SBA, MASA, MC, …)
    - Opus has application modes (VOIP/AUDIO)
    - SBC has mSBC mode

    Attributes:
        name: Machine-readable mode identifier (e.g. ``"stereo"``).
        label: Human-readable label (e.g. ``"Stereo"``).
        channels: Channel constraint for this mode.
        metadata: Whether this mode requires/accepts metadata.
        bitrates: Supported bitrates for this mode in kbps.
            ``None`` means the codec's global ``supported_bitrates`` apply.
    """

    name: str
    label: str
    channels: ChannelRange = ChannelRange(1, 1)
    metadata: MetadataRequirement = MetadataRequirement.NONE
    bitrates: tuple[float, ...] | None = None


# ── Codec protocol ───────────────────────────────────────────────────────


class CodecProtocol(ABC):
    """Abstract base class defining the interface for all codec wrappers.

    Every codec implementation must provide encode and decode methods that
    wrap the SDO reference implementation executables via subprocess calls.

    Attributes:
        name: Unique identifier for the codec (e.g. 'amr').
        supported_bitrates: Tuple of valid bitrates in kbps.
        supported_sample_rates: Tuple of valid sample rates in Hz.
        channels: Default channel range for this codec.
        format_modes: Supported format/mode descriptors.
        EncodeOptions: The composed option type for encoding.
        DecodeOptions: The composed option type for decoding.
    """

    name: ClassVar[str]
    supported_bitrates: ClassVar[tuple[float, ...]]
    supported_sample_rates: ClassVar[tuple[int, ...]]
    default_bitrate: ClassVar[float | None] = None
    EncodeOptions: ClassVar[type]
    DecodeOptions: ClassVar[type]
    default_extension: ClassVar[str] = ""

    # ── Channel & mode capabilities (with defaults) ──────────────────────

    channels: ClassVar[ChannelRange] = ChannelRange(1, 1)
    """Overall channel range. Defaults to mono (1 channel)."""

    format_modes: ClassVar[tuple[FormatMode, ...]] = ()
    """Supported format modes. Empty means single mode (the codec default)."""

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
        return self._encoder_file().is_file() and self._decoder_file().is_file()

    # ── Channel range lookup ─────────────────────────────────────────────

    def get_channel_range(self, mode: str | None = None) -> ChannelRange:
        """Get the channel range for a specific format mode.

        Args:
            mode: Format mode name (e.g. ``"stereo"``, ``"ism"``).
                ``None`` returns the codec's default channel range.

        Returns:
            Channel range for the requested mode, or the codec default.
        """
        if mode is not None:
            for fmt in self.format_modes:
                if fmt.name == mode:
                    return fmt.channels
        return self.channels

    def get_format_mode(self, mode: str) -> FormatMode | None:
        """Look up a format mode by name.

        Args:
            mode: Format mode name.

        Returns:
            The matching ``FormatMode``, or ``None`` if not found.
        """
        for fmt in self.format_modes:
            if fmt.name == mode:
                return fmt
        return None

    def supports_channel_count(self, count: int, mode: str | None = None) -> bool:
        """Check if a channel count is supported.

        Args:
            count: Number of audio channels.
            mode: Optional format mode to check against.

        Returns:
            ``True`` if the channel count is valid for the given mode.
        """
        return count in self.get_channel_range(mode)

    # ── Abstract methods ─────────────────────────────────────────────────

    @abstractmethod
    def encode(
        self,
        input_file: Path,
        opts: EncodeOptions,
        output_file: Path | None = None,
    ) -> Path:
        """Encode an audio file using the codec's reference encoder.

        Args:
            input_file: Path to the input audio file.
            opts: Encode options (bitrate, DTX, bandwidth, etc.).
            output_file: Optional output file. If None, uses temp dir.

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
        encoded_file: Path,
        output_file: Path | None = None,
        *,
        opts: DecodeOptions | None = None,
    ) -> Path:
        """Decode an encoded file back to WAV.

        Args:
            encoded_file: Path to the encoded file.
            output_file: Optional output file. If None, uses temp dir.
            opts: Decode options. If None, uses codec defaults.

        Returns:
            Path to the decoded WAV file.

        Raises:
            CodecNotInstalledError: If the decoder is not installed.
            CodecError: If decoding fails.
        """

    # ── Validation helpers ───────────────────────────────────────────────

    def validate_bitrate(self, bitrate: float) -> None:
        """Validate that the bitrate is supported by this codec.

        Args:
            bitrate: Bitrate in kbps.

        Raises:
            ValueError: If the bitrate is not supported.
        """
        if bitrate not in self.supported_bitrates:
            supported = ", ".join(f"{b}" for b in self.supported_bitrates)
            msg = f"Unsupported bitrate {bitrate} for codec '{self.name}'. Supported bitrates: {supported}"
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
            msg = f"Unsupported sample rate {sample_rate} for codec '{self.name}'. Supported rates: {supported}"
            raise ValueError(msg)

    @abstractmethod
    def _encoder_file(self) -> Path:
        """Return the path to the encoder executable."""

    @abstractmethod
    def _decoder_file(self) -> Path:
        """Return the path to the decoder executable."""
