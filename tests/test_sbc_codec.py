"""Tests for SBC codec wrapper with mocked subprocess."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from audio_codecs_suite.codecs.sbc import SBCCodec, _bitrate_to_bitpool
from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.options import SBCEncodeOptions
from audio_codecs_suite.exceptions import AudioFormatError, CodecNotInstalledError


@pytest.fixture
def sbc(tmp_path: Path) -> SBCCodec:
    """SBC codec with fake bin directory."""
    config = CodecConfig(cache_dir=tmp_path / "cache")
    codec = SBCCodec(config=config)
    # Create fake encoder/decoder
    codec._bin_dir.mkdir(parents=True, exist_ok=True)
    (codec._bin_dir / "esbc").write_text("#!/bin/sh\ntouch $2")
    (codec._bin_dir / "dsbc").write_text("#!/bin/sh\ntouch $2")
    return codec


@pytest.fixture
def wav_file(tmp_path: Path) -> Path:
    """Minimal WAV file."""
    import wave

    wav = tmp_path / "test.wav"
    with wave.open(str(wav), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(b"\x00\x00" * 160)
    return wav


class TestSBCBitpoolMapping:
    def test_known_bitrates(self) -> None:
        assert _bitrate_to_bitpool(64.0) == 26
        assert _bitrate_to_bitpool(128.0) == 50
        assert _bitrate_to_bitpool(345.0) == 128

    def test_unknown_bitrate_fallback(self) -> None:
        assert _bitrate_to_bitpool(100.0) == int(100.0 * 0.4)


class TestSBCEncode:
    def test_encode_not_installed(self, tmp_path: Path) -> None:
        codec = SBCCodec(config=CodecConfig(cache_dir=tmp_path / "cache"))
        with pytest.raises(CodecNotInstalledError):
            codec.encode(tmp_path / "x.wav", SBCEncodeOptions(bitrate=128.0))

    def test_encode_input_not_found(self, sbc: SBCCodec) -> None:
        with pytest.raises(AudioFormatError):
            sbc.encode(Path("/nonexistent.wav"), SBCEncodeOptions(bitrate=128.0))

    @patch("audio_codecs_suite.codecs.sbc.run_codec_command")
    def test_encode_standard(self, mock_run: MagicMock, sbc: SBCCodec, wav_file: Path, tmp_path: Path) -> None:
        out = tmp_path / "out.sbc"

        def _side_effect(cmd: list[str], **kw) -> None:
            # cmd[-1] is output path for sbc (2nd positional arg)
            Path(cmd[2]).write_bytes(b"\x00" * 100)

        mock_run.side_effect = _side_effect
        result = sbc.encode(wav_file, SBCEncodeOptions(bitrate=128.0), output_path=out)
        assert result == out
        mock_run.assert_called_once()
        cmd = mock_run.call_args[0][0]
        assert "esbc" in cmd[0]
        assert "-b" in cmd

    @patch("audio_codecs_suite.codecs.sbc.run_codec_command")
    def test_encode_msbc(self, mock_run: MagicMock, sbc: SBCCodec, wav_file: Path, tmp_path: Path) -> None:
        out = tmp_path / "out.sbc"

        def _side_effect(cmd: list[str], **kw) -> None:
            Path(cmd[2]).write_bytes(b"\x00" * 100)

        mock_run.side_effect = _side_effect
        result = sbc.encode(wav_file, SBCEncodeOptions(bitrate=64.0, msbc=True), output_path=out)
        assert result == out
        cmd = mock_run.call_args[0][0]
        assert "-B" in cmd  # blocks
        assert "-s" in cmd  # subbands
        assert "-b" in cmd  # bitpool

    @patch("audio_codecs_suite.codecs.sbc.run_codec_command")
    def test_encode_with_sample_rate(self, mock_run: MagicMock, sbc: SBCCodec, wav_file: Path, tmp_path: Path) -> None:
        out = tmp_path / "out.sbc"

        def _side_effect(cmd: list[str], **kw) -> None:
            Path(cmd[2]).write_bytes(b"\x00" * 100)

        mock_run.side_effect = _side_effect
        # sample_rate in options is informational; encoder reads it from WAV header
        sbc.encode(wav_file, SBCEncodeOptions(bitrate=128.0, sample_rate=48000), output_path=out)
        cmd = mock_run.call_args[0][0]
        assert "-b" in cmd  # bitpool always present

    @patch("audio_codecs_suite.codecs.sbc.run_codec_command")
    def test_encode_auto_output_path(self, mock_run: MagicMock, sbc: SBCCodec, wav_file: Path) -> None:
        def _side_effect(cmd: list[str], **kw) -> None:
            Path(cmd[2]).write_bytes(b"\x00" * 100)

        mock_run.side_effect = _side_effect
        result = sbc.encode(wav_file, SBCEncodeOptions(bitrate=128.0))
        assert result.suffix == ".sbc"

    @patch("audio_codecs_suite.codecs.sbc.run_codec_command")
    def test_encode_no_output_raises(self, mock_run: MagicMock, sbc: SBCCodec, wav_file: Path, tmp_path: Path) -> None:
        mock_run.return_value = None  # subprocess runs but no output created
        from audio_codecs_suite.exceptions import CodecError

        with pytest.raises(CodecError, match="no output"):
            sbc.encode(wav_file, SBCEncodeOptions(bitrate=128.0), output_path=tmp_path / "missing.sbc")


class TestSBCDecode:
    def test_decode_not_installed(self, tmp_path: Path) -> None:
        codec = SBCCodec(config=CodecConfig(cache_dir=tmp_path / "cache"))
        with pytest.raises(CodecNotInstalledError):
            codec.decode(Path("/x.sbc"))

    def test_decode_input_not_found(self, sbc: SBCCodec) -> None:
        with pytest.raises(AudioFormatError):
            sbc.decode(Path("/nonexistent.sbc"))

    @patch("audio_codecs_suite.codecs.sbc.run_codec_command")
    def test_decode_success(self, mock_run: MagicMock, sbc: SBCCodec, tmp_path: Path) -> None:
        sbc_file = tmp_path / "test.sbc"
        sbc_file.write_bytes(b"\x00" * 100)
        out = tmp_path / "decoded.wav"

        def _side_effect(cmd: list[str], **kw) -> None:
            Path(cmd[2]).write_bytes(b"\x00" * 100)

        mock_run.side_effect = _side_effect
        result = sbc.decode(sbc_file, output_path=out)
        assert result == out

    @patch("audio_codecs_suite.codecs.sbc.run_codec_command")
    def test_decode_auto_output_path(self, mock_run: MagicMock, sbc: SBCCodec, tmp_path: Path) -> None:
        sbc_file = tmp_path / "test.sbc"
        sbc_file.write_bytes(b"\x00" * 100)

        def _side_effect(cmd: list[str], **kw) -> None:
            Path(cmd[2]).write_bytes(b"\x00" * 100)

        mock_run.side_effect = _side_effect
        result = sbc.decode(sbc_file)
        assert result.suffix == ".wav"

    @patch("audio_codecs_suite.codecs.sbc.run_codec_command")
    def test_decode_no_output_raises(self, mock_run: MagicMock, sbc: SBCCodec, tmp_path: Path) -> None:
        sbc_file = tmp_path / "test.sbc"
        sbc_file.write_bytes(b"\x00" * 100)
        mock_run.return_value = None

        from audio_codecs_suite.exceptions import CodecError

        with pytest.raises(CodecError, match="no output"):
            sbc.decode(sbc_file, output_path=tmp_path / "missing.wav")


class TestSBCProperties:
    def test_default_bitrate(self) -> None:
        assert SBCCodec.default_bitrate == 128.0

    def test_supported_sample_rates(self) -> None:
        assert 16000 in SBCCodec.supported_sample_rates
        assert 44100 in SBCCodec.supported_sample_rates

    def test_name(self) -> None:
        assert SBCCodec.name == "sbc"

    def test_extension(self) -> None:
        assert SBCCodec.default_extension == ".sbc"
