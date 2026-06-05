"""Tests for the setup download and build process with mocking."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path
from unittest.mock import patch

import pytest

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupManager
from audio_codecs_suite.setup.providers import AMRProvider, AMRWBProvider, EVSProvider

from .conftest import PLAT_DIR, plat_bin


class TestAMRProviderDownload:
    """Tests for AMR download logic."""

    def test_download_success(self, tmp_dir: Path) -> None:
        """Test download with mocked download_file and valid zip."""
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        provider = AMRProvider(config=config)

        # Create a fake zip with the expected structure
        inner_buf = io.BytesIO()
        with zipfile.ZipFile(inner_buf, "w") as inner_zf:
            inner_zf.writestr("c-code/encoder.c", "int main() {}")
            inner_zf.writestr("c-code/makefile.gcc", "all:")
        inner_buf.seek(0)

        outer_buf = io.BytesIO()
        with zipfile.ZipFile(outer_buf, "w") as outer_zf:
            outer_zf.writestr("26104-i00_ANSI_C_source_code.zip", inner_buf.read())
        outer_buf.seek(0)

        with patch("audio_codecs_suite.setup.providers.amr.download_file") as mock_dl:

            def fake_download(url: str, dest: Path) -> None:
                dest.write_bytes(outer_buf.getvalue())

            mock_dl.side_effect = fake_download
            source_dir = provider.download()

        assert source_dir.is_dir()
        assert (source_dir / "encoder.c").is_file()

    def test_download_missing_inner_zip(self, tmp_dir: Path) -> None:
        """Test download when the inner ANSI-C zip is missing."""
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        provider = AMRProvider(config=config)

        outer_buf = io.BytesIO()
        with zipfile.ZipFile(outer_buf, "w") as zf:
            zf.writestr("readme.txt", "no source code here")
        outer_buf.seek(0)

        with patch("audio_codecs_suite.setup.providers.amr.download_file") as mock_dl:

            def fake_download(url: str, dest: Path) -> None:
                dest.write_bytes(outer_buf.getvalue())

            mock_dl.side_effect = fake_download

            with pytest.raises(BuildError, match="ANSI C source zip not found"):
                provider.download()


class TestAMRProviderBuild:
    """Tests for AMR build logic."""

    def test_build_success(self, tmp_dir: Path) -> None:
        """Test build with mocked make."""
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        provider = AMRProvider(config=config)

        # Create fake source dir with makefile
        source_dir = tmp_dir / "src" / "c-code"
        source_dir.mkdir(parents=True)
        (source_dir / "makefile.gcc").write_text("all:")
        (source_dir / plat_bin("encoder")).write_text("#!/bin/sh")
        (source_dir / plat_bin("decoder")).write_text("#!/bin/sh")

        with patch("audio_codecs_suite.setup.providers.amr.run_build_command"):
            bin_dir = provider.build(source_dir)

        assert bin_dir.is_dir()
        assert (bin_dir / plat_bin("encoder")).is_file()
        assert (bin_dir / plat_bin("decoder")).is_file()

    def test_build_missing_makefile(self, tmp_dir: Path) -> None:
        """Test build when makefile.gcc is missing."""
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        provider = AMRProvider(config=config)

        source_dir = tmp_dir / "empty_src"
        source_dir.mkdir()

        with pytest.raises(BuildError, match="makefile.gcc not found"):
            provider.build(source_dir)

    def test_build_missing_executables(self, tmp_dir: Path) -> None:
        """Test build when make succeeds but executables aren't created."""
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        provider = AMRProvider(config=config)

        source_dir = tmp_dir / "src" / "c-code"
        source_dir.mkdir(parents=True)
        (source_dir / "makefile.gcc").write_text("all:")

        with patch("audio_codecs_suite.setup.providers.amr.run_build_command"), pytest.raises(BuildError, match="Built executable 'encoder' not found"):
            provider.build(source_dir)


