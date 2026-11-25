"""Tests for configuration module."""

from __future__ import annotations

from pathlib import Path

from audio_codecs_suite.config import CodecConfig


class TestCodecConfig:
    """Tests for CodecConfig."""

    def test_default_cache_dir(self) -> None:
        config = CodecConfig()
        assert config.cache_dir is not None
        assert config.cache_dir.name == "audio-codecs-suite"
        assert ".cache" in str(config.cache_dir)

    def test_custom_cache_dir(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "custom")
        assert config.cache_dir == tmp_dir / "custom"

    def test_ensure_dirs(self, tmp_dir: Path) -> None:
        config = CodecConfig(
            cache_dir=tmp_dir / "cache",
            temp_dir=tmp_dir / "cache" / "tmp",
        )
        config.ensure_dirs()
        assert config.cache_dir is not None
        assert config.temp_dir is not None
        assert config.cache_dir.is_dir()
        assert config.temp_dir.is_dir()

    def test_post_init_resolves_defaults(self) -> None:
        config = CodecConfig()
        assert config.cache_dir is not None
        assert config.temp_dir is not None
        assert config.temp_dir == config.cache_dir / "tmp"

    def test_keep_temp_default(self) -> None:
        config = CodecConfig()
        assert config.keep_temp is False
