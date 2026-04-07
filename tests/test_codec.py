"""Tests for codec protocol and passthrough codec."""

from __future__ import annotations

from pathlib import Path

import pytest

from audio_codecs_suite.codecs.passthrough import PassthroughCodec, PassthroughEncodeOptions
from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.exceptions import AudioFormatError


class TestPassthroughCodecRegistration:
    """Tests for passthrough codec registration."""

    def test_registered(self) -> None:
        codec = registry.get("passthrough")
        assert isinstance(codec, PassthroughCodec)

    def test_name(self) -> None:
        assert PassthroughCodec.name == "passthrough"


class TestPassthroughCodec:
    """Tests for the passthrough codec behavior."""

    def test_is_always_installed(self) -> None:
        codec = PassthroughCodec()
        assert codec.is_installed is True

    def test_encode_copies_file(self, wav_16k: Path, tmp_path: Path) -> None:
        config = CodecConfig(temp_dir=tmp_path)
        codec = PassthroughCodec(config=config)
        opts = PassthroughEncodeOptions(bitrate=0.0)
        output = codec.encode(wav_16k, opts)
        assert output.exists()
        assert output.stat().st_size == wav_16k.stat().st_size

    def test_encode_to_specific_path(self, wav_16k: Path, tmp_path: Path) -> None:
        config = CodecConfig(temp_dir=tmp_path)
        codec = PassthroughCodec(config=config)
        opts = PassthroughEncodeOptions(bitrate=0.0)
        output_path = tmp_path / "custom_output.wav"
        result = codec.encode(wav_16k, opts, output_path)
        assert result == output_path
        assert output_path.exists()

    def test_decode_copies_file(self, wav_16k: Path, tmp_path: Path) -> None:
        config = CodecConfig(temp_dir=tmp_path)
        codec = PassthroughCodec(config=config)
        output = codec.decode(wav_16k)
        assert output.exists()
        assert output.stat().st_size == wav_16k.stat().st_size

    def test_decode_to_specific_path(self, wav_16k: Path, tmp_path: Path) -> None:
        config = CodecConfig(temp_dir=tmp_path)
        codec = PassthroughCodec(config=config)
        output_path = tmp_path / "decoded.wav"
        result = codec.decode(wav_16k, output_path)
        assert result == output_path
        assert output_path.exists()

    def test_encode_missing_file(self, tmp_path: Path) -> None:
        codec = PassthroughCodec()
        opts = PassthroughEncodeOptions(bitrate=0.0)
        with pytest.raises(AudioFormatError, match="File not found"):
            codec.encode(tmp_path / "nonexistent.wav", opts)

    def test_decode_missing_file(self, tmp_path: Path) -> None:
        codec = PassthroughCodec()
        with pytest.raises(AudioFormatError, match="File not found"):
            codec.decode(tmp_path / "nonexistent.wav")

    def test_supported_bitrates(self) -> None:
        assert PassthroughCodec.supported_bitrates == (0.0,)

    def test_supported_sample_rates(self) -> None:
        assert PassthroughCodec.supported_sample_rates == (8000, 16000, 32000, 48000)

    def test_validate_bitrate(self) -> None:
        codec = PassthroughCodec()
        codec.validate_bitrate(0.0)  # Should not raise

    def test_validate_invalid_bitrate(self) -> None:
        codec = PassthroughCodec()
        with pytest.raises(ValueError, match="Unsupported bitrate"):
            codec.validate_bitrate(999.0)
