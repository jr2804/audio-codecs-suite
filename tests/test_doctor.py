"""Tests for the doctor pre-flight check."""

from __future__ import annotations

from unittest.mock import patch

from audio_codecs_suite.setup.doctor import (
    CodecStatus,
    DoctorReport,
    ToolCheck,
    _check_codec_status,
    _check_tool,
    run_doctor,
)
from audio_codecs_suite.setup.manager import SetupManager


class TestCheckTool:
    """Tests for _check_tool()."""

    def test_finds_existing_tool(self) -> None:
        with patch("audio_codecs_suite.setup.doctor.shutil.which") as mock_which:
            mock_which.return_value = "/usr/bin/make"
            result = _check_tool("make")
        assert result.name == "make"
        assert result.available is True
        assert result.path == "/usr/bin/make"

    def test_missing_tool(self) -> None:
        with patch("audio_codecs_suite.setup.doctor.shutil.which") as mock_which:
            mock_which.return_value = None
            result = _check_tool("missing")
        assert result.name == "missing"
        assert result.available is False
        assert result.path is None

    def test_windows_mingw32_make_fallback(self) -> None:
        with (
            patch("audio_codecs_suite.setup.doctor.shutil.which") as mock_which,
            patch(
                "audio_codecs_suite.setup.doctor.sys.platform",
                "win32",
            ),
        ):
            mock_which.side_effect = lambda n: "/mingw32-make" if n == "mingw32-make" else None
            result = _check_tool("make")
        assert result.available is True
        assert result.path == "/mingw32-make"


class TestCheckCodecStatus:
    """Tests for _check_codec_status()."""

    def test_installed_codec(self) -> None:
        manager = SetupManager()
        with (
            patch.object(manager, "is_codec_installed", return_value=True),
            patch(
                "audio_codecs_suite.setup.doctor._providers",
                {"test_codec": object},
            ),
            patch(
                "audio_codecs_suite.setup.doctor.get_provider",
            ) as mock_get_provider,
            patch(
                "audio_codecs_suite.setup.doctor.detect_build_tools",
                return_value=["make", "gcc", "g++"],
            ),
            patch(
                "audio_codecs_suite.setup.doctor.detect_compiler",
                return_value="gcc",
            ),
        ):
            mock_provider = type("MockProvider", (), {"required_tools": frozenset(), "PREBUILT_URLS": {}})()
            mock_get_provider.return_value = mock_provider
            status = _check_codec_status(manager, "test_codec")
        assert status.codec_name == "test_codec"
        assert status.installed is True
        assert status.source_buildable is True
        assert status.missing_tools == []

    def test_missing_provider(self) -> None:
        manager = SetupManager()
        with patch("audio_codecs_suite.setup.doctor._providers", {}):
            status = _check_codec_status(manager, "unknown")
        assert status.source_buildable is False
        assert "not registered" in status.missing_tools[0]


class TestRunDoctor:
    """Tests for the run_doctor entry point."""

    def test_returns_report(self) -> None:
        report = run_doctor()
        assert isinstance(report, DoctorReport)
        assert report.platform in ("linux", "macos", "windows")
        assert isinstance(report.tools, list)
        assert all(isinstance(t, ToolCheck) for t in report.tools)
        assert isinstance(report.codecs, list)
        assert all(isinstance(c, CodecStatus) for c in report.codecs)

    def test_tools_inspect_canonical_set(self) -> None:
        report = run_doctor()
        tool_names = {t.name for t in report.tools}
        assert "make" in tool_names
        assert "gcc" in tool_names
        assert "cmake" in tool_names
        assert "git" in tool_names
        assert "pkg-config" in tool_names
