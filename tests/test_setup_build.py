"""Tests for the setup download and build process with mocking."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupManager
from audio_codecs_suite.setup.providers import AMRNBProvider, AMRWBProvider, EVSProvider

_PLAT_DIR = "linux-x86_64"


class TestAMRNBProviderDownload:
    """Tests for AMR-NB download logic."""

    def test_download_success(self, tmp_path: Path) -> None:
        """Test download with mocked curl and valid zip."""
        import io
        import zipfile

        config = CodecConfig(cache_dir=tmp_path / "cache")
        provider = AMRNBProvider(config=config)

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

        outer_zip_path = tmp_path / "outer.zip"
        outer_zip_path.write_bytes(outer_buf.read())

        with patch("audio_codecs_suite.setup.providers.run_build_command") as mock_run:
            def fake_build(cmd: list[str], **kwargs: object) -> None:
                import shutil
                shutil.copy(outer_zip_path, cmd[cmd.index("-o") + 1])

            mock_run.side_effect = fake_build
            source_dir = provider.download()

        assert source_dir.is_dir()
        assert (source_dir / "encoder.c").is_file()

    def test_download_missing_inner_zip(self, tmp_path: Path) -> None:
        """Test download when the inner ANSI-C zip is missing."""
        import io
        import zipfile

        config = CodecConfig(cache_dir=tmp_path / "cache")
        provider = AMRNBProvider(config=config)

        outer_buf = io.BytesIO()
        with zipfile.ZipFile(outer_buf, "w") as zf:
            zf.writestr("readme.txt", "no source code here")
        outer_buf.seek(0)
        outer_zip_path = tmp_path / "outer.zip"
        outer_zip_path.write_bytes(outer_buf.read())

        with patch("audio_codecs_suite.setup.providers.run_build_command") as mock_run:
            def fake_build(cmd: list[str], **kwargs: object) -> None:
                import shutil
                shutil.copy(outer_zip_path, cmd[cmd.index("-o") + 1])
            mock_run.side_effect = fake_build

            with pytest.raises(BuildError, match="ANSI C source zip not found"):
                provider.download()


class TestAMRNBProviderBuild:
    """Tests for AMR-NB build logic."""

    def test_build_success(self, tmp_path: Path) -> None:
        """Test build with mocked make."""
        config = CodecConfig(cache_dir=tmp_path / "cache")
        provider = AMRNBProvider(config=config)

        # Create fake source dir with makefile
        source_dir = tmp_path / "src" / "c-code"
        source_dir.mkdir(parents=True)
        (source_dir / "makefile.gcc").write_text("all:")
        (source_dir / "encoder").write_text("#!/bin/sh")
        (source_dir / "decoder").write_text("#!/bin/sh")

        with patch("audio_codecs_suite.setup.providers.run_build_command"):
            bin_dir = provider.build(source_dir)

        assert bin_dir.is_dir()
        assert (bin_dir / "encoder").is_file()
        assert (bin_dir / "decoder").is_file()

    def test_build_missing_makefile(self, tmp_path: Path) -> None:
        """Test build when makefile.gcc is missing."""
        config = CodecConfig(cache_dir=tmp_path / "cache")
        provider = AMRNBProvider(config=config)

        source_dir = tmp_path / "empty_src"
        source_dir.mkdir()

        with pytest.raises(BuildError, match="makefile.gcc not found"):
            provider.build(source_dir)

    def test_build_missing_executables(self, tmp_path: Path) -> None:
        """Test build when make succeeds but executables aren't created."""
        config = CodecConfig(cache_dir=tmp_path / "cache")
        provider = AMRNBProvider(config=config)

        source_dir = tmp_path / "src" / "c-code"
        source_dir.mkdir(parents=True)
        (source_dir / "makefile.gcc").write_text("all:")

        with patch("audio_codecs_suite.setup.providers.run_build_command"), \
             pytest.raises(BuildError, match="Built executable 'encoder' not found"):
            provider.build(source_dir)


