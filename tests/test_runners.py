"""Tests for the subprocess runner helpers."""

from __future__ import annotations

from pathlib import Path

import pytest

from audio_codecs_suite.core.runners import run_build_command, run_codec_command
from audio_codecs_suite.exceptions import BuildError, CodecError


class TestRunCodecCommand:
    """Tests for run_codec_command."""

    def test_successful_command(self) -> None:
        """A command that exits 0 should not raise."""
        run_codec_command(
            ["true"],
            operation="testing",
            codec_name="test-codec",
        )

    def test_failed_command(self) -> None:
        """A command that exits non-zero should raise CodecError."""
        with pytest.raises(CodecError, match="testing failed"):
            run_codec_command(
                ["false"],
                operation="testing",
                codec_name="test-codec",
            )

    def test_timeout(self) -> None:
        """A command that times out should raise CodecError."""
        with pytest.raises(CodecError, match="timed out"):
            run_codec_command(
                ["sleep", "10"],
                operation="testing",
                codec_name="test-codec",
                timeout=1,
            )

    def test_cwd_parameter(self, tmp_path: Path) -> None:
        """The cwd parameter should be passed to subprocess."""
        run_codec_command(
            ["ls"],
            operation="listing",
            codec_name="test-codec",
            cwd=tmp_path,
        )

    def test_error_includes_stderr(self) -> None:
        """Error message should include stderr from the command."""
        with pytest.raises(CodecError, match="custom error message"):
            run_codec_command(
                ["bash", "-c", "echo 'custom error message' >&2; exit 1"],
                operation="testing",
                codec_name="test-codec",
            )


class TestRunBuildCommand:
    """Tests for run_build_command."""

    def test_successful_build(self) -> None:
        """A build command that exits 0 should not raise."""
        run_build_command(
            ["true"],
            codec_name="test-codec",
        )

    def test_failed_build(self) -> None:
        """A build command that fails should raise BuildError."""
        with pytest.raises(BuildError, match="Build failed"):
            run_build_command(
                ["false"],
                codec_name="test-codec",
            )

    def test_build_timeout(self) -> None:
        """A build that times out should raise BuildError."""
        with pytest.raises(BuildError, match="Build timed out"):
            run_build_command(
                ["sleep", "10"],
                codec_name="test-codec",
                timeout=1,
            )

    def test_build_cwd(self, tmp_path: Path) -> None:
        """The cwd parameter should be passed to subprocess."""
        run_build_command(
            ["ls"],
            codec_name="test-codec",
            cwd=tmp_path,
        )
