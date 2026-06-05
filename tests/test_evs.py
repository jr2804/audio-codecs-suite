"""Tests for the EVS codec wrapper."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest
from conftest import PLAT_DIR, plat_bin, write_fake_script

from audio_codecs_suite.codecs.evs import _KBPS_TO_BPS, _SR_TO_KHZ, EVSCodec
from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.options import EVSDecodeOptions, EVSEncodeOptions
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

    def test_not_installed_by_default(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "nonexistent-cache")
        codec = EVSCodec(config=config)
        assert not codec.is_installed

    def test_encode_raises_not_installed(self, wav_16k: Path, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "nonexistent-cache")
        codec = EVSCodec(config=config)
        with pytest.raises(CodecNotInstalledError, match="evs"):
            codec.encode(wav_16k, EVSEncodeOptions(bitrate=13.2))

    def test_decode_raises_not_installed(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "nonexistent-cache")
        codec = EVSCodec(config=config)
        dummy = tmp_dir / "test.evs"
        dummy.write_bytes(b"dummy")
        with pytest.raises(CodecNotInstalledError, match="evs"):
            codec.decode(dummy)


class TestEVSPaths:
    """Tests for EVS executable path resolution."""

    def test_encoder_file(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir)
        codec = EVSCodec(config=config)
        assert codec._encoder_file() == tmp_dir / f"evs/{PLAT_DIR}/bin/{plat_bin('EVS_cod')}"

    def test_decoder_file(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir)
        codec = EVSCodec(config=config)
        assert codec._decoder_file() == tmp_dir / f"evs/{PLAT_DIR}/bin/{plat_bin('EVS_dec')}"


class TestEVSEncodeErrors:
    """Tests for EVS encode error paths."""

    def test_encode_subprocess_failure(self, wav_16k: Path, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache", temp_dir=tmp_dir / "tmp")
        codec = EVSCodec(config=config)

        bin_dir = tmp_dir / f"cache/evs/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("EVS_cod")).write_text("fake")

        with patch("audio_codecs_suite.core.subprocess_codec.run_codec_command") as mock_run:
            mock_run.side_effect = CodecError("evs encoding failed")
            with pytest.raises(CodecError, match="encoding failed"):
                codec.encode(wav_16k, EVSEncodeOptions(bitrate=13.2), tmp_dir / "out.evs")

    def test_encode_no_output_file(self, wav_16k: Path, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache", temp_dir=tmp_dir / "tmp")
        codec = EVSCodec(config=config)

        bin_dir = tmp_dir / f"cache/evs/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("EVS_cod")).write_text("fake")

        with patch("audio_codecs_suite.core.subprocess_codec.run_codec_command"):
            output = tmp_dir / "out.evs"
            with pytest.raises(CodecError, match="produced no output"):
                codec.encode(wav_16k, EVSEncodeOptions(bitrate=13.2), output)

    def test_invalid_max_bandwidth(self) -> None:
        """Test that invalid max_bandwidth raises ValueError."""
        codec = EVSCodec()
        with pytest.raises(ValueError, match="Invalid max_bandwidth"):
            codec.encode_args(
                EVSEncodeOptions(bitrate=13.2, max_bandwidth="invalid"),
                Path("/in.raw"),
                Path("/out.evs"),
            )


class TestEVSDecodeErrors:
    """Tests for EVS decode error paths."""

    def test_decode_missing_file(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        codec = EVSCodec(config=config)

        bin_dir = tmp_dir / f"cache/evs/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("EVS_dec")).write_text("fake")

        with pytest.raises(AudioFormatError, match="Encoded file not found"):
            codec.decode(tmp_dir / "nonexistent.evs")

    def test_decode_subprocess_failure(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache", temp_dir=tmp_dir / "tmp")
        codec = EVSCodec(config=config)

        bin_dir = tmp_dir / f"cache/evs/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("EVS_dec")).write_text("fake")

        encoded = tmp_dir / "input.evs"
        encoded.write_bytes(b"dummy")

        with patch("audio_codecs_suite.core.subprocess_codec.run_codec_command") as mock_run:
            mock_run.side_effect = CodecError("evs decoding failed")
            with pytest.raises(CodecError, match="decoding failed"):
                codec.decode(encoded, tmp_dir / "out.wav")

    def test_decode_no_output_file(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache", temp_dir=tmp_dir / "tmp")
        codec = EVSCodec(config=config)

        bin_dir = tmp_dir / f"cache/evs/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("EVS_dec")).write_text("fake")

        encoded = tmp_dir / "input.evs"
        encoded.write_bytes(b"dummy")

        with patch("audio_codecs_suite.core.subprocess_codec.run_codec_command"):
            with pytest.raises(CodecError, match="produced no output"):
                codec.decode(encoded, tmp_dir / "out.wav")

    def test_decode_invalid_sample_rate(self, tmp_dir: Path) -> None:
        """Test that decoding with unsupported sample rate in options works (auto-selects)."""
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        codec = EVSCodec(config=config)

        bin_dir = tmp_dir / f"cache/evs/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("EVS_dec")).write_text("fake")

        encoded = tmp_dir / "input.evs"
        encoded.write_bytes(b"dummy")

        with patch("audio_codecs_suite.core.subprocess_codec.run_codec_command"):
            opts = EVSDecodeOptions(sample_rate=22050)
            with pytest.raises(CodecError, match="produced no output"):
                codec.decode(encoded, tmp_dir / "out.wav", opts=opts)


class TestEVSEncodeOptions:
    """Tests for EVS encode option building edge cases."""

    def test_dtx_with_sid_interval(self) -> None:
        """Test DTX with SID interval option."""
        codec = EVSCodec.__new__(EVSCodec)
        with patch.object(codec, "_encoder_file", return_value=Path("/bin/EVS_cod")):
            opts = EVSEncodeOptions(bitrate=13.2, dtx=True, dtx_sid_interval=100)
            args = codec.encode_args(opts, Path("/in.raw"), Path("/out.evs"))
            assert "-dtx" in args
            assert "100" in args

    def test_voip_mode(self) -> None:
        """Test VoIP mode flag."""
        codec = EVSCodec.__new__(EVSCodec)
        with patch.object(codec, "_encoder_file", return_value=Path("/bin/EVS_cod")):
            opts = EVSEncodeOptions(bitrate=13.2, voip_mode=True)
            args = codec.encode_args(opts, Path("/in.raw"), Path("/out.evs"))
            assert "-VOIP" in args

    def test_decode_mime_format(self) -> None:
        """Test MIME bitstream format option."""
        codec = EVSCodec.__new__(EVSCodec)
        with patch.object(codec, "_decoder_file", return_value=Path("/bin/EVS_dec")):
            opts = EVSDecodeOptions(bitstream_format="mime")
            args = codec.decode_args(Path("/in.evs"), Path("/out.raw"), opts=opts)
            assert "-mime" in args

    def test_decode_no_delay_compensation(self) -> None:
        """Test disable delay compensation flag."""
        codec = EVSCodec.__new__(EVSCodec)
        with patch.object(codec, "_decoder_file", return_value=Path("/bin/EVS_dec")):
            opts = EVSDecodeOptions(delay_compensation=False)
            args = codec.decode_args(Path("/in.evs"), Path("/out.raw"), opts=opts)
            assert "-no_delay_cmp" in args
