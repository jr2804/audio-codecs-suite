"""Tests for exceptions module."""

from __future__ import annotations

from audio_codecs_suite.exceptions import (
    AudioFormatError,
    BuildError,
    CodecError,
    CodecNotInstalledError,
)


class TestExceptions:
    """Tests for custom exceptions."""

    def test_codec_error_hierarchy(self) -> None:
        assert issubclass(CodecNotInstalledError, CodecError)
        assert issubclass(AudioFormatError, CodecError)
        assert issubclass(BuildError, CodecError)

    def test_codec_not_installed_error(self) -> None:
        exc = CodecNotInstalledError("amr-nb")
        assert exc.codec_name == "amr-nb"
        assert "amr-nb" in str(exc)
        assert "setup" in str(exc)

    def test_audio_format_error(self) -> None:
        exc = AudioFormatError("/path/to/file.wav", "wrong sample rate")
        assert exc.path == "/path/to/file.wav"
        assert exc.detail == "wrong sample rate"
        assert "/path/to/file.wav" in str(exc)
        assert "wrong sample rate" in str(exc)

    def test_audio_format_error_no_detail(self) -> None:
        exc = AudioFormatError("/path/to/file.wav")
        assert exc.detail == ""
        assert "/path/to/file.wav" in str(exc)

    def test_build_error(self) -> None:
        exc = BuildError("evs", "cmake failed")
        assert exc.codec_name == "evs"
        assert exc.detail == "cmake failed"
        assert "evs" in str(exc)
        assert "cmake failed" in str(exc)
