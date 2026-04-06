"""Tests for codec protocol and passthrough codec."""

from __future__ import annotations

from pathlib import Path

import pytest

from audio_codecs_suite.codecs.passthrough import PassthroughCodec
from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.registry import registry


class TestPassthroughCodec:
    """Tests for the passthrough test codec."""

    def test_registered(self) -> None:
        codec = registry.get("passthrough")
        assert isinstance(codec, PassthroughCodec)

    def test_is_always_installed(self) -> None:
        codec = PassthroughCodec()
        assert codec.is_installed

    def test_supported_bitrates(self) -> None:
        assert PassthroughCodec.supported_bitrates == (0.0,)

    def test_supported_sample_rates(self) -> None:
        assert PassthroughCodec.supported_sample_rates == (8000, 16000, 32000, 48000)

    def test_validate_bitrate_valid(self) -> None:
        codec = PassthroughCodec()
        codec.validate_bitrate(0.0)  # Should not raise

    def test_validate_bitrate_invalid(self) -> None:
        codec = PassthroughCodec()
        with pytest.raises(ValueError, match="Unsupported bitrate"):
            codec.validate_bitrate(999.0)

    def test_validate_sample_rate_valid(self) -> None:
        codec = PassthroughCodec()
        codec.validate_sample_rate(16000)  # Should not raise

    def test_validate_sample_rate_invalid(self) -> None:
        codec = PassthroughCodec()
        with pytest.raises(ValueError, match="Unsupported sample rate"):
            codec.validate_sample_rate(96000)

    def test_encode(self, wav_16k: Path, tmp_path: Path) -> None:
        codec = PassthroughCodec(config=CodecConfig(cache_dir=tmp_path / "cache"))
        output = tmp_path / "encoded.wav"
        result = codec.encode(wav_16k, 0.0, output)
        assert result == output
        assert result.exists()
        assert result.stat().st_size == wav_16k.stat().st_size

    def test_decode(self, wav_16k: Path, tmp_path: Path) -> None:
        codec = PassthroughCodec(config=CodecConfig(cache_dir=tmp_path / "cache"))
        encoded = tmp_path / "encoded.wav"
        codec.encode(wav_16k, 0.0, encoded)

        decoded_path = tmp_path / "decoded.wav"
        result = codec.decode(encoded, decoded_path)
        assert result == decoded_path
        assert result.exists()

    def test_encode_missing_file(self, tmp_path: Path) -> None:
        from audio_codecs_suite.exceptions import AudioFormatError

        codec = PassthroughCodec()
        with pytest.raises(AudioFormatError, match="File not found"):
            codec.encode(tmp_path / "nonexistent.wav", 0.0)

    def test_decode_missing_file(self, tmp_path: Path) -> None:
        from audio_codecs_suite.exceptions import AudioFormatError

        codec = PassthroughCodec()
        with pytest.raises(AudioFormatError, match="File not found"):
            codec.decode(tmp_path / "nonexistent.wav")
