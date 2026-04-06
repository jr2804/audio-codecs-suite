"""Tests for the EVS codec wrapper."""

from __future__ import annotations

from pathlib import Path

import pytest

from audio_codecs_suite.codecs.evs import _KBPS_TO_BPS, _SR_TO_KHZ, EVSCodec
from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.exceptions import (
    AudioFormatError,
    CodecError,
    CodecNotInstalledError,
)


class TestEVSCodecRegistration:
    """Tests for EVS codec registration."""

    def test_registered(self) -> None:
        codec = registry.get("evs")
        assert isinstance(codec, EVSCodec)

    def test_name(self) -> None:
        assert EVSCodec.name == "evs"

    def test_supported_sample_rates(self) -> None:
        assert EVSCodec.supported_sample_rates == (8000, 16000, 32000, 48000)

    def test_supported_bitrates_include_native(self) -> None:
        for br in (5.9, 7.2, 8.0, 9.6, 13.2, 16.4, 24.4, 32.0, 48.0, 64.0, 96.0, 128.0):
            assert br in EVSCodec.supported_bitrates

    def test_supported_bitrates_include_amrwb_io(self) -> None:
        for br in (6.6, 8.85, 12.65, 14.25, 15.85, 18.25, 19.85, 23.05, 23.85):
            assert br in EVSCodec.supported_bitrates


class TestEVSBitrateValidation:
    """Tests for EVS bitrate validation."""

    def test_valid_native_bitrates(self) -> None:
        codec = EVSCodec()
        for bitrate in (5.9, 7.2, 13.2, 24.4, 128.0):
            codec.validate_bitrate(bitrate)  # Should not raise

    def test_valid_amrwb_io_bitrates(self) -> None:
        codec = EVSCodec()
        for bitrate in (6.6, 12.65, 23.85):
            codec.validate_bitrate(bitrate)  # Should not raise

    def test_invalid_bitrate(self) -> None:
        codec = EVSCodec()
        with pytest.raises(ValueError, match="Unsupported bitrate"):
            codec.validate_bitrate(100.0)


class TestEVSSampleRateValidation:
    """Tests for EVS sample rate validation."""

    def test_valid_8khz(self) -> None:
        codec = EVSCodec()
        codec.validate_sample_rate(8000)

    def test_valid_16khz(self) -> None:
        codec = EVSCodec()
        codec.validate_sample_rate(16000)

    def test_valid_32khz(self) -> None:
        codec = EVSCodec()
        codec.validate_sample_rate(32000)

    def test_valid_48khz(self) -> None:
        codec = EVSCodec()
        codec.validate_sample_rate(48000)

    def test_invalid_22khz(self) -> None:
        codec = EVSCodec()
        with pytest.raises(ValueError, match="Unsupported sample rate"):
            codec.validate_sample_rate(22050)


class TestEVSSrToKhzMap:
    """Tests for the sample-rate-to-kHz mapping."""

    def test_all_sample_rates_mapped(self) -> None:
        for sr in (8000, 16000, 32000, 48000):
            assert sr in _SR_TO_KHZ

    def test_khz_values(self) -> None:
        assert _SR_TO_KHZ[8000] == 8
        assert _SR_TO_KHZ[16000] == 16
        assert _SR_TO_KHZ[32000] == 32
        assert _SR_TO_KHZ[48000] == 48


class TestEVSKbpsToBpsMap:
    """Tests for the kbps-to-bps mapping."""

    def test_native_bitrates_converted(self) -> None:
        assert _KBPS_TO_BPS[5.9] == 5900
        assert _KBPS_TO_BPS[128.0] == 128000

    def test_amrwb_io_bitrates_converted(self) -> None:
        assert _KBPS_TO_BPS[6.6] == 6600
        assert _KBPS_TO_BPS[23.85] == 23850


class TestEVSNotInstalled:
    """Tests for EVS when the reference codec is not built."""

    def test_not_installed_by_default(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "nonexistent-cache")
        codec = EVSCodec(config=config)
        assert not codec.is_installed

    def test_encode_raises_not_installed(self, wav_16k: Path, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "nonexistent-cache")
        codec = EVSCodec(config=config)
        with pytest.raises(CodecNotInstalledError, match="evs"):
            codec.encode(wav_16k, 13.2)

    def test_decode_raises_not_installed(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "nonexistent-cache")
        codec = EVSCodec(config=config)
        dummy = tmp_path / "test.evs"
        dummy.write_bytes(b"dummy")
        with pytest.raises(CodecNotInstalledError, match="evs"):
            codec.decode(dummy)

    def test_encode_wrong_sample_rate(self, tmp_path: Path) -> None:
        """Encoding a file with unsupported sample rate should raise AudioFormatError."""
        import soundfile as sf

        config = CodecConfig(cache_dir=tmp_path / "cache")
        codec = EVSCodec(config=config)

        # Create fake encoder so we get past the not-installed check
        bin_dir = tmp_path / "cache" / "evs" / "bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "EVS_cod").write_text("#!/bin/sh\nexit 0")
        (bin_dir / "EVS_cod").chmod(0o755)

        # Create a 22.05 kHz WAV file
        bad_wav = tmp_path / "test_22k.wav"
        sf.write(str(bad_wav), [0.0] * 100, 22050)

        with pytest.raises(AudioFormatError, match="EVS supports"):
            codec.encode(bad_wav, 13.2)


