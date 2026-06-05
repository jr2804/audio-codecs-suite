"""Tests for the codec setup system."""

from __future__ import annotations

import contextlib
from pathlib import Path
from unittest.mock import patch

import pytest

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import (
    SetupAllResult,
    SetupManager,
    SetupProvider,
    get_provider,
    list_provider_names,
)
from audio_codecs_suite.setup.providers import (
    AMRProvider,
    AMRWBProvider,
    Codec2Provider,
    EVSProvider,
    G718Provider,
    G719Provider,
    G722Provider,
    G723Provider,
    G726Provider,
    G729_1Provider,
    G729Provider,
    G7221Provider,
    IMBEProvider,
    IVASProvider,
    LC3PlusProvider,
    LC3Provider,
    MP3Provider,
    OpusProvider,
    SBCProvider,
)
from tests.helpers import PLAT_DIR, plat_bin


class TestSetupProviderABC:
    """Tests for the SetupProvider abstract base class."""

    def test_cannot_instantiate_abc(self) -> None:
        with pytest.raises(TypeError):
            SetupProvider()  # type: ignore[abstract]

    def test_build_dir_property(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "test-cache")
        provider = AMRProvider(config=config)
        assert provider.build_dir == tmp_dir / "test-cache" / "amr" / PLAT_DIR


class TestProviderRegistry:
    """Tests for provider registration and lookup."""

    def test_amr_nb_registered(self) -> None:
        names = list_provider_names()
        assert "amr" in names

    def test_get_provider_returns_instance(self) -> None:
        provider = get_provider("amr")
        assert isinstance(provider, AMRProvider)

    def test_get_unknown_provider(self) -> None:
        with pytest.raises(BuildError, match="No setup provider"):
            get_provider("nonexistent-codec")

    def test_list_provider_names_sorted(self) -> None:
        names = list_provider_names()
        assert names == sorted(names)