class TestAMRWBProviderDownload:
    """Tests for AMR-WB download logic."""

    def test_download_success(self, tmp_dir: Path) -> None:
        """Test download with mocked download_file and valid zip."""
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        provider = AMRWBProvider(config=config)

        inner_buf = io.BytesIO()
        with zipfile.ZipFile(inner_buf, "w") as inner_zf:
            inner_zf.writestr("some-dir/c-code/encoder.c", "int main() {}")
            inner_zf.writestr("some-dir/c-code/makefile.gcc", "all:")
        inner_buf.seek(0)

        outer_buf = io.BytesIO()
        with zipfile.ZipFile(outer_buf, "w") as outer_zf:
            outer_zf.writestr("26204-i00_ANSI-C_source_code.zip", inner_buf.read())
        outer_buf.seek(0)

        with patch("audio_codecs_suite.setup.providers.amr_wb.download_file") as mock_dl:

            def fake_download(url: str, dest: Path) -> None:
                dest.write_bytes(outer_buf.getvalue())

            mock_dl.side_effect = fake_download
            source_dir = provider.download()

        assert source_dir.is_dir()
        assert (source_dir / "encoder.c").is_file()

    def test_download_missing_inner_zip(self, tmp_dir: Path) -> None:
        """Test download when the inner ANSI-C zip is missing."""
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        provider = AMRWBProvider(config=config)

        outer_buf = io.BytesIO()
        with zipfile.ZipFile(outer_buf, "w") as zf:
            zf.writestr("readme.txt", "no source code here")
        outer_buf.seek(0)

        with patch("audio_codecs_suite.setup.providers.amr_wb.download_file") as mock_dl:

            def fake_download(url: str, dest: Path) -> None:
                dest.write_bytes(outer_buf.getvalue())

            mock_dl.side_effect = fake_download

            with pytest.raises(BuildError, match="ANSI C source zip not found"):
                provider.download()


