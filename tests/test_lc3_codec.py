"""Tests for LC3 codec wrapper with mocked subprocess."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from audio_codecs_suite.codecs.lc3 import LC3Codec
from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.options import LC3EncodeOptions
from audio_codecs_suite.exceptions import AudioFormatError, CodecError, CodecNotInstalledError


@pytest.fixture
def lc3(tmp_path: Path) -> LC3Codec:
    config = CodecConfig(cache_dir=tmp_path / "cache")
    codec = LC3Codec(config=config)
    codec._bin_dir.mkdir(parents=True, exist_ok=True)
    (codec._bin_dir / "elc3").write_text("#!/bin/sh\ntouch $2")
    (codec._bin_dir / "dlc3").write_text("#!/bin/sh\ntouch $2")
    return codec


@pytest.fixture
def wav_file(tmp_path: Path) -> Path:
    import wave

    wav = tmp_path / "test.wav"
    with wave.open(str(wav), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(b"\x00\x00" * 160)
    return wav


class TestLC3Encode:
    def test_not_installed(self, tmp_path: Path) -> None:
        codec = LC3Codec(config=CodecConfig(cache_dir=tmp_path / "cache"))
        with pytest.raises(CodecNotInstalledError):
            codec.encode(Path("/x.wav"), LC3EncodeOptions(bitrate=64.0))

    def test_input_not_found(self, lc3: LC3Codec) -> None:
        with pytest.raises(AudioFormatError):
            lc3.encode(Path("/nonexistent.wav"), LC3EncodeOptions(bitrate=64.0))

    @patch("audio_codecs_suite.codecs.lc3.subprocess.run")
    def test_encode_success(self, mock_run: MagicMock, lc3: LC3Codec, wav_file: Path, tmp_path: Path) -> None:
        out = tmp_path / "out.lc3"
        mock_run.return_value = MagicMock(returncode=0)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(b"\x00" * 100)
        result = lc3.encode(wav_file, LC3EncodeOptions(bitrate=64.0), output_path=out)
        assert result == out
        cmd = mock_run.call_args[0][0]
        assert "elc3" in cmd[0]
        assert "-b" in cmd
        assert "64000" in cmd  # 64 kbps = 64000 bps

    @patch("audio_codecs_suite.codecs.lc3.subprocess.run")
    def test_encode_auto_output(self, mock_run: MagicMock, lc3: LC3Codec, wav_file: Path) -> None:
        mock_run.return_value = MagicMock(returncode=0)
        # The auto output path is created by encode() — write to it in a side effect
        def _write_output(*args, **kwargs) -> MagicMock:
            cmd = args[0]
            Path(cmd[2]).parent.mkdir(parents=True, exist_ok=True)
            Path(cmd[2]).write_bytes(b"\x00" * 100)
            return MagicMock(returncode=0)
        mock_run.side_effect = _write_output
        result = lc3.encode(wav_file, LC3EncodeOptions(bitrate=32.0))
        assert result.suffix == ".lc3"

    @patch("audio_codecs_suite.codecs.lc3.subprocess.run")
    def test_encode_no_output_raises(self, mock_run: MagicMock, lc3: LC3Codec, wav_file: Path, tmp_path: Path) -> None:
        mock_run.return_value = MagicMock(returncode=0)
        with pytest.raises(CodecError, match="no output"):
            lc3.encode(wav_file, LC3EncodeOptions(bitrate=64.0), output_path=tmp_path / "missing.lc3")


class TestLC3Decode:
    def test_not_installed(self, tmp_path: Path) -> None:
        codec = LC3Codec(config=CodecConfig(cache_dir=tmp_path / "cache"))
        with pytest.raises(CodecNotInstalledError):
            codec.decode(Path("/x.lc3"))

    def test_input_not_found(self, lc3: LC3Codec) -> None:
        with pytest.raises(AudioFormatError):
            lc3.decode(Path("/nonexistent.lc3"))

    @patch("audio_codecs_suite.codecs.lc3.subprocess.run")
    def test_decode_success(self, mock_run: MagicMock, lc3: LC3Codec, tmp_path: Path) -> None:
        lc3_file = tmp_path / "test.lc3"
        lc3_file.write_bytes(b"\x00" * 100)
        out = tmp_path / "decoded.wav"
        mock_run.return_value = MagicMock(returncode=0)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(b"\x00" * 100)
        result = lc3.decode(lc3_file, output_path=out)
        assert result == out

    @patch("audio_codecs_suite.codecs.lc3.subprocess.run")
    def test_decode_no_output_raises(self, mock_run: MagicMock, lc3: LC3Codec, tmp_path: Path) -> None:
        lc3_file = tmp_path / "test.lc3"
        lc3_file.write_bytes(b"\x00" * 100)
        mock_run.return_value = MagicMock(returncode=0)
        with pytest.raises(CodecError, match="no output"):
            lc3.decode(lc3_file, output_path=tmp_path / "missing.wav")


class TestLC3Properties:
    def test_name(self) -> None:
        assert LC3Codec.name == "lc3"

    def test_default_bitrate(self) -> None:
        assert LC3Codec.default_bitrate == 64.0

    def test_supported_rates(self) -> None:
        assert 16000 in LC3Codec.supported_sample_rates
        assert 48000 in LC3Codec.supported_sample_rates