class TestEVSPaths:
    """Tests for EVS executable path resolution."""

    def test_encoder_path(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path)
        codec = EVSCodec(config=config)
        assert codec._encoder_path() == tmp_path / "evs" / "bin" / "EVS_cod"

    def test_decoder_path(self, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path)
        codec = EVSCodec(config=config)
        assert codec._decoder_path() == tmp_path / "evs" / "bin" / "EVS_dec"


class TestEVSEncodeErrors:
    """Tests for EVS encode error paths."""

    def test_encode_subprocess_failure(self, wav_16k: Path, tmp_path: Path) -> None:
        """Test that a failing encoder subprocess raises CodecError."""
        config = CodecConfig(cache_dir=tmp_path / "cache", temp_dir=tmp_path / "tmp")
        codec = EVSCodec(config=config)

        bin_dir = tmp_path / "cache" / "evs" / "bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "EVS_cod").write_text("#!/bin/sh\necho 'error' >&2\nexit 1")
        (bin_dir / "EVS_cod").chmod(0o755)

        with pytest.raises(CodecError, match="encoding failed"):
            codec.encode(wav_16k, 13.2, tmp_path / "out.evs")

    def test_encode_no_output_file(self, wav_16k: Path, tmp_path: Path) -> None:
        """Test that missing output file raises CodecError."""
        config = CodecConfig(cache_dir=tmp_path / "cache", temp_dir=tmp_path / "tmp")
        codec = EVSCodec(config=config)

        bin_dir = tmp_path / "cache" / "evs" / "bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "EVS_cod").write_text("#!/bin/sh\nexit 0")
        (bin_dir / "EVS_cod").chmod(0o755)

        output = tmp_path / "out.evs"
        with pytest.raises(CodecError, match="produced no output"):
            codec.encode(wav_16k, 13.2, output)


class TestEVSDecodeErrors:
    """Tests for EVS decode error paths."""

    def test_decode_missing_file(self, tmp_path: Path) -> None:
        """Test that decoding a missing file raises AudioFormatError."""
        config = CodecConfig(cache_dir=tmp_path / "cache")
        codec = EVSCodec(config=config)

        bin_dir = tmp_path / "cache" / "evs" / "bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "EVS_dec").write_text("#!/bin/sh\nexit 0")
        (bin_dir / "EVS_dec").chmod(0o755)

        with pytest.raises(AudioFormatError, match="Encoded file not found"):
            codec.decode(tmp_path / "nonexistent.evs")

    def test_decode_subprocess_failure(self, tmp_path: Path) -> None:
        """Test that a failing decoder subprocess raises CodecError."""
        config = CodecConfig(cache_dir=tmp_path / "cache", temp_dir=tmp_path / "tmp")
        codec = EVSCodec(config=config)

        bin_dir = tmp_path / "cache" / "evs" / "bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "EVS_dec").write_text("#!/bin/sh\necho 'error' >&2\nexit 1")
        (bin_dir / "EVS_dec").chmod(0o755)

        encoded = tmp_path / "input.evs"
        encoded.write_bytes(b"dummy")

        with pytest.raises(CodecError, match="decoding failed"):
            codec.decode(encoded, tmp_path / "out.wav")

    def test_decode_no_output_file(self, tmp_path: Path) -> None:
        """Test that missing decoder output raises CodecError."""
        config = CodecConfig(cache_dir=tmp_path / "cache", temp_dir=tmp_path / "tmp")
        codec = EVSCodec(config=config)

        bin_dir = tmp_path / "cache" / "evs" / "bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "EVS_dec").write_text("#!/bin/sh\nexit 0")
        (bin_dir / "EVS_dec").chmod(0o755)

        encoded = tmp_path / "input.evs"
        encoded.write_bytes(b"dummy")

        with pytest.raises(CodecError, match="produced no output"):
            codec.decode(encoded, tmp_path / "out.wav")

    def test_decode_invalid_sample_rate(self, tmp_path: Path) -> None:
        """Test that decoding with invalid sample rate raises AudioFormatError."""
        config = CodecConfig(cache_dir=tmp_path / "cache")
        codec = EVSCodec(config=config)

        bin_dir = tmp_path / "cache" / "evs" / "bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "EVS_dec").write_text("#!/bin/sh\nexit 0")
        (bin_dir / "EVS_dec").chmod(0o755)

        encoded = tmp_path / "input.evs"
        encoded.write_bytes(b"dummy")

        with pytest.raises(AudioFormatError, match="EVS decode supports"):
            codec.decode(encoded, tmp_path / "out.wav", sample_rate=22050)