class TestAMRWBProviderBuild:
    """Tests for AMR-WB build logic."""

    def test_build_success(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        provider = AMRWBProvider(config=config)

        source_dir = tmp_dir / "src" / "c-code"
        source_dir.mkdir(parents=True)
        (source_dir / "makefile.gcc").write_text("all:")
        (source_dir / plat_bin("encoder")).write_text("#!/bin/sh")
        (source_dir / plat_bin("decoder")).write_text("#!/bin/sh")

        with patch("audio_codecs_suite.setup.providers.amr_wb.run_build_command"):
            bin_dir = provider.build(source_dir)

        assert bin_dir.is_dir()
        assert (bin_dir / plat_bin("encoder")).is_file()
        assert (bin_dir / plat_bin("decoder")).is_file()

    def test_build_missing_makefile(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        provider = AMRWBProvider(config=config)

        source_dir = tmp_dir / "empty_src"
        source_dir.mkdir()

        with pytest.raises(BuildError, match="makefile.gcc not found"):
            provider.build(source_dir)

    def test_build_missing_executables(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        provider = AMRWBProvider(config=config)

        source_dir = tmp_dir / "src" / "c-code"
        source_dir.mkdir(parents=True)
        (source_dir / "makefile.gcc").write_text("all:")

        with patch("audio_codecs_suite.setup.providers.amr_wb.run_build_command"), pytest.raises(BuildError, match="Built executable 'encoder' not found"):
            provider.build(source_dir)


class TestEVSProviderDownload:
    """Tests for EVS download logic."""

    def test_download_success(self, tmp_dir: Path) -> None:
        """Test download with mocked download_file and valid zip."""
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        provider = EVSProvider(config=config)

        inner_buf = io.BytesIO()
        with zipfile.ZipFile(inner_buf, "w") as inner_zf:
            inner_zf.writestr("c-code/Makefile", "all:")
            inner_zf.writestr("c-code/lib_enc/encoder.c", "int main() {}")
            inner_zf.writestr("c-code/lib_dec/decoder.c", "int main() {}")
        inner_buf.seek(0)

        outer_buf = io.BytesIO()
        with zipfile.ZipFile(outer_buf, "w") as outer_zf:
            outer_zf.writestr("26443-i00_ANSI-C_source_code.zip", inner_buf.read())
        outer_buf.seek(0)

        with patch("audio_codecs_suite.setup.providers.evs.download_file") as mock_dl:

            def fake_download(url: str, dest: Path) -> None:
                dest.write_bytes(outer_buf.getvalue())

            mock_dl.side_effect = fake_download
            source_dir = provider.download()

        assert source_dir.is_dir()
        assert (source_dir / "Makefile").is_file()
        assert (source_dir / "lib_enc" / "encoder.c").is_file()

    def test_download_missing_inner_zip(self, tmp_dir: Path) -> None:
        """Test download when the inner ANSI-C zip is missing."""
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        provider = EVSProvider(config=config)

        outer_buf = io.BytesIO()
        with zipfile.ZipFile(outer_buf, "w") as zf:
            zf.writestr("readme.txt", "no source code here")
        outer_buf.seek(0)

        with patch("audio_codecs_suite.setup.providers.evs.download_file") as mock_dl:

            def fake_download(url: str, dest: Path) -> None:
                dest.write_bytes(outer_buf.getvalue())

            mock_dl.side_effect = fake_download

            with pytest.raises(BuildError, match="ANSI C source zip not found"):
                provider.download()


class TestEVSProviderBuild:
    """Tests for EVS build logic."""

    def test_build_success(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        provider = EVSProvider(config=config)

        source_dir = tmp_dir / "src" / "c-code"
        source_dir.mkdir(parents=True)
        (source_dir / "Makefile").write_text("all:")
        (source_dir / plat_bin("EVS_cod")).write_text("#!/bin/sh")
        (source_dir / plat_bin("EVS_dec")).write_text("#!/bin/sh")

        with patch("audio_codecs_suite.setup.providers.evs.run_build_command"):
            bin_dir = provider.build(source_dir)

        assert bin_dir.is_dir()
        assert (bin_dir / plat_bin("EVS_cod")).is_file()
        assert (bin_dir / plat_bin("EVS_dec")).is_file()

    def test_build_missing_makefile(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        provider = EVSProvider(config=config)

        source_dir = tmp_dir / "empty_src"
        source_dir.mkdir()

        with pytest.raises(BuildError, match="Makefile not found"):
            provider.build(source_dir)

    def test_build_missing_executables(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        provider = EVSProvider(config=config)

        source_dir = tmp_dir / "src" / "c-code"
        source_dir.mkdir(parents=True)
        (source_dir / "Makefile").write_text("all:")

        with patch("audio_codecs_suite.setup.providers.evs.run_build_command"), pytest.raises(BuildError, match="Built executable 'EVS_cod' not found"):
            provider.build(source_dir)


class TestSetupManagerSetupAll:
    """Tests for the SetupManager with mocked providers."""

    def test_setup_codec_full_mock(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        manager = SetupManager(config=config)

        source_dir = tmp_dir / "src"
        source_dir.mkdir()
        bin_dir = tmp_dir / f"cache/amr-nb/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("encoder")).write_text("fake")
        (bin_dir / plat_bin("decoder")).write_text("fake")

        with patch.object(AMRProvider, "download", return_value=source_dir), patch.object(AMRProvider, "build", return_value=bin_dir):
            result = manager.setup_codec("amr")

        assert result == bin_dir

    def test_setup_codec_download_failure(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        manager = SetupManager(config=config)

        with (
            patch.object(AMRProvider, "is_installed", return_value=False),
            patch.object(AMRProvider, "is_available", return_value=True),
            patch.object(AMRProvider, "download", side_effect=RuntimeError("network error")),
            pytest.raises(BuildError, match="Download failed"),
        ):
            manager.setup_codec("amr")

    def test_setup_codec_build_failure(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        manager = SetupManager(config=config)

        source_dir = tmp_dir / "src"
        source_dir.mkdir()

        with (
            patch.object(AMRProvider, "is_installed", return_value=False),
            patch.object(AMRProvider, "is_available", return_value=True),
            patch.object(AMRProvider, "download", return_value=source_dir),
            patch.object(AMRProvider, "build", side_effect=RuntimeError("gcc crashed")),
            pytest.raises(BuildError, match="Build failed"),
        ):
            manager.setup_codec("amr")
