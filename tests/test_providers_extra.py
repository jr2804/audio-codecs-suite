"""Tests for codec2, opus, sbc, lc3, lc3plus, g722, and itu setup providers."""

from __future__ import annotations

import contextlib
from pathlib import Path
from unittest.mock import MagicMock, patch

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.setup.manager import SetupProvider
from audio_codecs_suite.setup.providers import (
    Codec2Provider,
    G722Provider,
    G729Provider,
    LC3PlusProvider,
    LC3Provider,
    OpusProvider,
    SBCProvider,
)

from .conftest import plat_bin


def _make_provider(cls: type[SetupProvider], tmp_dir: Path) -> SetupProvider:
    return cls(config=CodecConfig(cache_dir=tmp_dir / "cache"))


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
