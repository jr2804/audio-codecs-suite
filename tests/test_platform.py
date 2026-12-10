"""Tests for the platform detection module."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from audio_codecs_suite.setup.platform import (
    PlatformInfo,
    detect_build_tools,
    detect_compiler,
    detect_platform,
    has_compiler,
    has_make,
    has_mingw_toolchain,
    make_command,
)


class TestPlatformInfo:
    """Tests for PlatformInfo named tuple."""

    def test_dir_name(self) -> None:
        info = PlatformInfo(os="linux", arch="x86_64")
        assert info.dir_name == "linux-x86_64"

    def test_dir_name_macos_arm(self) -> None:
        info = PlatformInfo(os="macos", arch="arm64")
        assert info.dir_name == "macos-arm64"

    def test_dir_name_windows(self) -> None:
        info = PlatformInfo(os="windows", arch="x86_64")
        assert info.dir_name == "windows-x86_64"

    def test_fields(self) -> None:
        info = PlatformInfo(os="linux", arch="aarch64")
        assert info.os == "linux"
        assert info.arch == "aarch64"


class TestDetectPlatform:
    """Tests for detect_platform()."""

    def test_linux_x86_64(self) -> None:
        with patch("audio_codecs_suite.setup.platform.sys") as mock_sys, patch("audio_codecs_suite.setup.platform.platform") as mock_platform:
            mock_sys.platform = "linux"
            mock_platform.machine.return_value = "x86_64"
            info = detect_platform()
            assert info == PlatformInfo(os="linux", arch="x86_64")

    def test_macos_arm64(self) -> None:
        with patch("audio_codecs_suite.setup.platform.sys") as mock_sys, patch("audio_codecs_suite.setup.platform.platform") as mock_platform:
            mock_sys.platform = "darwin"
            mock_platform.machine.return_value = "arm64"
            info = detect_platform()
            assert info == PlatformInfo(os="macos", arch="arm64")

    def test_windows_amd64(self) -> None:
        with patch("audio_codecs_suite.setup.platform.sys") as mock_sys, patch("audio_codecs_suite.setup.platform.platform") as mock_platform:
            mock_sys.platform = "win32"
            mock_platform.machine.return_value = "AMD64"
            info = detect_platform()
            assert info == PlatformInfo(os="windows", arch="x86_64")

    def test_linux_aarch64(self) -> None:
        with patch("audio_codecs_suite.setup.platform.sys") as mock_sys, patch("audio_codecs_suite.setup.platform.platform") as mock_platform:
            mock_sys.platform = "linux"
            mock_platform.machine.return_value = "aarch64"
            info = detect_platform()
            assert info == PlatformInfo(os="linux", arch="arm64")

    def test_current_platform(self) -> None:
        """Test on actual platform — should return valid PlatformInfo."""
        info = detect_platform()
        assert info.os in ("linux", "macos", "windows")
        assert info.arch in ("x86_64", "arm64", "aarch64")
        assert "-" in info.dir_name


class TestDetectCompiler:
    """Tests for detect_compiler()."""

    @pytest.mark.skipif(
        not has_compiler(),
        reason="requires a C compiler on PATH; install build tools or run `audio-codecs doctor`",
    )
    def test_finds_gcc(self) -> None:
        """A host C compiler should be detectable when available."""
        result = detect_compiler()
        assert result in ("gcc", "clang", "msvc")

    def test_no_compiler(self) -> None:
        with patch("audio_codecs_suite.setup.platform.shutil") as mock_shutil:
            mock_shutil.which.return_value = None
            assert has_compiler() is False
            assert detect_compiler() == "gcc"  # falls back to "gcc"

    def test_prefers_gcc_over_clang(self) -> None:
        with patch("audio_codecs_suite.setup.platform.shutil") as mock_shutil:
            mock_shutil.which.side_effect = lambda name: name == "gcc" or None
            assert detect_compiler() == "gcc"

    def test_clang_fallback(self) -> None:
        with patch("audio_codecs_suite.setup.platform.shutil") as mock_shutil:

            def fake_which(name: str) -> str | None:
                if name == "clang":
                    return "/usr/bin/clang"
                return None

            mock_shutil.which.side_effect = fake_which
            assert detect_compiler() == "clang"

    def test_msvc_on_windows(self) -> None:
        with patch("audio_codecs_suite.setup.platform.shutil") as mock_shutil:

            def fake_which(name: str) -> str | None:
                if name == "cl.exe":
                    return r"C:\MSVC\cl.exe"
                return None

            mock_shutil.which.side_effect = fake_which
            assert detect_compiler() == "msvc"


class TestDetectBuildTools:
    """Tests for detect_build_tools()."""

    @pytest.mark.skipif(
        not has_make(),
        reason="requires make on PATH; install build tools or run `audio-codecs doctor`",
    )
    def test_finds_make(self) -> None:
        """A host make should be detectable when available."""
        tools = detect_build_tools()
        assert "make" in tools

    def test_no_tools(self) -> None:
        with patch("audio_codecs_suite.setup.platform.shutil") as mock_shutil:
            mock_shutil.which.return_value = None
            assert detect_build_tools() == []

    def test_only_valid_tools(self) -> None:
        """Return value should only contain valid tool names."""
        tools = detect_build_tools()
        valid = {"make", "cmake", "nmake", "g++", "gcc"}
        assert all(t in valid for t in tools)


class TestHasMingwToolchain:
    """Tests for has_mingw_toolchain()."""

    def test_false_on_non_windows(self) -> None:
        with patch("audio_codecs_suite.setup.platform.sys") as mock_sys:
            mock_sys.platform = "linux"
            assert has_mingw_toolchain() is False

    def test_false_when_gcc_missing(self) -> None:
        with patch("audio_codecs_suite.setup.platform.sys") as mock_sys, patch("audio_codecs_suite.setup.platform.shutil") as mock_shutil:
            mock_sys.platform = "win32"
            mock_shutil.which.return_value = None
            assert has_mingw_toolchain() is False

    def test_false_when_make_missing(self) -> None:
        with patch("audio_codecs_suite.setup.platform.sys") as mock_sys, patch("audio_codecs_suite.setup.platform.shutil") as mock_shutil:
            mock_sys.platform = "win32"

            def fake_which(name: str) -> str | None:
                return r"C:\msys64\mingw64\bin\gcc.exe" if name == "gcc" else None

            mock_shutil.which.side_effect = fake_which
            assert has_mingw_toolchain() is False

    def test_true_with_make(self) -> None:
        with patch("audio_codecs_suite.setup.platform.sys") as mock_sys, patch("audio_codecs_suite.setup.platform.shutil") as mock_shutil:
            mock_sys.platform = "win32"

            def fake_which(name: str) -> str | None:
                if name in ("gcc", "make"):
                    return f"/usr/bin/{name}"
                return None

            mock_shutil.which.side_effect = fake_which
            assert has_mingw_toolchain() is True

    def test_true_with_mingw32_make(self) -> None:
        with patch("audio_codecs_suite.setup.platform.sys") as mock_sys, patch("audio_codecs_suite.setup.platform.shutil") as mock_shutil:
            mock_sys.platform = "win32"

            def fake_which(name: str) -> str | None:
                if name == "gcc":
                    return r"C:\msys64\mingw64\bin\gcc.exe"
                if name == "mingw32-make":
                    return r"C:\msys64\mingw64\bin\mingw32-make.exe"
                return None

            mock_shutil.which.side_effect = fake_which
            assert has_mingw_toolchain() is True


class TestHasMake:
    """Tests for has_make()."""

    def test_true_when_make_on_path(self) -> None:
        with patch("audio_codecs_suite.setup.platform.shutil") as mock_shutil:
            mock_shutil.which.side_effect = lambda name: "/usr/bin/make" if name == "make" else None
            assert has_make() is True

    def test_true_when_mingw32_make_on_path(self) -> None:
        with patch("audio_codecs_suite.setup.platform.shutil") as mock_shutil:
            mock_shutil.which.side_effect = lambda name: r"C:\msys64\mingw64\bin\mingw32-make.exe" if name == "mingw32-make" else None
            assert has_make() is True

    def test_false_when_neither_on_path(self) -> None:
        with patch("audio_codecs_suite.setup.platform.shutil") as mock_shutil:
            mock_shutil.which.return_value = None
            assert has_make() is False

    def test_prefers_make_over_mingw32_make(self) -> None:
        with patch("audio_codecs_suite.setup.platform.shutil") as mock_shutil:
            mock_shutil.which.side_effect = lambda name: f"/usr/bin/{name}"
            # Both are on PATH — has_make() should still return True
            assert has_make() is True


class TestMakeCommand:
    """Tests for make_command()."""

    def test_returns_make_when_available(self) -> None:
        with patch("audio_codecs_suite.setup.platform.shutil") as mock_shutil:
            mock_shutil.which.side_effect = lambda name: "/usr/bin/make" if name == "make" else None
            assert make_command() == ["make"]

    def test_falls_back_to_mingw32_make_on_windows(self) -> None:
        with (
            patch("audio_codecs_suite.setup.platform.sys") as mock_sys,
            patch("audio_codecs_suite.setup.platform.shutil") as mock_shutil,
        ):
            mock_sys.platform = "win32"
            mock_shutil.which.side_effect = lambda name: r"C:\msys64\mingw64\bin\mingw32-make.exe" if name == "mingw32-make" else None
            assert make_command() == ["mingw32-make"]

    def test_default_to_make_on_linux(self) -> None:
        with (
            patch("audio_codecs_suite.setup.platform.sys") as mock_sys,
            patch("audio_codecs_suite.setup.platform.shutil") as mock_shutil,
        ):
            mock_sys.platform = "linux"
            mock_shutil.which.return_value = None
            # On Linux with no make, falls back to ["make"] as a best-effort default
            assert make_command() == ["make"]
