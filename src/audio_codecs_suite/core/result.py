"""Codec result data class."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class CodecResult:
    """Immutable result of a codec encode/decode pipeline run.

    Attributes:
        input_path: Original input WAV file.
        encoded_path: Path to the encoded (compressed) file.
        decoded_path: Path to the decoded (reconstructed) WAV file.
        codec_name: Name of the codec used (e.g. 'amr-nb').
        bitrate: Bitrate used for encoding in kbps.
        sample_rate: Sample rate of the original input in Hz.
        metadata: Additional metadata about the processing run.
    """

    input_path: Path
    encoded_path: Path
    decoded_path: Path
    codec_name: str
    bitrate: float
    sample_rate: int
    metadata: dict[str, Any] = field(default_factory=dict)
