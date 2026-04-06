"""Tests for the AMR-NB codec wrapper."""

from __future__ import annotations

from pathlib import Path

import pytest

from audio_codecs_suite.codecs.amr_nb import _BITRATE_TO_MODE, AMRNBCodec
from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.exceptions import (
    AudioFormatError,
    CodecError,
    CodecNotInstalledError,
)


class TestAMRNBCodecRegistration:
    """Tests for AMR-NB codec registration."""

    def test_registered(self) -> None:
        codec = registry.get("amr-nb")
        assert isinstance(codec, AMRNBCodec)

    def test_name(self) -> None:
        assert AMRNBCodec.name == "amr-nb"

    def test_supported_bitrates(self) -> None:
        expected = (4.75, 5.15, 5.9, 6.7, 7.4, 7.95, 10.2, 12.2)
        assert AMRNBCodec.supported_bitrates == expected

    def test_supported_sample_rates(self) -> None:
        assert AMRNBCodec.supported_sample_rates == (8000,)


class TestAMRNBBitrateValidation:
    """Tests for AMR-NB bitrate validation."""

    def test_valid_bitrates(self) -> None:
        codec = AMRNBCodec()
        for bitrate in AMRNBCodec.supported_bitrates:
            codec.validate_bitrate(bitrate)  # Should not raise

    def test_invalid_bitrate(self) -> None:
        codec = AMRNBCodec()
        with pytest.raises(ValueError, match="Unsupported bitrate"):
            codec.validate_bitrate(64.0)


class TestAMRNBSampleRateValidation:
    """Tests for AMR-NB sample rate validation."""

    def test_valid_8khz(self) -> None:
        codec = AMRNBCodec()
        codec.validate_sample_rate(8000)  # Should not raise

    def test_invalid_16khz(self) -> None:
        codec = AMRNBCodec()
        with pytest.raises(ValueError, match="Unsupported sample rate"):
            codec.validate_sample_rate(16000)


class TestAMRNBBitrateModeMap:
    """Tests for the bitrate-to-mode mapping."""

    def test_all_bitrates_mapped(self) -> None:
        for bitrate in AMRNBCodec.supported_bitrates:
            assert bitrate in _BITRATE_TO_MODE

    def test_mode_strings(self) -> None:
        assert _BITRATE_TO_MODE[4.75] == "MR475"
        assert _BITRATE_TO_MODE[12.2] == "MR122"


class TestAMRNBNotInstalled:
    """Tests for AMR-NB when the reference codec is not built."""

    def test_not_installed_by_default(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "nonexistent-cache")
        codec = AMRNBCodec(config=config)
        assert not codec.is_installed

    def test_encode_raises_not_installed(self, wav_8k: Path, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "nonexistent-cache")
        codec = AMRNBCodec(config=config)
        with pytest.raises(CodecNotInstalledError, match="amr-nb"):
            codec.encode(wav_8k, 12.2)

    def test_decode_raises_not_installed(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "nonexistent-cache")
        codec = AMRNBCodec(config=config)
        dummy = tmp_path / "test.amr"
        dummy.write_bytes(b"dummy")
        with pytest.raises(CodecNotInstalledError, match="amr-nb"):
            codec.decode(dummy)

    def test_encode_wrong_sample_rate(self, wav_16k: Path, tmp_path: Path) -> None:
        """Encoding a 16kHz file with AMR-NB should raise AudioFormatError."""
        config = CodecConfig(cache_dir=tmp_path / "cache")
        codec = AMRNBCodec(config=config)

        # Create fake encoder so we get past the not-installed check
        bin_dir = tmp_path / "cache" / "amr-nb" / "bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "encoder").write_text("#!/bin/sh\nexit 0")
        (bin_dir / "encoder").chmod(0o755)

        with pytest.raises(AudioFormatError, match="8000 Hz"):
            codec.encode(wav_16k, 12.2)


class TestAMRNBPaths:
    """Tests for AMR-NB executable path resolution."""

    def test_encoder_path(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path)
        codec = AMRNBCodec(config=config)
        assert codec._encoder_path() == tmp_path / "amr-nb" / "bin" / "encoder"

    def test_decoder_path(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path)
        codec = AMRNBCodec(config=config)
        assert codec._decoder_path() == tmp_path / "amr-nb" / "bin" / "decoder"


class TestAMRNBEncodeErrors:
    """Tests for AMR-NB encode error paths."""

    def test_encode_subprocess_failure(self, wav_8k: Path, tmp_path: Path) -> None:
        """Test that a failing encoder subprocess raises CodecError."""
        config = CodecConfig(cache_dir=tmp_path / "cache", temp_dir=tmp_path / "tmp")
        codec = AMRNBCodec(config=config)

        bin_dir = tmp_path / "cache" / "amr-nb" / "bin"
        bin_dir.mkdir(parents=True)
        # Create an encoder that exits with error
        (bin_dir / "encoder").write_text("#!/bin/sh\necho 'error' >&2\nexit 1")
        (bin_dir / "encoder").chmod(0o755)

        with pytest.raises(CodecError, match="encoding failed"):
            codec.encode(wav_8k, 12.2, tmp_path / "out.amr")

    def test_encode_no_output_file(self, wav_8k: Path, tmp_path: Path) -> None:
        """Test that missing output file raises CodecError."""
        config = CodecConfig(cache_dir=tmp_path / "cache", temp_dir=tmp_path / "tmp")
        codec = AMRNBCodec(config=config)

        bin_dir = tmp_path / "cache" / "amr-nb" / "bin"
        bin_dir.mkdir(parents=True)
        # Encoder that exits 0 but doesn't produce output
        (bin_dir / "encoder").write_text("#!/bin/sh\nexit 0")
        (bin_dir / "encoder").chmod(0o755)

        output = tmp_path / "out.amr"
        with pytest.raises(CodecError, match="produced no output"):
            codec.encode(wav_8k, 12.2, output)

    def test_decode_missing_file(self, tmp_path: Path) -> None:
        """Test that decoding a missing file raises AudioFormatError."""
        config = CodecConfig(cache_dir=tmp_path / "cache")
        codec = AMRNBCodec(config=config)

        bin_dir = tmp_path / "cache" / "amr-nb" / "bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "decoder").write_text("#!/bin/sh\nexit 0")
        (bin_dir / "decoder").chmod(0o755)

        with pytest.raises(AudioFormatError, match="Encoded file not found"):
            codec.decode(tmp_path / "nonexistent.amr")

    def test_decode_subprocess_failure(self, tmp_path: Path) -> None:
        """Test that a failing decoder subprocess raises CodecError."""
        config = CodecConfig(cache_dir=tmp_path / "cache", temp_dir=tmp_path / "tmp")
        codec = AMRNBCodec(config=config)

        bin_dir = tmp_path / "cache" / "amr-nb" / "bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "decoder").write_text("#!/bin/sh\necho 'error' >&2\nexit 1")
        (bin_dir / "decoder").chmod(0o755)

        encoded = tmp_path / "input.amr"
        encoded.write_bytes(b"dummy")

        with pytest.raises(CodecError, match="decoding failed"):
            codec.decode(encoded, tmp_path / "out.wav")
