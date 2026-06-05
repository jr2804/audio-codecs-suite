"""Tests for the AMR codec wrapper."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import PLAT_DIR, plat_bin, write_fake_script

from audio_codecs_suite.codecs.amr import _BITRATE_TO_MODE, AMRCodec
from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.options import AMREncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.exceptions import (
    AudioFormatError,
    CodecError,
    CodecNotInstalledError,
)


class TestAMRCodecRegistration:
    """Tests for AMR codec registration."""

    def test_registered(self) -> None:
        codec = registry.get("amr")
        assert isinstance(codec, AMRCodec)

    def test_name(self) -> None:
        assert AMRCodec.name == "amr"

    def test_supported_bitrates(self) -> None:
        expected = (4.75, 5.15, 5.9, 6.7, 7.4, 7.95, 10.2, 12.2)
        assert AMRCodec.supported_bitrates == expected

    def test_supported_sample_rates(self) -> None:
        assert AMRCodec.supported_sample_rates == (8000,)


class TestAMRNBBitrateValidation:
    """Tests for AMR bitrate validation."""

    def test_valid_bitrates(self) -> None:
        codec = AMRCodec()
        for bitrate in AMRCodec.supported_bitrates:
            codec.validate_bitrate(bitrate)  # Should not raise

    def test_invalid_bitrate(self) -> None:
        codec = AMRCodec()
        with pytest.raises(ValueError, match="Unsupported bitrate"):
            codec.validate_bitrate(64.0)


class TestAMRNBSampleRateValidation:
    """Tests for AMR sample rate validation."""

    def test_valid_8khz(self) -> None:
        codec = AMRCodec()
        codec.validate_sample_rate(8000)  # Should not raise

    def test_invalid_16khz(self) -> None:
        codec = AMRCodec()
        with pytest.raises(ValueError, match="Unsupported sample rate"):
            codec.validate_sample_rate(16000)


class TestAMRNBBitrateModeMap:
    """Tests for the bitrate-to-mode mapping."""

    def test_all_bitrates_mapped(self) -> None:
        for bitrate in AMRCodec.supported_bitrates:
            assert bitrate in _BITRATE_TO_MODE

    def test_mode_strings(self) -> None:
        assert _BITRATE_TO_MODE[4.75] == "MR475"
        assert _BITRATE_TO_MODE[12.2] == "MR122"


class TestAMRNBNotInstalled:
    """Tests for AMR when the reference codec is not built."""

    def test_not_installed_by_default(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "nonexistent-cache")
        codec = AMRCodec(config=config)
        assert not codec.is_installed

    def test_encode_raises_not_installed(self, wav_8k: Path, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "nonexistent-cache")
        codec = AMRCodec(config=config)
        with pytest.raises(CodecNotInstalledError, match="amr"):
            codec.encode(wav_8k, AMREncodeOptions(bitrate=12.2))

    def test_decode_raises_not_installed(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "nonexistent-cache")
        codec = AMRCodec(config=config)
        dummy = tmp_dir / "test.amr"
        dummy.write_bytes(b"dummy")
        with pytest.raises(CodecNotInstalledError, match="amr"):
            codec.decode(dummy)


class TestAMRNBPaths:
    """Tests for AMR executable path resolution."""

    def test_encoder_file(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir)
        codec = AMRCodec(config=config)
        assert codec._encoder_file() == tmp_dir / f"amr/{PLAT_DIR}/bin/{plat_bin('encoder')}"

    def test_decoder_file(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir)
        codec = AMRCodec(config=config)
        assert codec._decoder_file() == tmp_dir / f"amr/{PLAT_DIR}/bin/{plat_bin('decoder')}"


class TestAMRNBEncodeErrors:
    """Tests for AMR encode error paths."""

    def test_encode_subprocess_failure(self, wav_8k: Path, tmp_dir: Path) -> None:
        """Test that a failing encoder subprocess raises CodecError."""
        config = CodecConfig(cache_dir=tmp_dir / "cache", temp_dir=tmp_dir / "tmp")
        codec = AMRCodec(config=config)

        bin_dir = tmp_dir / f"cache/amr/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("encoder")).write_text("fake")

        from unittest.mock import patch

        with patch("audio_codecs_suite.core.subprocess_codec.run_codec_command") as mock_run:
            mock_run.side_effect = CodecError("amr encoding failed")
            with pytest.raises(CodecError, match="encoding failed"):
                codec.encode(wav_8k, AMREncodeOptions(bitrate=12.2), tmp_dir / "out.amr")

    def test_encode_no_output_file(self, wav_8k: Path, tmp_dir: Path) -> None:
        """Test that missing output file raises CodecError."""
        config = CodecConfig(cache_dir=tmp_dir / "cache", temp_dir=tmp_dir / "tmp")
        codec = AMRCodec(config=config)

        bin_dir = tmp_dir / f"cache/amr/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("encoder")).write_text("fake")

        from unittest.mock import patch

        with patch("audio_codecs_suite.core.subprocess_codec.run_codec_command"):
            output = tmp_dir / "out.amr"
            with pytest.raises(CodecError, match="produced no output"):
                codec.encode(wav_8k, AMREncodeOptions(bitrate=12.2), output)

    def test_decode_missing_file(self, tmp_dir: Path) -> None:
        """Test that decoding a missing file raises AudioFormatError."""
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        codec = AMRCodec(config=config)

        bin_dir = tmp_dir / f"cache/amr/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("decoder")).write_text("fake")

        with pytest.raises(AudioFormatError, match="Encoded file not found"):
            codec.decode(tmp_dir / "nonexistent.amr")

    def test_decode_subprocess_failure(self, tmp_dir: Path) -> None:
        """Test that a failing decoder subprocess raises CodecError."""
        config = CodecConfig(cache_dir=tmp_dir / "cache", temp_dir=tmp_dir / "tmp")
        codec = AMRCodec(config=config)

        bin_dir = tmp_dir / f"cache/amr/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("decoder")).write_text("fake")

        from unittest.mock import patch

        encoded = tmp_dir / "input.amr"
        encoded.write_bytes(b"dummy")

        with patch("audio_codecs_suite.core.subprocess_codec.run_codec_command") as mock_run:
            mock_run.side_effect = CodecError("amr decoding failed")
            with pytest.raises(CodecError, match="decoding failed"):
                codec.decode(encoded, tmp_dir / "out.wav")
