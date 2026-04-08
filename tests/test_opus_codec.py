"""Tests for Opus codec wrapper with mocked subprocess."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from audio_codecs_suite.codecs.opus import OpusCodec
from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.options import OpusEncodeOptions
from audio_codecs_suite.exceptions import AudioFormatError, CodecError, CodecNotInstalledError


@pytest.fixture
def opus(tmp_path: Path) -> OpusCodec:
    config = CodecConfig(cache_dir=tmp_path / "cache")
    codec = OpusCodec(config=config)
    codec._bin_dir.mkdir(parents=True, exist_ok=True)
    (codec._bin_dir / "opusenc").write_text("#!/bin/sh\ntouch $2")
    (codec._bin_dir / "opusdec").write_text("#!/bin/sh\ntouch $2")
    return codec


@pytest.fixture
def wav_file(tmp_path: Path) -> Path:
    import wave

    wav = tmp_path / "test.wav"
    with wave.open(str(wav), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(48000)
        wf.writeframes(b"\x00\x00" * 480)
    return wav


class TestOpusEncode:
    def test_not_installed(self, tmp_path: Path) -> None:
        codec = OpusCodec(config=CodecConfig(cache_dir=tmp_path / "cache"))
        with pytest.raises(CodecNotInstalledError):
            codec.encode(Path("/x.wav"), OpusEncodeOptions(bitrate=64.0))

    def test_input_not_found(self, opus: OpusCodec) -> None:
        with pytest.raises(AudioFormatError):
            opus.encode(Path("/nonexistent.wav"), OpusEncodeOptions(bitrate=64.0))

    @patch("audio_codecs_suite.codecs.opus.run_codec_command")
    def test_encode_success(self, mock_run: MagicMock, opus: OpusCodec, wav_file: Path, tmp_path: Path) -> None:
        out = tmp_path / "out.opus"

        def _side_effect(cmd: list[str], **kw) -> None:
            Path(cmd[4]).write_bytes(b"\x00" * 100)

        mock_run.side_effect = _side_effect
        result = opus.encode(wav_file, OpusEncodeOptions(bitrate=64.0), output_path=out)
        assert result == out
        cmd = mock_run.call_args[0][0]
        assert "opusenc" in cmd[0]
        assert "--bitrate" in cmd
        assert "64000" in cmd

    @patch("audio_codecs_suite.codecs.opus.run_codec_command")
    def test_encode_auto_output(self, mock_run: MagicMock, opus: OpusCodec, wav_file: Path) -> None:
        def _side_effect(cmd: list[str], **kw) -> None:
            Path(cmd[4]).write_bytes(b"\x00" * 100)

        mock_run.side_effect = _side_effect
        result = opus.encode(wav_file, OpusEncodeOptions(bitrate=32.0))
        assert result.suffix == ".opus"

    @patch("audio_codecs_suite.codecs.opus.run_codec_command")
    def test_encode_no_output_raises(self, mock_run: MagicMock, opus: OpusCodec, wav_file: Path, tmp_path: Path) -> None:
        mock_run.return_value = None
        with pytest.raises(CodecError, match="no output"):
            opus.encode(wav_file, OpusEncodeOptions(bitrate=64.0), output_path=tmp_path / "missing.opus")


class TestOpusDecode:
    def test_not_installed(self, tmp_path: Path) -> None:
        codec = OpusCodec(config=CodecConfig(cache_dir=tmp_path / "cache"))
        with pytest.raises(CodecNotInstalledError):
            codec.decode(Path("/x.opus"))

    def test_input_not_found(self, opus: OpusCodec) -> None:
        with pytest.raises(AudioFormatError):
            opus.decode(Path("/nonexistent.opus"))

    @patch("audio_codecs_suite.codecs.opus.run_codec_command")
    def test_decode_success(self, mock_run: MagicMock, opus: OpusCodec, tmp_path: Path) -> None:
        opus_file = tmp_path / "test.opus"
        opus_file.write_bytes(b"\x00" * 100)
        out = tmp_path / "decoded.wav"

        def _side_effect(cmd: list[str], **kw) -> None:
            Path(cmd[2]).write_bytes(b"\x00" * 100)

        mock_run.side_effect = _side_effect
        result = opus.decode(opus_file, output_path=out)
        assert result == out

    @patch("audio_codecs_suite.codecs.opus.run_codec_command")
    def test_decode_auto_output(self, mock_run: MagicMock, opus: OpusCodec, tmp_path: Path) -> None:
        opus_file = tmp_path / "test.opus"
        opus_file.write_bytes(b"\x00" * 100)

        def _side_effect(cmd: list[str], **kw) -> None:
            Path(cmd[2]).write_bytes(b"\x00" * 100)

        mock_run.side_effect = _side_effect
        result = opus.decode(opus_file)
        assert result.suffix == ".wav"

    @patch("audio_codecs_suite.codecs.opus.run_codec_command")
    def test_decode_no_output_raises(self, mock_run: MagicMock, opus: OpusCodec, tmp_path: Path) -> None:
        opus_file = tmp_path / "test.opus"
        opus_file.write_bytes(b"\x00" * 100)
        mock_run.return_value = None
        with pytest.raises(CodecError, match="no output"):
            opus.decode(opus_file, output_path=tmp_path / "missing.wav")


class TestOpusProperties:
    def test_name(self) -> None:
        assert OpusCodec.name == "opus"

    def test_multi_channel_support(self) -> None:
        assert OpusCodec.default_bitrate == 64.0
        assert 48000 in OpusCodec.supported_sample_rates
