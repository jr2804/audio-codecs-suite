"""Tests for configuration module."""

from __future__ import annotations

from pathlib import Path

from audio_codecs_suite.config import CodecConfig


class TestCodecConfig:
    """Tests for CodecConfig."""

    def test_default_cache_dir(self) -> None:
        config = CodecConfig()
        assert config.cache_dir.name == "audio-codecs-suite"
        assert ".cache" in str(config.cache_dir)

    def test_custom_cache_dir(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "custom")
        assert config.cache_dir == tmp_path / "custom"

    def test_ensure_dirs(self, tmp_path: Path) -> None:
        config = CodecConfig(
            cache_dir=tmp_path / "cache",
            temp_dir=tmp_path / "cache" / "tmp",
        )
        config.ensure_dirs()
        assert config.cache_dir.is_dir()
        assert config.temp_dir.is_dir()

    def test_frozen(self) -> None:
        config = CodecConfig()
        # Should not be able to set attributes
        import pytest

        with pytest.raises(AttributeError):
            config.cache_dir = Path("/other")  # type: ignore[misc]

    def test_keep_temp_default(self) -> None:
        config = CodecConfig()
        assert config.keep_temp is False
