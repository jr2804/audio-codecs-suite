"""Tests for the G.722 codec wrapper."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import PLAT_DIR, plat_bin, write_fake_script

from audio_codecs_suite.codecs.g722 import G722Codec
from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.options import G722EncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.exceptions import (
    AudioFormatError,
    CodecError,
    CodecNotInstalledError,
)


class TestG722CodecRegistration:
    """Tests for G.722 codec registration."""

    def test_registered(self) -> None:
        codec = registry.get("g722")
        assert isinstance(codec, G722Codec)

    def test_name(self) -> None:
        assert G722Codec.name == "g722"

    def test_supported_bitrates(self) -> None:
        expected = (48.0, 56.0, 64.0)
        assert G722Codec.supported_bitrates == expected

    def test_supported_sample_rates(self) -> None:
        assert G722Codec.supported_sample_rates == (16000,)


class TestG722BitrateValidation:
    """Tests for G.722 bitrate validation."""

    def test_valid_bitrates(self) -> None:
        codec = G722Codec()
        for bitrate in G722Codec.supported_bitrates:
            codec.validate_bitrate(bitrate)  # Should not raise

    def test_invalid_bitrate(self) -> None:
        codec = G722Codec()
        with pytest.raises(ValueError, match="Unsupported bitrate"):
            codec.validate_bitrate(12.2)


class TestG722SampleRateValidation:
    """Tests for G.722 sample rate validation."""

    def test_valid_16khz(self) -> None:
        codec = G722Codec()
        codec.validate_sample_rate(16000)  # Should not raise

    def test_invalid_8khz(self) -> None:
        codec = G722Codec()
        with pytest.raises(ValueError, match="Unsupported sample rate"):
            codec.validate_sample_rate(8000)


class TestG722BitrateModeMap:
    """Tests for bitrate validation (mode mapping removed with new CLI)."""

    def test_all_bitrates_valid(self) -> None:
        """All declared bitrates should pass validation."""
        codec = G722Codec()
        for bitrate in G722Codec.supported_bitrates:
            codec.validate_bitrate(bitrate)  # Should not raise

    def test_bitrate_count(self) -> None:
        assert len(G722Codec.supported_bitrates) == 3


class TestG722NotInstalled:
    """Tests for G.722 when the reference codec is not built."""

    def test_not_installed_by_default(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "nonexistent-cache")
        codec = G722Codec(config=config)
        assert not codec.is_installed

    def test_encode_raises_not_installed(self, wav_16k: Path, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "nonexistent-cache")
        codec = G722Codec(config=config)
        with pytest.raises(CodecNotInstalledError, match="g722"):
            codec.encode(wav_16k, G722EncodeOptions(bitrate=64.0))

    def test_decode_raises_not_installed(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "nonexistent-cache")
        codec = G722Codec(config=config)
        dummy = tmp_dir / "test.g722"
        dummy.write_bytes(b"dummy")
        with pytest.raises(CodecNotInstalledError, match="g722"):
            codec.decode(dummy)


class TestG722Paths:
    """Tests for G.722 executable path resolution."""

    def test_encoder_file(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir)
        codec = G722Codec(config=config)
        assert codec._encoder_file() == tmp_dir / f"g722/{PLAT_DIR}/bin/{plat_bin('g722_encoder')}"

    def test_decoder_file(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir)
        codec = G722Codec(config=config)
        assert codec._decoder_file() == tmp_dir / f"g722/{PLAT_DIR}/bin/{plat_bin('g722_decoder')}"


class TestG722EncodeErrors:
    """Tests for G.722 encode error paths."""

    def test_encode_subprocess_failure(self, wav_16k: Path, tmp_dir: Path) -> None:
        """Test that a failing encoder subprocess raises CodecError."""
        config = CodecConfig(cache_dir=tmp_dir / "cache", temp_dir=tmp_dir / "tmp")
        codec = G722Codec(config=config)

        bin_dir = tmp_dir / f"cache/g722/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("g722_encoder")).write_text("fake")

        from unittest.mock import patch

        with patch("audio_codecs_suite.core.subprocess_codec.run_codec_command") as mock_run:
            mock_run.side_effect = CodecError("g722 encoding failed")
            with pytest.raises(CodecError, match="encoding failed"):
                codec.encode(wav_16k, G722EncodeOptions(bitrate=64.0), tmp_dir / "out.g722")

    def test_encode_no_output_file(self, wav_16k: Path, tmp_dir: Path) -> None:
        """Test that missing output file raises CodecError."""
        config = CodecConfig(cache_dir=tmp_dir / "cache", temp_dir=tmp_dir / "tmp")
        codec = G722Codec(config=config)

        bin_dir = tmp_dir / f"cache/g722/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("g722_encoder")).write_text("fake")

        from unittest.mock import patch

        with patch("audio_codecs_suite.core.subprocess_codec.run_codec_command"):
            output = tmp_dir / "out.g722"
            with pytest.raises(CodecError, match="produced no output"):
                codec.encode(wav_16k, G722EncodeOptions(bitrate=64.0), output)

    def test_decode_missing_file(self, tmp_dir: Path) -> None:
        """Test that decoding a missing file raises AudioFormatError."""
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        codec = G722Codec(config=config)

        bin_dir = tmp_dir / f"cache/g722/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("g722_decoder")).write_text("fake")

        with pytest.raises(AudioFormatError, match="Encoded file not found"):
            codec.decode(tmp_dir / "nonexistent.g722")

    def test_decode_subprocess_failure(self, tmp_dir: Path) -> None:
        """Test that a failing decoder subprocess raises CodecError."""
        config = CodecConfig(cache_dir=tmp_dir / "cache", temp_dir=tmp_dir / "tmp")
        codec = G722Codec(config=config)

        bin_dir = tmp_dir / f"cache/g722/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("g722_decoder")).write_text("fake")

        from unittest.mock import patch

        encoded = tmp_dir / "input.g722"
        encoded.write_bytes(b"dummy")

        with patch("audio_codecs_suite.core.subprocess_codec.run_codec_command") as mock_run:
            mock_run.side_effect = CodecError("g722 decoding failed")
            with pytest.raises(CodecError, match="decoding failed"):
                codec.decode(encoded, tmp_dir / "out.wav")
