"""Tests for _download module."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.providers._download import download_file


class TestDownloadFile:
    def test_rejects_http_url(self, tmp_path: Path) -> None:
        with pytest.raises(BuildError, match="HTTPS"):
            download_file("http://example.com/file.zip", tmp_path / "out.zip")

    @patch("audio_codecs_suite.setup.providers._download._download_niquests")
    def test_niquests_primary(self, mock_niquests: MagicMock, tmp_path: Path) -> None:
        download_file("https://example.com/file.zip", tmp_path / "out.zip")
        mock_niquests.assert_called_once()

    @patch("audio_codecs_suite.setup.providers._download._download_curl")
    @patch("audio_codecs_suite.setup.providers._download._download_niquests")
    def test_curl_fallback_on_niquests_failure(
        self, mock_niquests: MagicMock, mock_curl: MagicMock, tmp_path: Path
    ) -> None:
        mock_niquests.side_effect = BuildError("download", "niquests failed")
        download_file("https://example.com/file.zip", tmp_path / "out.zip")
        mock_curl.assert_called_once()

    @patch("audio_codecs_suite.setup.providers._download.niquests")
    def test_niquests_success(self, mock_niquests_mod: MagicMock, tmp_path: Path) -> None:
        mock_resp = MagicMock()
        mock_resp.raise_for_status.return_value = None
        mock_resp.content = b"test data"
        mock_session = MagicMock()
        mock_session.get.return_value = mock_resp
        mock_niquests_mod.Session.return_value = mock_session

        dest = tmp_path / "out.zip"
        download_file("https://example.com/file.zip", dest)
        assert dest.read_bytes() == b"test data"

    @patch("audio_codecs_suite.setup.providers._download.niquests")
    def test_niquests_http_error(self, mock_niquests_mod: MagicMock, tmp_path: Path) -> None:
        mock_session = MagicMock()
        mock_session.get.side_effect = Exception("connection refused")
        mock_niquests_mod.Session.return_value = mock_session

        # Should fall back to curl
        with patch("audio_codecs_suite.setup.providers._download._download_curl"):
            download_file("https://example.com/file.zip", tmp_path / "out.zip")

    @patch("audio_codecs_suite.setup.providers._download.shutil")
    def test_curl_no_curl_installed(self, mock_shutil: MagicMock, tmp_path: Path) -> None:
        mock_shutil.which.return_value = None
        with (
            patch(
                "audio_codecs_suite.setup.providers._download._download_niquests",
                side_effect=BuildError("download", "fail"),
            ),
            pytest.raises(BuildError, match="no downloader"),
        ):
            download_file("https://example.com/file.zip", tmp_path / "out.zip")

    @patch("audio_codecs_suite.setup.providers._download.shutil")
    def test_curl_success(self, mock_shutil: MagicMock, tmp_path: Path) -> None:
        mock_shutil.which.return_value = "/usr/bin/curl"
        dest = tmp_path / "out.zip"

        with (
            patch(
                "audio_codecs_suite.setup.providers._download._download_niquests",
                side_effect=BuildError("download", "fail"),
            ),
            patch("audio_codecs_suite.setup.providers._download.subprocess") as mock_subprocess,
        ):
            mock_result = MagicMock()
            mock_result.returncode = 0
            mock_subprocess.run.return_value = mock_result

            # Need dest to exist for the final check
            dest.write_bytes(b"")

            download_file("https://example.com/file.zip", dest)

    @patch("audio_codecs_suite.setup.providers._download.shutil")
    def test_curl_nonzero_exit(self, mock_shutil: MagicMock, tmp_path: Path) -> None:
        mock_shutil.which.return_value = "/usr/bin/curl"

        with (
            patch(
                "audio_codecs_suite.setup.providers._download._download_niquests",
                side_effect=BuildError("download", "fail"),
            ),
            patch("audio_codecs_suite.setup.providers._download.subprocess") as mock_subprocess,
        ):
            mock_result = MagicMock()
            mock_result.returncode = 1
            mock_result.stderr = "error"
            mock_subprocess.run.return_value = mock_result

            with pytest.raises(BuildError, match="curl failed"):
                download_file("https://example.com/file.zip", tmp_path / "out.zip")
