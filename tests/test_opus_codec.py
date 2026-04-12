"""Tests for Opus codec wrapper with mocked subprocess."""

from __future__ import annotations

import wave
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from audio_codecs_suite.codecs.opus import OpusCodec
from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.options import OpusEncodeOptions
from audio_codecs_suite.exceptions import AudioFormatError, CodecError, CodecNotInstalledError


@pytest.fixture
def opus(tmp_dir: Path) -> OpusCodec:
    config = CodecConfig(cache_dir=tmp_dir / "cache")
    codec = OpusCodec(config=config)
    codec._bin_dir.mkdir(parents=True, exist_ok=True)
    (codec._bin_dir / "opusenc").write_text("#!/bin/sh\ntouch $2")
    (codec._bin_dir / "opusdec").write_text("#!/bin/sh\ntouch $2")
    return codec


@pytest.fixture
def wav_file(tmp_dir: Path) -> Path:
    wav = tmp_dir / "test.wav"
    with wave.open(str(wav), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(48000)
        wf.writeframes(b"\x00\x00" * 480)
    return wav


class TestOpusEncode:
    def test_not_installed(self, tmp_dir: Path) -> None:
        codec = OpusCodec(config=CodecConfig(cache_dir=tmp_dir / "cache"))
        with pytest.raises(CodecNotInstalledError):
            codec.encode(Path("/x.wav"), OpusEncodeOptions(bitrate=64.0))

    def test_input_not_found(self, opus: OpusCodec) -> None:
        with pytest.raises(AudioFormatError):
            opus.encode(Path("/nonexistent.wav"), OpusEncodeOptions(bitrate=64.0))

    @patch("audio_codecs_suite.codecs.opus.subprocess.run")
    def test_encode_success(self, mock_run: MagicMock, opus: OpusCodec, wav_file: Path, tmp_dir: Path) -> None:
        out = tmp_dir / "out.opus"

        def _create_output(cmd: list[str], **kw) -> MagicMock:
            # opusenc: input is cmd[3], output is cmd[4]
            Path(cmd[4]).write_bytes(b"\x00" * 100)
            return MagicMock(returncode=0)

        mock_run.side_effect = _create_output

        result = opus.encode(wav_file, OpusEncodeOptions(bitrate=64.0), output_file=out)
        assert result == out
        cmd = mock_run.call_args[0][0]
        assert "opusenc" in cmd[0]
        assert "--bitrate" in cmd
        assert "64.0" in cmd  # kbps, not bps

    @patch("audio_codecs_suite.codecs.opus.subprocess.run")
    def test_encode_auto_output(self, mock_run: MagicMock, opus: OpusCodec, wav_file: Path) -> None:
        def _create_output(cmd: list[str], **kw) -> MagicMock:
            # Auto-output is cmd[-1] (last positional arg)
            Path(cmd[-1]).write_bytes(b"\x00" * 100)
            return MagicMock(returncode=0)

        mock_run.side_effect = _create_output
        result = opus.encode(wav_file, OpusEncodeOptions(bitrate=32.0))
        assert result.suffix == ".opus"

    @patch("audio_codecs_suite.codecs.opus.subprocess.run")
    def test_encode_no_output_raises(self, mock_run: MagicMock, opus: OpusCodec, wav_file: Path, tmp_dir: Path) -> None:
        mock_run.return_value = MagicMock(returncode=0)
        with pytest.raises(CodecError, match="no output"):
            opus.encode(wav_file, OpusEncodeOptions(bitrate=64.0), output_file=tmp_dir / "missing.opus")


class TestOpusDecode:
    def test_not_installed(self, tmp_dir: Path) -> None:
        codec = OpusCodec(config=CodecConfig(cache_dir=tmp_dir / "cache"))
        with pytest.raises(CodecNotInstalledError):
            codec.decode(Path("/x.opus"))

    def test_input_not_found(self, opus: OpusCodec) -> None:
        with pytest.raises(AudioFormatError):
            opus.decode(Path("/nonexistent.opus"))

    @patch("audio_codecs_suite.codecs.opus.subprocess.run")
    def test_decode_success(self, mock_run: MagicMock, opus: OpusCodec, tmp_dir: Path) -> None:
        opus_file = tmp_dir / "test.opus"
        opus_file.write_bytes(b"\x00" * 100)
        out = tmp_dir / "decoded.wav"

        def _create_output(cmd: list[str], **kw) -> MagicMock:
            Path(cmd[2]).write_bytes(b"\x00" * 100)
            return MagicMock(returncode=0)

        mock_run.side_effect = _create_output

        result = opus.decode(opus_file, output_file=out)
        assert result == out

    @patch("audio_codecs_suite.codecs.opus.subprocess.run")
    def test_decode_auto_output(self, mock_run: MagicMock, opus: OpusCodec, tmp_dir: Path) -> None:
        opus_file = tmp_dir / "test.opus"
        opus_file.write_bytes(b"\x00" * 100)

        def _create_output(cmd: list[str], **kw) -> MagicMock:
            Path(cmd[-1]).write_bytes(b"\x00" * 100)
            return MagicMock(returncode=0)

        mock_run.side_effect = _create_output
        result = opus.decode(opus_file)
        assert result.suffix == ".wav"

    @patch("audio_codecs_suite.codecs.opus.subprocess.run")
    def test_decode_no_output_raises(self, mock_run: MagicMock, opus: OpusCodec, tmp_dir: Path) -> None:
        opus_file = tmp_dir / "test.opus"
        opus_file.write_bytes(b"\x00" * 100)
        mock_run.return_value = MagicMock(returncode=0)
        with pytest.raises(CodecError, match="no output"):
            opus.decode(opus_file, output_file=tmp_dir / "missing.wav")


class TestOpusProperties:
    def test_name(self) -> None:
        assert OpusCodec.name == "opus"

    def test_multi_channel_support(self) -> None:
        assert OpusCodec.default_bitrate == 64.0
        assert 48000 in OpusCodec.supported_sample_rates