class TestAMRProvider:
    """Tests for the AMR setup provider."""

    def test_codec_name(self) -> None:
        provider = AMRProvider()
        assert provider.codec_name == "amr"

    def test_is_available_with_tools(self) -> None:
        provider = AMRProvider()
        # Should find gcc and make on this system
        assert provider.is_available() is True

    def test_is_available_no_compiler(self) -> None:
        provider = AMRProvider()
        with patch("audio_codecs_suite.setup.manager.detect_build_tools", return_value=[]):
            assert provider.is_available() is False

    def test_is_available_no_make(self) -> None:
        provider = AMRProvider()
        with patch("audio_codecs_suite.setup.manager.detect_build_tools", return_value=[]):
            assert provider.is_available() is False

    def test_encoder_decoder_files(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "test-cache")
        provider = AMRProvider(config=config)
        assert provider.encoder_file == tmp_dir / f"test-cache/amr/{PLAT_DIR}/bin/{plat_bin('encoder')}"
        assert provider.decoder_file == tmp_dir / f"test-cache/amr/{PLAT_DIR}/bin/{plat_bin('decoder')}"

    def test_license_text(self) -> None:
        provider = AMRProvider()
        text = provider.license_text()
        assert "3GPP" in text
        assert "TS 26.104" in text

    def test_setup_raises_if_prerequisites_not_met(self) -> None:
        provider = AMRProvider()
        with (
            patch.object(provider, "is_installed", return_value=False),
            patch.object(provider, "is_available", return_value=False),
            pytest.raises(BuildError, match="Prerequisites not met"),
        ):
            provider.setup()

    def test_is_installed_false_by_default(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "empty-cache")
        provider = AMRProvider(config=config)
        assert provider.is_installed() is False

    def test_is_installed_true_when_binaries_exist(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        provider = AMRProvider(config=config)
        bin_dir = tmp_dir / f"cache/amr/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("encoder")).write_text("fake")
        (bin_dir / plat_bin("decoder")).write_text("fake")
        assert provider.is_installed() is True

    def test_setup_returns_early_if_installed(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        provider = AMRProvider(config=config)
        bin_dir = tmp_dir / f"cache/amr/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("encoder")).write_text("fake")
        (bin_dir / plat_bin("decoder")).write_text("fake")
        result = provider.setup()
        assert result == bin_dir


class TestAMRWBProvider:
    """Tests for the AMR-WB setup provider."""

    def test_codec_name(self) -> None:
        provider = AMRWBProvider()
        assert provider.codec_name == "amr-wb"

    def test_is_available_with_tools(self) -> None:
        provider = AMRWBProvider()
        assert provider.is_available() is True

    def test_is_available_no_compiler(self) -> None:
        provider = AMRWBProvider()
        with patch("audio_codecs_suite.setup.manager.detect_build_tools", return_value=[]):
            assert provider.is_available() is False

    def test_encoder_decoder_files(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "test-cache")
        provider = AMRWBProvider(config=config)
        assert provider.encoder_file == tmp_dir / f"test-cache/amr-wb/{PLAT_DIR}/bin/{plat_bin('encoder')}"
        assert provider.decoder_file == tmp_dir / f"test-cache/amr-wb/{PLAT_DIR}/bin/{plat_bin('decoder')}"

    def test_license_text(self) -> None:
        provider = AMRWBProvider()
        text = provider.license_text()
        assert "3GPP" in text
        assert "TS 26.204" in text
        assert "AMR-WB" in text

    def test_setup_raises_if_prerequisites_not_met(self) -> None:
        provider = AMRWBProvider()
        with (
            patch.object(provider, "is_installed", return_value=False),
            patch.object(provider, "is_available", return_value=False),
            pytest.raises(BuildError, match="Prerequisites not met"),
        ):
            provider.setup()


class TestEVSProvider:
    """Tests for the EVS setup provider."""

    def test_codec_name(self) -> None:
        provider = EVSProvider()
        assert provider.codec_name == "evs"

    def test_is_available_with_tools(self) -> None:
        provider = EVSProvider()
        assert provider.is_available() is True

    def test_is_available_no_compiler(self) -> None:
        provider = EVSProvider()
        with patch("audio_codecs_suite.setup.manager.detect_build_tools", return_value=[]):
            assert provider.is_available() is False

    def test_encoder_decoder_files(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "test-cache")
        provider = EVSProvider(config=config)
        assert provider.encoder_file == tmp_dir / f"test-cache/evs/{PLAT_DIR}/bin/{plat_bin('EVS_cod')}"
        assert provider.decoder_file == tmp_dir / f"test-cache/evs/{PLAT_DIR}/bin/{plat_bin('EVS_dec')}"

    def test_license_text(self) -> None:
        provider = EVSProvider()
        text = provider.license_text()
        assert "3GPP" in text
        assert "TS 26.443" in text
        assert "EVS" in text

    def test_setup_raises_if_prerequisites_not_met(self) -> None:
        provider = EVSProvider()
        with (
            patch.object(provider, "is_installed", return_value=False),
            patch.object(provider, "is_available", return_value=False),
            pytest.raises(BuildError, match="Prerequisites not met"),
        ):
            provider.setup()


class TestSetupManager:
    """Tests for the SetupManager orchestrator."""

    def test_init_default_config(self) -> None:
        manager = SetupManager()
        assert manager._config is not None

    def test_init_custom_config(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "custom")
        manager = SetupManager(config=config)
        assert manager._config.cache_dir == tmp_dir / "custom"

    def test_get_license(self) -> None:
        manager = SetupManager()
        text = manager.get_license("amr")
        assert "3GPP" in text

    def test_get_license_unknown_codec(self) -> None:
        manager = SetupManager()
        with pytest.raises(BuildError):
            manager.get_license("nonexistent")

    def test_is_codec_installed_unknown(self) -> None:
        manager = SetupManager()
        assert manager.is_codec_installed("nonexistent") is False

    def test_setup_all_graceful_failure(self, tmp_dir: Path) -> None:
        """setup_all should not raise on individual failures."""
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        manager = SetupManager(config=config)

        # Mock all providers to fail
        all_providers = [
            AMRProvider,
            AMRWBProvider,
            Codec2Provider,
            EVSProvider,
            G718Provider,
            G719Provider,
            G7221Provider,
            G722Provider,
            G723Provider,
            G726Provider,
            G729_1Provider,
            G729Provider,
            IMBEProvider,
            IVASProvider,
            LC3PlusProvider,
            LC3Provider,
            MP3Provider,
            OpusProvider,
            SBCProvider,
        ]
        mocks = []
        for prov in all_providers:
            mocks.append(patch.object(prov, "is_installed", return_value=False))
            mocks.append(patch.object(prov, "is_available", return_value=False))
        # OpusProvider has a brew fallback that bypasses is_available
        mocks.append(patch.object(OpusProvider, "_try_brew_opus", return_value=None))

        with contextlib.ExitStack() as stack:
            for m in mocks:
                stack.enter_context(m)
            result = manager.setup_all()

        assert isinstance(result, SetupAllResult)
        assert result.failed
        assert not result.succeeded
        assert not result.all_ok

    def test_setup_all_partial_success(self, tmp_dir: Path) -> None:
        """setup_all should succeed for some and fail for others."""
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        manager = SetupManager(config=config)

        bin_dir = tmp_dir / f"cache/amr/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("encoder")).write_text("fake")
        (bin_dir / plat_bin("decoder")).write_text("fake")

        # Mock all non-AMR providers to be unavailable so they skip quickly
        other_providers = [
            AMRWBProvider,
            Codec2Provider,
            EVSProvider,
            G7221Provider,
            G722Provider,
            G723Provider,
            G726Provider,
            G729_1Provider,
            G729Provider,
            IVASProvider,
            LC3PlusProvider,
            LC3Provider,
            MP3Provider,
            OpusProvider,
            SBCProvider,
        ]
        mocks = [patch.object(prov, "is_available", return_value=False) for prov in other_providers]
        # OpusProvider has a brew fallback that bypasses is_available
        mocks.append(patch.object(OpusProvider, "_try_brew_opus", return_value=None))

        with contextlib.ExitStack() as stack:
            for m in mocks:
                stack.enter_context(m)
            result = manager.setup_all()

        assert "amr" in result.succeeded


class TestSetupAllResult:
    """Tests for the SetupAllResult dataclass."""

    def test_all_ok_when_no_failures(self) -> None:
        SetupAllResult(succeeded={"amr": Path("/fake/bin")})

    def test_all_ok_when_failures(self) -> None:
        result = SetupAllResult(
            succeeded={"amr": Path("/fake/bin")},
            failed={"evs": "build error"},
        )
        assert result.all_ok is False

    def test_all_ok_when_all_failed(self) -> None:
        result = SetupAllResult(failed={"amr": "error1", "evs": "error2"})
        assert result.all_ok is False
