"""Tests for the CLI commands."""

from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from audio_codecs_suite.cli.app import app
from audio_codecs_suite.io.audio import generate_test_wav

runner = CliRunner()


class TestVersion:
    """Tests for the --version flag."""

    def test_version_flag(self) -> None:
        result = runner.invoke(app, ["--version"])
        assert result.exit_code == 0
        assert result.output.strip()  # Should print something

    def test_no_args_shows_help(self) -> None:
        result = runner.invoke(app, [])
        # Typer returns 2 when no args and no_args_is_help=False with callback
        assert result.exit_code in (0, 2)


class TestListCodecs:
    """Tests for the 'list' command."""

    def test_list_codecs(self) -> None:
        result = runner.invoke(app, ["list"])
        assert result.exit_code == 0
        assert "passthrough" in result.output
        assert "amr" in result.output

    def test_list_shows_installed_status(self) -> None:
        result = runner.invoke(app, ["list"])
        assert "✓" in result.output or "✗" in result.output


class TestSetupCommand:
    """Tests for the 'setup' command."""

    def test_setup_no_args(self) -> None:
        result = runner.invoke(app, ["setup"])
        assert result.exit_code == 1

    def test_setup_show_licenses(self) -> None:
        result = runner.invoke(app, ["setup", "amr", "--show-licenses"])
        assert result.exit_code == 0
        assert "3GPP" in result.output

    def test_setup_unknown_codec(self) -> None:
        result = runner.invoke(app, ["setup", "nonexistent"])
        assert result.exit_code == 1


def test_status_command() -> None:
    """Test the 'status' command."""
    result = runner.invoke(app, ["status"])
    assert result.exit_code == 0
    assert "Installed" in result.output or "installed" in result.output.lower()


class TestEvaluateCommand:
    """Tests for the 'evaluate' command."""

    def test_evaluate_passthrough(self, tmp_dir: Path) -> None:
        wav = tmp_dir / "test.wav"
        generate_test_wav(wav, duration=0.1, sample_rate=8000)
        out_dir = tmp_dir / "output"

        result = runner.invoke(
            app,
            [
                "evaluate",
                str(wav),
                "passthrough",
                "--bitrate",
                "0.0",
                "--output-dir",
                str(out_dir),
            ],
        )
        assert result.exit_code == 0
        assert "Encoded" in result.output or "Decoded" in result.output

    def test_evaluate_nonexistent_input(self) -> None:
        result = runner.invoke(
            app,
            [
                "evaluate",
                "/nonexistent/file.wav",
                "passthrough",
                "--bitrate",
                "0.0",
            ],
        )
        assert result.exit_code != 0

    def test_evaluate_batch(self, tmp_dir: Path) -> None:
        input_dir = tmp_dir / "input"
        input_dir.mkdir()
        generate_test_wav(input_dir / "a.wav", duration=0.1, sample_rate=8000)
        generate_test_wav(input_dir / "b.wav", duration=0.1, sample_rate=8000)
        out_dir = tmp_dir / "output"

        result = runner.invoke(
            app,
            [
                "evaluate",
                str(input_dir),
                "passthrough",
                "--bitrate",
                "0.0",
                "--output-dir",
                str(out_dir),
            ],
        )
        assert result.exit_code == 0
        assert "Processed 2 files" in result.output


class TestDoctorCommand:
    """Tests for the 'doctor' command."""

    def test_doctor_runs(self) -> None:
        result = runner.invoke(app, ["doctor"])
        # Exit code is 0 (env complete) or 1 (missing tools) — both are valid
        assert result.exit_code in (0, 1)
        assert "Build tools" in result.output
        assert "Codecs" in result.output

    def test_doctor_mentions_codecs(self) -> None:
        result = runner.invoke(app, ["doctor"])
        assert "amr" in result.output
        assert "opus" in result.output
