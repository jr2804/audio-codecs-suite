"""Tests for the G.722 codec wrapper."""

from __future__ import annotations

from pathlib import Path

import pytest

from audio_codecs_suite.codecs.g722 import _BITRATE_TO_MODE, G722Codec
from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.exceptions import (
    AudioFormatError,
    CodecError,
    CodecNotInstalledError,
)

_PLAT_DIR = "linux-x86_64"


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
    """Tests for the bitrate-to-mode mapping."""

    def test_all_bitrates_mapped(self) -> None:
        for bitrate in G722Codec.supported_bitrates:
            assert bitrate in _BITRATE_TO_MODE

    def test_mode_values(self) -> None:
        assert _BITRATE_TO_MODE[48.0] == 0
        assert _BITRATE_TO_MODE[56.0] == 1
        assert _BITRATE_TO_MODE[64.0] == 2


class TestG722NotInstalled:
    """Tests for G.722 when the reference codec is not built."""

    def test_not_installed_by_default(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "nonexistent-cache")
        codec = G722Codec(config=config)
        assert not codec.is_installed

    def test_encode_raises_not_installed(self, wav_16k: Path, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "nonexistent-cache")
        codec = G722Codec(config=config)
        with pytest.raises(CodecNotInstalledError, match="g722"):
            codec.encode(wav_16k, 64.0)

    def test_decode_raises_not_installed(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "nonexistent-cache")
        codec = G722Codec(config=config)
        dummy = tmp_path / "test.g722"
        dummy.write_bytes(b"dummy")
        with pytest.raises(CodecNotInstalledError, match="g722"):
            codec.decode(dummy)

    def test_encode_wrong_sample_rate(self, wav_8k: Path, tmp_path: Path) -> None:
        """Encoding an 8kHz file with G.722 should raise ValueError."""
        config = CodecConfig(cache_dir=tmp_path / "cache")
        codec = G722Codec(config=config)

        bin_dir = tmp_path / f"cache/g722/{_PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "g722_encoder").write_text("#!/bin/sh\nexit 0")
        (bin_dir / "g722_encoder").chmod(0o755)

        with pytest.raises(ValueError, match="Unsupported sample rate"):
            codec.encode(wav_8k, 64.0)


class TestG722Paths:
    """Tests for G.722 executable path resolution."""

    def test_encoder_path(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path)
        codec = G722Codec(config=config)
        assert codec._encoder_path() == tmp_path / f"g722/{_PLAT_DIR}/bin/g722_encoder"

    def test_decoder_path(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path)
        codec = G722Codec(config=config)
        assert codec._decoder_path() == tmp_path / f"g722/{_PLAT_DIR}/bin/g722_decoder"


class TestG722EncodeErrors:
    """Tests for G.722 encode error paths."""

    def test_encode_subprocess_failure(self, wav_16k: Path, tmp_path: Path) -> None:
        """Test that a failing encoder subprocess raises CodecError."""
        config = CodecConfig(cache_dir=tmp_path / "cache", temp_dir=tmp_path / "tmp")
        codec = G722Codec(config=config)

        bin_dir = tmp_path / f"cache/g722/{_PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "g722_encoder").write_text("#!/bin/sh\necho 'error' >&2\nexit 1")
        (bin_dir / "g722_encoder").chmod(0o755)

        with pytest.raises(CodecError, match="encoding failed"):
            codec.encode(wav_16k, 64.0, tmp_path / "out.g722")

    def test_encode_no_output_file(self, wav_16k: Path, tmp_path: Path) -> None:
        """Test that missing output file raises CodecError."""
        config = CodecConfig(cache_dir=tmp_path / "cache", temp_dir=tmp_path / "tmp")
        codec = G722Codec(config=config)

        bin_dir = tmp_path / f"cache/g722/{_PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "g722_encoder").write_text("#!/bin/sh\nexit 0")
        (bin_dir / "g722_encoder").chmod(0o755)

        output = tmp_path / "out.g722"
        with pytest.raises(CodecError, match="produced no output"):
            codec.encode(wav_16k, 64.0, output)

    def test_decode_missing_file(self, tmp_path: Path) -> None:
        """Test that decoding a missing file raises AudioFormatError."""
        config = CodecConfig(cache_dir=tmp_path / "cache")
        codec = G722Codec(config=config)

        bin_dir = tmp_path / f"cache/g722/{_PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "g722_decoder").write_text("#!/bin/sh\nexit 0")
        (bin_dir / "g722_decoder").chmod(0o755)

        with pytest.raises(AudioFormatError, match="Encoded file not found"):
            codec.decode(tmp_path / "nonexistent.g722")

    def test_decode_subprocess_failure(self, tmp_path: Path) -> None:
        """Test that a failing decoder subprocess raises CodecError."""
        config = CodecConfig(cache_dir=tmp_path / "cache", temp_dir=tmp_path / "tmp")
        codec = G722Codec(config=config)

        bin_dir = tmp_path / f"cache/g722/{_PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "g722_decoder").write_text("#!/bin/sh\necho 'error' >&2\nexit 1")
        (bin_dir / "g722_decoder").chmod(0o755)

        encoded = tmp_path / "input.g722"
        encoded.write_bytes(b"dummy")

        with pytest.raises(CodecError, match="decoding failed"):
            codec.decode(encoded, tmp_path / "out.wav")
