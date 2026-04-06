"""Custom exceptions for Audio Codecs Suite."""

from __future__ import annotations


class CodecError(Exception):
    """Base exception for all codec-related errors."""


class CodecNotInstalledError(CodecError):
    """Raised when a codec's reference implementation is not installed.

    Attributes:
        codec_name: Name of the codec that is not installed.
    """

    def __init__(self, codec_name: str) -> None:
        self.codec_name = codec_name
        super().__init__(
            f"Codec '{codec_name}' is not installed. "
            f"Run 'audio-codecs setup {codec_name}' to install it."
        )


class AudioFormatError(CodecError):
    """Raised when audio input is in an unsupported format.

    Attributes:
        path: Path to the problematic audio file.
        detail: Optional detail about the format issue.
    """

    def __init__(self, path: str, detail: str = "") -> None:
        self.path = path
        self.detail = detail
        msg = f"Unsupported audio format: {path}"
        if detail:
            msg += f" ({detail})"
        super().__init__(msg)


class BuildError(CodecError):
    """Raised when building a codec's reference implementation fails.

    Attributes:
        codec_name: Name of the codec that failed to build.
        detail: Optional detail about the build failure.
    """

    def __init__(self, codec_name: str, detail: str = "") -> None:
        self.codec_name = codec_name
        self.detail = detail
        msg = f"Failed to build codec '{codec_name}'"
        if detail:
            msg += f": {detail}"
        super().__init__(msg)
