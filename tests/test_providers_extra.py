"""Tests for codec2, opus, sbc, lc3, lc3plus, g722, and itu setup providers."""

from __future__ import annotations

import contextlib
from pathlib import Path
from unittest.mock import MagicMock, patch

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.setup.manager import SetupProvider
from audio_codecs_suite.setup.providers import (
    Codec2Provider,
    G718Provider,
    G722Provider,
    G729Provider,
    LC3PlusProvider,
    LC3Provider,
    OpusProvider,
    SBCProvider,
)

from .helpers import plat_bin


class TestCodec2Provider:
    def test_properties(self, tmp_dir: Path) -> None:
        p = _make_provider(Codec2Provider, tmp_dir)
        assert p.codec_name == "codec2"
        assert p.encoder_name == "c2enc"
        assert p.decoder_name == "c2dec"
        assert "cmake" in p.required_tools

    @patch("audio_codecs_suite.setup.providers._git.run_build_command")
    def test_download(self, mock_run: MagicMock, tmp_dir: Path) -> None:
        p = _make_provider(Codec2Provider, tmp_dir)
        source_dir = p.download()
        assert source_dir == p.build_dir / "src"
        mock_run.assert_called_once()
        assert "git" in mock_run.call_args[0][0]

    @patch("audio_codecs_suite.setup.providers._git.run_build_command")
    def test_download_cached(self, mock_run: MagicMock, tmp_dir: Path) -> None:
        p = _make_provider(Codec2Provider, tmp_dir)
        (p.build_dir / "src").mkdir(parents=True)
        source_dir = p.download()
        mock_run.assert_not_called()
        assert source_dir == p.build_dir / "src"

    @patch("audio_codecs_suite.setup.providers.codec2.detect_compiler", return_value="gcc")
    @patch("audio_codecs_suite.setup.providers.codec2.run_build_command")
    def test_build(self, mock_run: MagicMock, mock_cc: MagicMock, tmp_dir: Path) -> None:
        p = _make_provider(Codec2Provider, tmp_dir)
        source_dir = p.build_dir / "src"
        source_dir.mkdir(parents=True)
        build_src = source_dir / "build" / "src"
        build_src.mkdir(parents=True)
        (build_src / plat_bin("c2enc")).write_text("#!/bin/sh")
        (build_src / plat_bin("c2dec")).write_text("#!/bin/sh")

        result = p.build(source_dir)
        assert result == p._bin_dir
        assert mock_run.call_count == 2

    @patch("audio_codecs_suite.setup.providers.codec2.detect_compiler", return_value="gcc")
    @patch("audio_codecs_suite.setup.providers.codec2.run_build_command")
    def test_build_copies_shared_lib(self, mock_run: MagicMock, mock_cc: MagicMock, tmp_dir: Path) -> None:
        """When codec2 builds a shared lib, it must be copied to bin/.

        On Windows this is libcodec2.dll; on Linux it's libcodec2.so.
        Without this, c2enc/c2dec raise STATUS_DLL_NOT_FOUND (0xC0000135)
        at runtime.
        """
        p = _make_provider(Codec2Provider, tmp_dir)
        source_dir = p.build_dir / "src"
        source_dir.mkdir(parents=True)
        build_src = source_dir / "build" / "src"
        build_src.mkdir(parents=True)
        (build_src / plat_bin("c2enc")).write_text("#!/bin/sh")
        (build_src / plat_bin("c2dec")).write_text("#!/bin/sh")
        # Place a fake libcodec2 in the build tree
        lib_ext = ".dll" if __import__("sys").platform == "win32" else ".so"
        (source_dir / "build" / f"libcodec2{lib_ext}").write_bytes(b"fake-shared-lib")

        p.build(source_dir)

        assert (p._bin_dir / f"libcodec2{lib_ext}").is_file()

    @patch("audio_codecs_suite.setup.providers.codec2.detect_compiler", return_value="gcc")
    @patch("audio_codecs_suite.setup.providers.codec2.run_build_command")
    def test_build_skips_static_lib_only(self, mock_run: MagicMock, mock_cc: MagicMock, tmp_dir: Path) -> None:
        """libcodec2.a (static) must not be copied to bin/ (it's linked in)."""
        p = _make_provider(Codec2Provider, tmp_dir)
        source_dir = p.build_dir / "src"
        source_dir.mkdir(parents=True)
        build_src = source_dir / "build" / "src"
        build_src.mkdir(parents=True)
        (build_src / plat_bin("c2enc")).write_text("#!/bin/sh")
        (build_src / plat_bin("c2dec")).write_text("#!/bin/sh")
        (source_dir / "build" / "libcodec2.a").write_bytes(b"fake-static-lib")

        p.build(source_dir)

        # Static lib stays in build/, never reaches bin/
        assert not (p._bin_dir / "libcodec2.a").exists()

    def test_license_text(self, tmp_dir: Path) -> None:
        p = _make_provider(Codec2Provider, tmp_dir)
        assert "LGPL" in p.license_text()


