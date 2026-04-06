"""Tests for the AMR-WB codec wrapper."""

from __future__ import annotations

from pathlib import Path

import pytest

from audio_codecs_suite.codecs.amr_wb import _BITRATE_TO_MODE, AMRWBCodec
from audio_codecs_suite.config import CodecConfig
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

    def test_not_installed_by_default(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "nonexistent-cache")
        codec = AMRWBCodec(config=config)
        assert not codec.is_installed

    def test_encode_raises_not_installed(self, wav_16k: Path, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "nonexistent-cache")
        codec = AMRWBCodec(config=config)
        with pytest.raises(CodecNotInstalledError, match="amr-wb"):
            codec.encode(wav_16k, 12.65)

    def test_decode_raises_not_installed(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "nonexistent-cache")
        codec = AMRWBCodec(config=config)
        dummy = tmp_path / "test.amr"
        dummy.write_bytes(b"dummy")
        with pytest.raises(CodecNotInstalledError, match="amr-wb"):
            codec.decode(dummy)

    def test_encode_wrong_sample_rate(self, wav_8k: Path, tmp_path: Path) -> None:
        """Encoding an 8kHz file with AMR-WB should raise AudioFormatError."""
        config = CodecConfig(cache_dir=tmp_path / "cache")
        codec = AMRWBCodec(config=config)

        # Create fake encoder so we get past the not-installed check
        bin_dir = tmp_path / "cache" / "amr-wb" / "bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "encoder").write_text("#!/bin/sh\nexit 0")
        (bin_dir / "encoder").chmod(0o755)

        with pytest.raises(AudioFormatError, match="16000 Hz"):
            codec.encode(wav_8k, 12.65)


class TestAMRWBPaths:
    """Tests for AMR-WB executable path resolution."""

    def test_encoder_path(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path)
        codec = AMRWBCodec(config=config)
        assert codec._encoder_path() == tmp_path / "amr-wb" / "bin" / "encoder"

    def test_decoder_path(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path)
        codec = AMRWBCodec(config=config)
        assert codec._decoder_path() == tmp_path / "amr-wb" / "bin" / "decoder"


class TestAMRWBEncodeErrors:
    """Tests for AMR-WB encode error paths."""

    def test_encode_subprocess_failure(self, wav_16k: Path, tmp_path: Path) -> None:
        """Test that a failing encoder subprocess raises CodecError."""
        config = CodecConfig(cache_dir=tmp_path / "cache", temp_dir=tmp_path / "tmp")
        codec = AMRWBCodec(config=config)

        bin_dir = tmp_path / "cache" / "amr-wb" / "bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "encoder").write_text("#!/bin/sh\necho 'error' >&2\nexit 1")
        (bin_dir / "encoder").chmod(0o755)

        with pytest.raises(CodecError, match="encoding failed"):
            codec.encode(wav_16k, 12.65, tmp_path / "out.amr")

    def test_encode_no_output_file(self, wav_16k: Path, tmp_path: Path) -> None:
        """Test that missing output file raises CodecError."""
        config = CodecConfig(cache_dir=tmp_path / "cache", temp_dir=tmp_path / "tmp")
        codec = AMRWBCodec(config=config)

        bin_dir = tmp_path / "cache" / "amr-wb" / "bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "encoder").write_text("#!/bin/sh\nexit 0")
        (bin_dir / "encoder").chmod(0o755)

        output = tmp_path / "out.amr"
        with pytest.raises(CodecError, match="produced no output"):
            codec.encode(wav_16k, 12.65, output)

    def test_decode_missing_file(self, tmp_path: Path) -> None:
        """Test that decoding a missing file raises AudioFormatError."""
        config = CodecConfig(cache_dir=tmp_path / "cache")
        codec = AMRWBCodec(config=config)

        bin_dir = tmp_path / "cache" / "amr-wb" / "bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "decoder").write_text("#!/bin/sh\nexit 0")
        (bin_dir / "decoder").chmod(0o755)

        with pytest.raises(AudioFormatError, match="Encoded file not found"):
            codec.decode(tmp_path / "nonexistent.amr")

    def test_decode_subprocess_failure(self, tmp_path: Path) -> None:
        """Test that a failing decoder subprocess raises CodecError."""
        config = CodecConfig(cache_dir=tmp_path / "cache", temp_dir=tmp_path / "tmp")
        codec = AMRWBCodec(config=config)

        bin_dir = tmp_path / "cache" / "amr-wb" / "bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "decoder").write_text("#!/bin/sh\necho 'error' >&2\nexit 1")
        (bin_dir / "decoder").chmod(0o755)

        encoded = tmp_path / "input.amr"
        encoded.write_bytes(b"dummy")

        with pytest.raises(CodecError, match="decoding failed"):
            codec.decode(encoded, tmp_path / "out.wav")

    def test_decode_no_output_file(self, tmp_path: Path) -> None:
        """Test that missing decoder output raises CodecError."""
        config = CodecConfig(cache_dir=tmp_path / "cache", temp_dir=tmp_path / "tmp")
        codec = AMRWBCodec(config=config)

        bin_dir = tmp_path / "cache" / "amr-wb" / "bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "decoder").write_text("#!/bin/sh\nexit 0")
        (bin_dir / "decoder").chmod(0o755)

        encoded = tmp_path / "input.amr"
        encoded.write_bytes(b"dummy")

        with pytest.raises(CodecError, match="produced no output"):
            codec.decode(encoded, tmp_path / "out.wav")