class TestAMRWBProviderDownload:
    """Tests for AMR-WB download logic."""

    def test_download_success(self, tmp_path: Path) -> None:
        """Test download with mocked curl and valid zip."""
        import io
        import zipfile

        config = CodecConfig(cache_dir=tmp_path / "cache")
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

        outer_zip_path = tmp_path / "outer.zip"
        outer_zip_path.write_bytes(outer_buf.read())

        with patch("audio_codecs_suite.setup.providers.run_build_command") as mock_run:
            def fake_build(cmd: list[str], **kwargs: object) -> None:
                import shutil
                shutil.copy(outer_zip_path, cmd[cmd.index("-o") + 1])
            mock_run.side_effect = fake_build
            source_dir = provider.download()

        assert source_dir.is_dir()
        assert (source_dir / "encoder.c").is_file()

    def test_download_missing_inner_zip(self, tmp_path: Path) -> None:
        """Test download when the inner ANSI-C zip is missing."""
        import io
        import zipfile

        config = CodecConfig(cache_dir=tmp_path / "cache")
        provider = AMRWBProvider(config=config)

        outer_buf = io.BytesIO()
        with zipfile.ZipFile(outer_buf, "w") as zf:
            zf.writestr("readme.txt", "no source code here")
        outer_buf.seek(0)
        outer_zip_path = tmp_path / "outer.zip"
        outer_zip_path.write_bytes(outer_buf.read())

        with patch("audio_codecs_suite.setup.providers.run_build_command") as mock_run:
            def fake_build(cmd: list[str], **kwargs: object) -> None:
                import shutil
                shutil.copy(outer_zip_path, cmd[cmd.index("-o") + 1])
            mock_run.side_effect = fake_build

            with pytest.raises(BuildError, match="ANSI C source zip not found"):
                provider.download()


class TestAMRWBProviderBuild:
    """Tests for AMR-WB build logic."""

    def test_build_success(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "cache")
        provider = AMRWBProvider(config=config)

        source_dir = tmp_path / "src" / "c-code"
        source_dir.mkdir(parents=True)
        (source_dir / "makefile.gcc").write_text("all:")
        (source_dir / "encoder").write_text("#!/bin/sh")
        (source_dir / "decoder").write_text("#!/bin/sh")

        with patch("audio_codecs_suite.setup.providers.run_build_command"):
            bin_dir = provider.build(source_dir)

        assert bin_dir.is_dir()
        assert (bin_dir / "encoder").is_file()
        assert (bin_dir / "decoder").is_file()

    def test_build_missing_makefile(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "cache")
        provider = AMRWBProvider(config=config)

        source_dir = tmp_path / "empty_src"
        source_dir.mkdir()

        with pytest.raises(BuildError, match="makefile.gcc not found"):
            provider.build(source_dir)

    def test_build_missing_executables(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "cache")
        provider = AMRWBProvider(config=config)

        source_dir = tmp_path / "src" / "c-code"
        source_dir.mkdir(parents=True)
        (source_dir / "makefile.gcc").write_text("all:")

        with patch("audio_codecs_suite.setup.providers.run_build_command"), \
             pytest.raises(BuildError, match="Built executable 'encoder' not found"):
            provider.build(source_dir)