class TestOpusProvider:
    def test_properties(self, tmp_dir: Path) -> None:
        p = _make_provider(OpusProvider, tmp_dir)
        assert p.codec_name == "opus"
        assert "opusenc" in p.encoder_name

    @patch("audio_codecs_suite.setup.providers.opus.download_file")
    @patch("audio_codecs_suite.setup.providers.opus.shutil.which", return_value=None)
    def test_download(self, mock_which: MagicMock, mock_dl: MagicMock, tmp_dir: Path) -> None:
        p = _make_provider(OpusProvider, tmp_dir)
        # download() uses tarfile internally — will fail without real archive
        with contextlib.suppress(Exception):
            p.download()
        assert mock_dl.called

    @patch("audio_codecs_suite.setup.providers.opus.run_build_command")
    def test_download_cached(self, mock_run: MagicMock, tmp_dir: Path) -> None:
        p = _make_provider(OpusProvider, tmp_dir)
        (p.build_dir / "src").mkdir(parents=True)
        p.download()
        mock_run.assert_not_called()

    def test_license_text(self, tmp_dir: Path) -> None:
        p = _make_provider(OpusProvider, tmp_dir)
        text = p.license_text()
        assert "Opus" in text or "BSD" in text or "libopus" in text


class TestSBCProvider:
    def test_properties(self, tmp_dir: Path) -> None:
        p = _make_provider(SBCProvider, tmp_dir)
        assert p.codec_name == "sbc"

    @patch("audio_codecs_suite.setup.providers._git.run_build_command")
    def test_download(self, mock_run: MagicMock, tmp_dir: Path) -> None:
        p = _make_provider(SBCProvider, tmp_dir)
        p.download()
        assert mock_run.call_count == 2
        assert "git" in mock_run.call_args_list[0][0][0]

    def test_license_text(self, tmp_dir: Path) -> None:
        p = _make_provider(SBCProvider, tmp_dir)
        text = p.license_text()
        assert len(text) > 0


class TestLC3Provider:
    def test_properties(self, tmp_dir: Path) -> None:
        p = _make_provider(LC3Provider, tmp_dir)
        assert p.codec_name == "lc3"

    @patch("audio_codecs_suite.setup.providers._git.run_build_command")
    def test_download(self, mock_run: MagicMock, tmp_dir: Path) -> None:
        p = _make_provider(LC3Provider, tmp_dir)
        p.download()
        mock_run.assert_called_once()

    def test_license_text(self, tmp_dir: Path) -> None:
        p = _make_provider(LC3Provider, tmp_dir)
        text = p.license_text()
        assert len(text) > 0


class TestLC3PlusProvider:
    def test_properties(self, tmp_dir: Path) -> None:
        p = _make_provider(LC3PlusProvider, tmp_dir)
        assert p.codec_name == "lc3plus"

    @patch("audio_codecs_suite.setup.providers._git.run_build_command")
    def test_download(self, mock_run: MagicMock, tmp_dir: Path) -> None:
        p = _make_provider(LC3PlusProvider, tmp_dir)
        p.download()
        mock_run.assert_called_once()

    def test_license_text(self, tmp_dir: Path) -> None:
        p = _make_provider(LC3PlusProvider, tmp_dir)
        text = p.license_text()
        assert len(text) > 0


class TestG722Provider:
    def test_properties(self, tmp_dir: Path) -> None:
        p = _make_provider(G722Provider, tmp_dir)
        assert p.codec_name == "g722"

    @patch("audio_codecs_suite.setup.providers._git.run_build_command")
    def test_download(self, mock_run: MagicMock, tmp_dir: Path) -> None:
        p = _make_provider(G722Provider, tmp_dir)
        p.download()
        mock_run.assert_called_once()

    def test_license_text(self, tmp_dir: Path) -> None:
        p = _make_provider(G722Provider, tmp_dir)
        text = p.license_text()
        assert len(text) > 0


class TestG729Provider:
    def test_properties(self, tmp_dir: Path) -> None:
        p = _make_provider(G729Provider, tmp_dir)
        assert p.codec_name == "g729"

    def test_license_text(self, tmp_dir: Path) -> None:
        p = _make_provider(G729Provider, tmp_dir)
        text = p.license_text()
        assert len(text) > 0


