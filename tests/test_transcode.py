"""Tests for transcoding pipeline — mock-based but with real file writes."""

from __future__ import annotations

import struct
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pytest
import soundfile as sf

from audio_codecs_suite.transcode import TranscodePipeline


@pytest.fixture
def wav_file(tmp_path: Path) -> Path:
    path = tmp_path / "input.wav"
    samples = np.zeros(16000, dtype=np.float64)
    sf.write(str(path), samples, 16000)
    return path


def _make_mock_codec(tmp_path: Path) -> MagicMock:
    """Create a MagicMock codec that actually writes output files."""
    mock = MagicMock()
    mock.EncodeOptions = MagicMock(return_value=MagicMock())
    mock.DecodeOptions = MagicMock(return_value=MagicMock())

    def fake_encode(in_path: Path, opts: MagicMock, out_path: Path | None = None) -> Path:
        if out_path is None:
            out_path = tmp_path / "out.bin"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(b"encoded_data")
        return out_path

    def fake_decode(in_path: Path, out_path: Path | None = None, opts: MagicMock | None = None) -> Path:
        if out_path is None:
            out_path = tmp_path / "out.wav"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        # Write a minimal valid WAV header
        sample_rate = 16000
        data = np.zeros(1600, dtype=np.int16).tobytes()
        len(data) // 2
        with open(out_path, "wb") as f:
            f.write(b"RIFF")
            f.write(struct.pack("<I", 36 + len(data)))
            f.write(b"WAVE")
            f.write(b"fmt ")
            f.write(struct.pack("<I", 16))
            f.write(struct.pack("<H", 1))
            f.write(struct.pack("<H", 1))
            f.write(struct.pack("<I", sample_rate))
            f.write(struct.pack("<I", sample_rate * 2))
            f.write(struct.pack("<H", 2))
            f.write(struct.pack("<H", 16))
            f.write(b"data")
            f.write(struct.pack("<I", len(data)))
            f.write(data)
        return out_path

    mock.encode.side_effect = fake_encode
    mock.decode.side_effect = fake_decode
    return mock


def test_transcode_pipeline(wav_file: Path, tmp_path: Path) -> None:
    """Basic two-step transcoding."""
    pipeline = TranscodePipeline()
    pipeline.add_step("g7221", encode_opts={"bitrate": 24.0, "bandwidth": 7000})
    pipeline.add_step("g719", encode_opts={"bitrate": 64.0})
    output_path = tmp_path / "output.wav"

    with (
        patch("audio_codecs_suite.transcode.registry.get") as mock_get,
        patch("audio_codecs_suite.transcode.write_audio"),
        patch("audio_codecs_suite.transcode.read_audio") as mock_read,
    ):
        mock_read.return_value = MagicMock(
            samples=np.zeros(16000, dtype=np.float64),
            sample_rate=16000,
        )
        mock_codec = _make_mock_codec(tmp_path)

        def get_side(_name: str) -> MagicMock:
            return mock_codec

        mock_get.side_effect = get_side

        result = pipeline.transcode(wav_file, output_path)

    assert result == output_path
    assert result.exists()


def test_empty_pipeline(tmp_path: Path) -> None:
    """Pipeline with no steps should raise error."""
    pipeline = TranscodePipeline()
    input_path = tmp_path / "input.wav"
    input_path.touch()
    with pytest.raises(ValueError, match="No codecs added"):
        pipeline.transcode(input_path)


def test_invalid_codec() -> None:
    """Adding invalid codec should raise error."""
    pipeline = TranscodePipeline()
    with pytest.raises(ValueError, match="Unknown codec"):
        pipeline.add_step("invalid_codec")


def test_transcode_options(wav_file: Path, tmp_path: Path) -> None:
    """Pipeline with single step and options."""
    pipeline = TranscodePipeline()
    pipeline.add_step("g7221", encode_opts={"bitrate": 32.0, "bandwidth": 7000})
    output_path = tmp_path / "output.wav"

    with (
        patch("audio_codecs_suite.transcode.registry.get") as mock_get,
        patch("audio_codecs_suite.transcode.write_audio"),
        patch("audio_codecs_suite.transcode.read_audio") as mock_read,
    ):
        mock_read.return_value = MagicMock(
            samples=np.zeros(16000, dtype=np.float64),
            sample_rate=16000,
        )
        mock_codec = _make_mock_codec(tmp_path)
        mock_get.return_value = mock_codec

        result = pipeline.transcode(wav_file, output_path)

    assert result == output_path


def test_transcode_auto_output(wav_file: Path) -> None:
    """Transcode with no output_path adds _transcoded suffix."""
    pipeline = TranscodePipeline()
    pipeline.add_step("passthrough", encode_opts={"bitrate": 0.0})

    with (
        patch("audio_codecs_suite.transcode.registry.get") as mock_get,
        patch("audio_codecs_suite.transcode.write_audio"),
        patch("audio_codecs_suite.transcode.read_audio") as mock_read,
    ):
        mock_read.return_value = MagicMock(
            samples=np.zeros(16000, dtype=np.float64),
            sample_rate=16000,
        )
        mock_codec = _make_mock_codec(wav_file.parent)
        mock_get.return_value = mock_codec

        result = pipeline.transcode(wav_file)

    assert result.name == "input_transcoded.wav"


def test_transcode_nonexistent_codec(wav_file: Path, tmp_path: Path) -> None:
    """Codec registry returning None raises ValueError."""
    pipeline = TranscodePipeline()
    pipeline.add_step("passthrough", encode_opts={"bitrate": 0.0})

    with (
        patch("audio_codecs_suite.transcode.registry.get") as mock_get,
        patch("audio_codecs_suite.transcode.read_audio") as mock_read,
        patch("audio_codecs_suite.transcode.write_audio"),
    ):
        mock_read.return_value = MagicMock(
            samples=np.zeros(16000, dtype=np.float64),
            sample_rate=16000,
        )
        mock_get.return_value = None

        with pytest.raises(ValueError, match="Codec not found"):
            pipeline.transcode(wav_file, tmp_path / "out.wav")