class TestEVSProviderDownload:
    """Tests for EVS download logic."""

    def test_download_success(self, tmp_path: Path) -> None:
        import io
        import zipfile

        config = CodecConfig(cache_dir=tmp_path / "cache")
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

        outer_zip_path = tmp_path / "outer.zip"
        outer_zip_path.write_bytes(outer_buf.read())

        with patch("audio_codecs_suite.setup.providers.run_build_command") as mock_run:
            def fake_build(cmd: list[str], **kwargs: object) -> None:
                import shutil
                shutil.copy(outer_zip_path, cmd[cmd.index("-o") + 1])
            mock_run.side_effect = fake_build
            source_dir = provider.download()

        assert source_dir.is_dir()
        assert (source_dir / "Makefile").is_file()
        assert (source_dir / "lib_enc" / "encoder.c").is_file()

    def test_download_missing_inner_zip(self, tmp_path: Path) -> None:
        import io
        import zipfile

        config = CodecConfig(cache_dir=tmp_path / "cache")
        provider = EVSProvider(config=config)

        outer_buf = io.BytesIO()
        with zipfile.ZipFile(outer_buf, "w") as zf:
            zf.writestr("readme.txt", "no source code here")
        outer_buf.seek(0)
        outer_zip_path = tmp_path / "outer.zip"
        outer_zip_path.write_bytes(outer_buf.read())

        with patch("audio_codecs_suite.setup.providers.run_build_command") as mock_run:
            def fake_build(cmd: list[str], **kwargs: object) -> None:
                import shutil
                shutil.copy(outer_zip_path, cmd[cmd.index("-o") + 1])
            mock_run.side_effect = fake_build

            with pytest.raises(BuildError, match="ANSI C source zip not found"):
                provider.download()


class TestEVSProviderBuild:
    """Tests for EVS build logic."""

    def test_build_success(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "cache")
        provider = EVSProvider(config=config)

        source_dir = tmp_path / "src" / "c-code"
        source_dir.mkdir(parents=True)
        (source_dir / "Makefile").write_text("all:")
        (source_dir / "EVS_cod").write_text("#!/bin/sh")
        (source_dir / "EVS_dec").write_text("#!/bin/sh")

        with patch("audio_codecs_suite.setup.providers.run_build_command"):
            bin_dir = provider.build(source_dir)

        assert bin_dir.is_dir()
        assert (bin_dir / "EVS_cod").is_file()
        assert (bin_dir / "EVS_dec").is_file()

    def test_build_missing_makefile(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "cache")
        provider = EVSProvider(config=config)

        source_dir = tmp_path / "empty_src"
        source_dir.mkdir()

        with pytest.raises(BuildError, match="Makefile not found"):
            provider.build(source_dir)

    def test_build_missing_executables(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "cache")
        provider = EVSProvider(config=config)

        source_dir = tmp_path / "src" / "c-code"
        source_dir.mkdir(parents=True)
        (source_dir / "Makefile").write_text("all:")

        with patch("audio_codecs_suite.setup.providers.run_build_command"), \
             pytest.raises(BuildError, match="Built executable 'EVS_cod' not found"):
            provider.build(source_dir)


class TestSetupManagerSetupAll:
    """Tests for the SetupManager with mocked providers."""

    def test_setup_codec_full_mock(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "cache")
        manager = SetupManager(config=config)

        source_dir = tmp_path / "src"
        source_dir.mkdir()
        bin_dir = tmp_path / f"cache/amr-nb/{_PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "encoder").write_text("fake")
        (bin_dir / "decoder").write_text("fake")

        with patch.object(AMRNBProvider, "download", return_value=source_dir), \
             patch.object(AMRNBProvider, "build", return_value=bin_dir):
            result = manager.setup_codec("amr-nb")

        assert result == bin_dir

    def test_setup_codec_download_failure(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "cache")
        manager = SetupManager(config=config)

        with patch.object(AMRNBProvider, "is_installed", return_value=False), \
             patch.object(AMRNBProvider, "is_available", return_value=True), \
             patch.object(AMRNBProvider, "download", side_effect=RuntimeError("network error")), \
             pytest.raises(BuildError, match="Download failed"):
            manager.setup_codec("amr-nb")

    def test_setup_codec_build_failure(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "cache")
        manager = SetupManager(config=config)

        source_dir = tmp_path / "src"
        source_dir.mkdir()

        with patch.object(AMRNBProvider, "is_installed", return_value=False), \
             patch.object(AMRNBProvider, "is_available", return_value=True), \
             patch.object(AMRNBProvider, "download", return_value=source_dir), \
             patch.object(AMRNBProvider, "build", side_effect=RuntimeError("gcc crashed")), \
             pytest.raises(BuildError, match="Build failed"):
            manager.setup_codec("amr-nb")
