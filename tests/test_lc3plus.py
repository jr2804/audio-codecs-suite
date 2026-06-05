"""Tests for the LC3plus codec wrapper."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import PLAT_DIR, plat_bin, write_fake_script

from audio_codecs_suite.codecs.lc3plus import LC3PlusCodec
from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.options import LC3PlusEncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.exceptions import (
    AudioFormatError,
    CodecError,
    CodecNotInstalledError,
)


class TestLC3PlusCodecRegistration:
    """Tests for LC3plus codec registration."""

    def test_registered(self) -> None:
        codec = registry.get("lc3plus")
        assert isinstance(codec, LC3PlusCodec)

    def test_name(self) -> None:
        assert LC3PlusCodec.name == "lc3plus"

    def test_supported_bitrates(self) -> None:
        expected = (16.0, 24.0, 32.0, 48.0, 64.0, 96.0, 128.0)
        assert LC3PlusCodec.supported_bitrates == expected

    def test_supported_sample_rates(self) -> None:
        assert LC3PlusCodec.supported_sample_rates == (
            8000,
            16000,
            24000,
            32000,
            44100,
            48000,
        )


class TestLC3PlusBitrateValidation:
    """Tests for LC3plus bitrate validation."""

    def test_valid_bitrates(self) -> None:
        codec = LC3PlusCodec()
        for bitrate in LC3PlusCodec.supported_bitrates:
            codec.validate_bitrate(bitrate)

    def test_invalid_bitrate(self) -> None:
        codec = LC3PlusCodec()
        with pytest.raises(ValueError, match="Unsupported bitrate"):
            codec.validate_bitrate(999.0)


class TestLC3PlusSampleRateValidation:
    """Tests for LC3plus sample rate validation."""

    def test_valid_16khz(self) -> None:
        codec = LC3PlusCodec()
        codec.validate_sample_rate(16000)

    def test_valid_48khz(self) -> None:
        codec = LC3PlusCodec()
        codec.validate_sample_rate(48000)

    def test_invalid_22khz(self) -> None:
        codec = LC3PlusCodec()
        with pytest.raises(ValueError, match="Unsupported sample rate"):
            codec.validate_sample_rate(22050)


class TestLC3PlusNotInstalled:
    """Tests for LC3plus when the reference codec is not built."""

    def test_not_installed_by_default(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "nonexistent-cache")
        codec = LC3PlusCodec(config=config)
        assert not codec.is_installed

    def test_encode_raises_not_installed(self, wav_16k: Path, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "nonexistent-cache")
        codec = LC3PlusCodec(config=config)
        with pytest.raises(CodecNotInstalledError, match="lc3plus"):
            codec.encode(wav_16k, LC3PlusEncodeOptions(bitrate=64.0))

    def test_decode_raises_not_installed(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "nonexistent-cache")
        codec = LC3PlusCodec(config=config)
        dummy = tmp_dir / "test.lc3"
        dummy.write_bytes(b"dummy")
        with pytest.raises(CodecNotInstalledError, match="lc3plus"):
            codec.decode(dummy)


class TestLC3PlusPaths:
    """Tests for LC3plus executable path resolution."""

    def test_encoder_file(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir)
        codec = LC3PlusCodec(config=config)
        assert codec._encoder_file() == tmp_dir / f"lc3plus/{PLAT_DIR}/bin/{plat_bin('LC3plus')}"

    def test_decoder_file(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir)
        codec = LC3PlusCodec(config=config)
        assert codec._decoder_file() == tmp_dir / f"lc3plus/{PLAT_DIR}/bin/{plat_bin('LC3plus')}"

    def test_same_executable_for_encode_decode(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir)
        codec = LC3PlusCodec(config=config)
        assert codec._encoder_file() == codec._decoder_file()


class TestLC3PlusEncodeErrors:
    """Tests for LC3plus encode error paths."""

    def test_encode_passes_frame_duration(self, wav_16k: Path, tmp_dir: Path) -> None:
        """Encode command should include -frame_ms flag."""
        config = CodecConfig(cache_dir=tmp_dir / "cache", temp_dir=tmp_dir / "tmp")
        codec = LC3PlusCodec(config=config)

        bin_dir = tmp_dir / f"cache/lc3plus/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("LC3plus")).write_text("fake")

        captured_cmd: list[str] = []

        from unittest.mock import patch

        def capture_cmd(cmd, **kwargs):
            captured_cmd.extend(cmd)

        opts = LC3PlusEncodeOptions(bitrate=64.0, frame_duration_ms=5.0)
        with patch("audio_codecs_suite.codecs.lc3plus.run_codec_command", side_effect=capture_cmd):
            with pytest.raises(CodecError, match="produced no output"):
                codec.encode(wav_16k, opts, tmp_dir / "out.lc3")

        assert "-frame_ms" in captured_cmd
        assert "5.0" in captured_cmd

    def test_encode_subprocess_failure(self, wav_16k: Path, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache", temp_dir=tmp_dir / "tmp")
        codec = LC3PlusCodec(config=config)

        bin_dir = tmp_dir / f"cache/lc3plus/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("LC3plus")).write_text("fake")

        from unittest.mock import patch

        with patch("audio_codecs_suite.codecs.lc3plus.run_codec_command") as mock_run:
            mock_run.side_effect = CodecError("lc3plus encoding failed")
            with pytest.raises(CodecError, match="encoding failed"):
                codec.encode(wav_16k, LC3PlusEncodeOptions(bitrate=64.0), tmp_dir / "out.lc3")

    def test_encode_no_output_file(self, wav_16k: Path, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache", temp_dir=tmp_dir / "tmp")
        codec = LC3PlusCodec(config=config)

        bin_dir = tmp_dir / f"cache/lc3plus/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("LC3plus")).write_text("fake")

        from unittest.mock import patch

        with patch("audio_codecs_suite.codecs.lc3plus.run_codec_command"):
            output = tmp_dir / "out.lc3"
            with pytest.raises(CodecError, match="produced no output"):
                codec.encode(wav_16k, LC3PlusEncodeOptions(bitrate=64.0), output)


class TestLC3PlusDecodeErrors:
    """Tests for LC3plus decode error paths."""

    def test_decode_missing_file(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache")
        codec = LC3PlusCodec(config=config)

        bin_dir = tmp_dir / f"cache/lc3plus/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("LC3plus")).write_text("fake")

        with pytest.raises(AudioFormatError, match="Encoded file not found"):
            codec.decode(tmp_dir / "nonexistent.lc3")

    def test_decode_subprocess_failure(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache", temp_dir=tmp_dir / "tmp")
        codec = LC3PlusCodec(config=config)

        bin_dir = tmp_dir / f"cache/lc3plus/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("LC3plus")).write_text("fake")

        from unittest.mock import patch

        encoded = tmp_dir / "input.lc3"
        encoded.write_bytes(b"dummy")

        with patch("audio_codecs_suite.codecs.lc3plus.run_codec_command") as mock_run:
            mock_run.side_effect = CodecError("lc3plus decoding failed")
            with pytest.raises(CodecError, match="decoding failed"):
                codec.decode(encoded, tmp_dir / "out.wav")

    def test_decode_no_output_file(self, tmp_dir: Path) -> None:
        config = CodecConfig(cache_dir=tmp_dir / "cache", temp_dir=tmp_dir / "tmp")
        codec = LC3PlusCodec(config=config)

        bin_dir = tmp_dir / f"cache/lc3plus/{PLAT_DIR}/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / plat_bin("LC3plus")).write_text("fake")

        from unittest.mock import patch

        encoded = tmp_dir / "input.lc3"
        encoded.write_bytes(b"dummy")

        with patch("audio_codecs_suite.codecs.lc3plus.run_codec_command"):
            with pytest.raises(CodecError, match="produced no output"):
                codec.decode(encoded, tmp_dir / "out.wav")
