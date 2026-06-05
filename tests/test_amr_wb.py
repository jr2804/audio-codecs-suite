"""Tests for the AMR-WB codec wrapper."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import PLAT_DIR, plat_bin, write_fake_script

from audio_codecs_suite.codecs.amr_wb import _BITRATE_TO_MODE, AMRWBCodec
from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.options import AMRWBEncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.exceptions import (
    AudioFormatError,
    CodecError,
    CodecNotInstalledError,
)


class TestAMRWBCodecRegistration:
    """Tests for AMR-WB codec registration."""

    def test_registered(self) -> None:
        codec = registry.get("amr-wb")
        assert isinstance(codec, AMRWBCodec)

    def test_name(self) -> None:
        assert AMRWBCodec.name == "amr-wb"

    def test_supported_bitrates(self) -> None:
        expected = (6.6, 8.85, 12.65, 14.25, 15.85, 18.25, 19.85, 23.05, 23.85)
        assert AMRWBCodec.supported_bitrates == expected

    def test_supported_sample_rates(self) -> None:
        assert AMRWBCodec.supported_sample_rates == (16000,)


class TestAMRWBBitrateValidation:
    """Tests for AMR-WB bitrate validation."""

    def test_valid_bitrates(self) -> None:
        codec = AMRWBCodec()
        for bitrate in AMRWBCodec.supported_bitrates:
            codec.validate_bitrate(bitrate)  # Should not raise

    def test_invalid_bitrate(self) -> None:
        codec = AMRWBCodec()
        with pytest.raises(ValueError, match="Unsupported bitrate"):
            codec.validate_bitrate(64.0)


class TestAMRWBSampleRateValidation:
    """Tests for AMR-WB sample rate validation."""

    def test_valid_16khz(self) -> None:
        codec = AMRWBCodec()
        codec.validate_sample_rate(16000)  # Should not raise

    def test_invalid_8khz(self) -> None:
        codec = AMRWBCodec()
        with pytest.raises(ValueError, match="Unsupported sample rate"):
            codec.validate_sample_rate(8000)


class TestAMRWBBitrateModeMap:
    """Tests for the bitrate-to-mode mapping."""

    def test_all_bitrates_mapped(self) -> None:
        for bitrate in AMRWBCodec.supported_bitrates:
            assert bitrate in _BITRATE_TO_MODE

    def test_mode_values(self) -> None:
        assert _BITRATE_TO_MODE[6.6] == 0
        assert _BITRATE_TO_MODE[23.85] == 8
        assert len(_BITRATE_TO_MODE) == 9


class TestAMRWBNotInstalled:
    """Tests for AMR-WB when the reference codec is not built."""

    def test_not_installed_by_default(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "nonexistent-cache")
        codec = AMRWBCodec(config=config)
        assert not codec.is_installed

    def test_encode_raises_not_installed(self, wav_16k: Path, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "nonexistent-cache")
        codec = AMRWBCodec(config=config)
        with pytest.raises(CodecNotInstalledError, match="amr-wb"):
            codec.encode(wav_16k, AMRWBEncodeOptions(bitrate=12.65))

    def test_decode_raises_not_installed(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "nonexistent-cache")
        codec = AMRWBCodec(config=config)
        dummy = tmp_dir / "test.amr"
        dummy.write_bytes(b"dummy")
        with pytest.raises(CodecNotInstalledError, match="amr-wb"):
            codec.decode(dummy)


class TestAMRWBPaths:
    """Tests for AMR-WB executable path resolution."""

    def test_encoder_file(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir)
        codec = AMRWBCodec(config=config)
        assert codec._encoder_file() == tmp_dir / f"amr-wb/{PLAT_DIR}/bin/{plat_bin('encoder')}"

    def test_decoder_file(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir)
        codec = AMRWBCodec(config=config)
        assert codec._decoder_file() == tmp_dir / f"amr-wb/{PLAT_DIR}/bin/{plat_bin('decoder')}"


class TestAMRWBEncodeErrors:
    """Tests for AMR-WB encode error paths."""

    def test_encode_subprocess_failure(self, wav_16k: Path, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache", temp_dir=tmp_dir / "tmp")
        codec = AMRWBCodec(config=config)

        bin_dir = tmp_dir / f"cache/amr-wb/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("encoder")).write_text("fake")

        from unittest.mock import patch

        with patch("audio_codecs_suite.core.subprocess_codec.run_codec_command") as mock_run:
            mock_run.side_effect = CodecError("amr-wb encoding failed")
            with pytest.raises(CodecError, match="encoding failed"):
                codec.encode(wav_16k, AMRWBEncodeOptions(bitrate=12.65), tmp_dir / "out.amr")

    def test_encode_no_output_file(self, wav_16k: Path, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache", temp_dir=tmp_dir / "tmp")
        codec = AMRWBCodec(config=config)

        bin_dir = tmp_dir / f"cache/amr-wb/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("encoder")).write_text("fake")

        from unittest.mock import patch

        with patch("audio_codecs_suite.core.subprocess_codec.run_codec_command"):
            output = tmp_dir / "out.amr"
            with pytest.raises(CodecError, match="produced no output"):
                codec.encode(wav_16k, AMRWBEncodeOptions(bitrate=12.65), output)

    def test_decode_missing_file(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        codec = AMRWBCodec(config=config)

        bin_dir = tmp_dir / f"cache/amr-wb/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("decoder")).write_text("fake")

        with pytest.raises(AudioFormatError, match="Encoded file not found"):
            codec.decode(tmp_dir / "nonexistent.amr")

    def test_decode_subprocess_failure(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache", temp_dir=tmp_dir / "tmp")
        codec = AMRWBCodec(config=config)

        bin_dir = tmp_dir / f"cache/amr-wb/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("decoder")).write_text("fake")

        from unittest.mock import patch

        encoded = tmp_dir / "input.amr"
        encoded.write_bytes(b"dummy")

        with patch("audio_codecs_suite.core.subprocess_codec.run_codec_command") as mock_run:
            mock_run.side_effect = CodecError("amr-wb decoding failed")
            with pytest.raises(CodecError, match="decoding failed"):
                codec.decode(encoded, tmp_dir / "out.wav")

    def test_decode_no_output_file(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache", temp_dir=tmp_dir / "tmp")
        codec = AMRWBCodec(config=config)

        bin_dir = tmp_dir / f"cache/amr-wb/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("decoder")).write_text("fake")

        encoded = tmp_dir / "input.amr"
        encoded.write_bytes(b"dummy")

        from unittest.mock import patch

        with patch("audio_codecs_suite.core.subprocess_codec.run_codec_command"):
            with pytest.raises(CodecError, match="produced no output"):
                codec.decode(encoded, tmp_dir / "out.wav")
