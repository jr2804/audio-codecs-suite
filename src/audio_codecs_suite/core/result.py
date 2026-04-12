"""Codec result data class."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class CodecResult:
    """Immutable result of a codec encode/decode pipeline run.

    Attributes:
        input_file: Original input WAV file.
        encoded_file: Path to the encoded (compressed) file.
        decoded_file: Path to the decoded (reconstructed) WAV file.
        codec_name: Name of the codec used (e.g. 'amr').
        bitrate: Bitrate used for encoding in kbps.
        sample_rate: Sample rate of the original input in Hz.
        metadata: Additional metadata about the processing run.
    """

    input_file: Path
    encoded_file: Path
    decoded_file: Path
    codec_name: str
    bitrate: float
    sample_rate: int
    metadata: dict[str, Any] = field(default_factory=dict)