class TestG718Provider:
    """Tests for G.718 setup() prebuilt/source-build branching.

    The prebuilt Part 1 binaries in the ITU archive are Cygwin-built
    and need cygwin1.dll at runtime.  On a MinGW-only system we must
    skip them and build Part 3 from source instead.
    """

    def test_properties(self, tmp_dir: Path) -> None:
        p = _make_provider(G718Provider, tmp_dir)
        assert p.codec_name == "g718"
        assert p.encoder_name == "vbr_enc"
        assert p.decoder_name == "vbr_dec"

    def test_license_text(self, tmp_dir: Path) -> None:
        p = _make_provider(G718Provider, tmp_dir)
        text = p.license_text()
        assert "G.718" in text

    @patch("audio_codecs_suite.setup.providers.g718.platform.system", return_value="Windows")
    @patch("audio_codecs_suite.setup.providers.g718.has_mingw_toolchain", return_value=True)
    @patch("audio_codecs_suite.setup.providers.g718.G718Provider._try_prebuilt_part1")
    @patch("audio_codecs_suite.setup.providers.g718.G718Provider.download")
    @patch("audio_codecs_suite.setup.providers.g718.G718Provider.build", return_value=Path("/fake/bin"))
    @patch("audio_codecs_suite.setup.providers.g718.G718Provider.is_available", return_value=True)
    @patch("audio_codecs_suite.setup.providers.g718.G718Provider.is_installed", return_value=False)
    def test_windows_with_mingw_skips_prebuilt(
        self,
        mock_installed: MagicMock,
        mock_avail: MagicMock,
        mock_build: MagicMock,
        mock_dl: MagicMock,
        mock_prebuilt: MagicMock,
        mock_mingw: MagicMock,
        mock_sys: MagicMock,
        tmp_dir: Path,
    ) -> None:
        p = _make_provider(G718Provider, tmp_dir)
        p.setup()
        # Prebuilt must not be consulted when MinGW is present
        mock_prebuilt.assert_not_called()
        # Source build must run
        mock_build.assert_called_once()

    @patch("audio_codecs_suite.setup.providers.g718.platform.system", return_value="Windows")
    @patch("audio_codecs_suite.setup.providers.g718.has_mingw_toolchain", return_value=False)
    @patch("audio_codecs_suite.setup.providers.g718.G718Provider._try_prebuilt_part1", return_value=Path("/fake/bin"))
    @patch("audio_codecs_suite.setup.providers.g718.G718Provider.download")
    @patch("audio_codecs_suite.setup.providers.g718.G718Provider.is_installed", return_value=False)
    def test_windows_without_mingw_uses_prebuilt(
        self,
        mock_installed: MagicMock,
        mock_dl: MagicMock,
        mock_prebuilt: MagicMock,
        mock_mingw: MagicMock,
        mock_sys: MagicMock,
        tmp_dir: Path,
    ) -> None:
        p = _make_provider(G718Provider, tmp_dir)
        p.setup()
        # Prebuilt must be tried on bare Windows
        mock_prebuilt.assert_called_once()

    @patch("audio_codecs_suite.setup.providers.g718.platform.system", return_value="Linux")
    @patch("audio_codecs_suite.setup.providers.g718.G718Provider._try_prebuilt_part1")
    @patch("audio_codecs_suite.setup.providers.g718.G718Provider.download")
    @patch("audio_codecs_suite.setup.providers.g718.G718Provider.build", return_value=Path("/fake/bin"))
    @patch("audio_codecs_suite.setup.providers.g718.G718Provider.is_available", return_value=True)
    @patch("audio_codecs_suite.setup.providers.g718.G718Provider.is_installed", return_value=False)
    def test_linux_never_uses_prebuilt(
        self,
        mock_installed: MagicMock,
        mock_avail: MagicMock,
        mock_build: MagicMock,
        mock_dl: MagicMock,
        mock_prebuilt: MagicMock,
        mock_sys: MagicMock,
        tmp_dir: Path,
    ) -> None:
        p = _make_provider(G718Provider, tmp_dir)
        p.setup()
        # On non-Windows, prebuilt is never tried
        mock_prebuilt.assert_not_called()
        mock_build.assert_called_once()


def _make_provider(cls: type[SetupProvider], tmp_dir: Path) -> SetupProvider:
    return cls(config=CodecConfig(cache_dir=tmp_dir / "cache"))
