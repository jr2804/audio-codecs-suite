"""Tests for the codec setup system."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import (
    SetupManager,
    SetupProvider,
    get_provider,
    list_provider_names,
)
from audio_codecs_suite.setup.providers import AMRNBProvider, AMRWBProvider, EVSProvider, _check_tool


class TestSetupProviderABC:
    """Tests for the SetupProvider abstract base class."""

    def test_cannot_instantiate_abc(self) -> None:
        with pytest.raises(TypeError):
            SetupProvider()  # type: ignore[abstract]

    def test_build_dir_property(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "test-cache")
        provider = AMRNBProvider(config=config)
        assert provider.build_dir == tmp_path / "test-cache" / "amr-nb"


class TestProviderRegistry:
    """Tests for provider registration and lookup."""

    def test_amr_nb_registered(self) -> None:
        names = list_provider_names()
        assert "amr-nb" in names

    def test_get_provider_returns_instance(self) -> None:
        provider = get_provider("amr-nb")
        assert isinstance(provider, AMRNBProvider)

    def test_get_unknown_provider(self) -> None:
        with pytest.raises(BuildError, match="No setup provider"):
            get_provider("nonexistent-codec")

    def test_list_provider_names_sorted(self) -> None:
        names = list_provider_names()
        assert names == sorted(names)


class TestCheckTool:
    """Tests for the _check_tool helper."""

    def test_existing_tool(self) -> None:
        assert _check_tool("ls") is True

    def test_missing_tool(self) -> None:
        assert _check_tool("nonexistent_tool_xyz_12345") is False


class TestAMRNBProvider:
    """Tests for the AMR-NB setup provider."""

    def test_codec_name(self) -> None:
        provider = AMRNBProvider()
        assert provider.codec_name == "amr-nb"

    def test_is_available_with_tools(self) -> None:
        provider = AMRNBProvider()
        # gcc and make should be available on the build system
        assert provider.is_available() is True

    def test_is_available_no_gcc(self) -> None:
        provider = AMRNBProvider()
        with patch("audio_codecs_suite.setup.providers._check_tool", return_value=False):
            assert provider.is_available() is False

    def test_encoder_decoder_paths(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "test-cache")
        provider = AMRNBProvider(config=config)
        assert provider.encoder_path == tmp_path / "test-cache" / "amr-nb" / "bin" / "encoder"
        assert provider.decoder_path == tmp_path / "test-cache" / "amr-nb" / "bin" / "decoder"

    def test_license_text(self) -> None:
        provider = AMRNBProvider()
        text = provider.license_text()
        assert "3GPP" in text
        assert "TS 26.104" in text

    def test_setup_raises_if_prerequisites_not_met(self) -> None:
        provider = AMRNBProvider()
        with patch.object(provider, "is_available", return_value=False), \
             pytest.raises(BuildError, match="Prerequisites not met"):
            provider.setup()


class TestAMRWBProvider:
    """Tests for the AMR-WB setup provider."""

    def test_codec_name(self) -> None:
        provider = AMRWBProvider()
        assert provider.codec_name == "amr-wb"

    def test_is_available_with_tools(self) -> None:
        provider = AMRWBProvider()
        assert provider.is_available() is True

    def test_is_available_no_gcc(self) -> None:
        provider = AMRWBProvider()
        with patch("audio_codecs_suite.setup.providers._check_tool", return_value=False):
            assert provider.is_available() is False

    def test_encoder_decoder_paths(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "test-cache")
        provider = AMRWBProvider(config=config)
        assert provider.encoder_path == tmp_path / "test-cache" / "amr-wb" / "bin" / "encoder"
        assert provider.decoder_path == tmp_path / "test-cache" / "amr-wb" / "bin" / "decoder"

    def test_license_text(self) -> None:
        provider = AMRWBProvider()
        text = provider.license_text()
        assert "3GPP" in text
        assert "TS 26.204" in text
        assert "AMR-WB" in text

    def test_setup_raises_if_prerequisites_not_met(self) -> None:
        provider = AMRWBProvider()
        with patch.object(provider, "is_available", return_value=False), \
             pytest.raises(BuildError, match="Prerequisites not met"):
            provider.setup()


class TestEVSProvider:
    """Tests for the EVS setup provider."""

    def test_codec_name(self) -> None:
        provider = EVSProvider()
        assert provider.codec_name == "evs"

    def test_is_available_with_tools(self) -> None:
        provider = EVSProvider()
        assert provider.is_available() is True

    def test_is_available_no_gcc(self) -> None:
        provider = EVSProvider()
        with patch("audio_codecs_suite.setup.providers._check_tool", return_value=False):
            assert provider.is_available() is False

    def test_encoder_decoder_paths(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "test-cache")
        provider = EVSProvider(config=config)
        assert provider.encoder_path == tmp_path / "test-cache" / "evs" / "bin" / "EVS_cod"
        assert provider.decoder_path == tmp_path / "test-cache" / "evs" / "bin" / "EVS_dec"

    def test_license_text(self) -> None:
        provider = EVSProvider()
        text = provider.license_text()
        assert "3GPP" in text
        assert "TS 26.443" in text
        assert "EVS" in text

    def test_setup_raises_if_prerequisites_not_met(self) -> None:
        provider = EVSProvider()
        with patch.object(provider, "is_available", return_value=False), \
             pytest.raises(BuildError, match="Prerequisites not met"):
            provider.setup()


class TestSetupManager:
    """Tests for the SetupManager orchestrator."""

    def test_init_default_config(self) -> None:
        manager = SetupManager()
        assert manager._config is not None

    def test_init_custom_config(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "custom")
        manager = SetupManager(config=config)
        assert manager._config.cache_dir == tmp_path / "custom"

    def test_get_license(self) -> None:
        manager = SetupManager()
        text = manager.get_license("amr-nb")
        assert "3GPP" in text

    def test_get_license_unknown_codec(self) -> None:
        manager = SetupManager()
        with pytest.raises(BuildError):
            manager.get_license("nonexistent")

    def test_is_codec_installed_unknown(self) -> None:
        manager = SetupManager()
        assert manager.is_codec_installed("nonexistent") is False
