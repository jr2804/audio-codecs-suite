"""Tests for audio I/O module."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from audio_codecs_suite.exceptions import AudioFormatError
from audio_codecs_suite.io.audio import (
    AudioData,
    AudioInfo,
    generate_test_wav,
    read_audio,
    read_audio_info,
    write_audio,
)


class TestAudioInfo:
    """Tests for AudioInfo dataclass."""

    def test_fields(self) -> None:
        info = AudioInfo(sample_rate=16000, channels=1, frames=16000, subtype="PCM_16", duration=1.0)
        assert info.sample_rate == 16000
        assert info.channels == 1
        assert info.duration == 1.0


class TestAudioData:
    """Tests for AudioData dataclass."""

    def test_duration_mono(self) -> None:
        samples = np.zeros(16000, dtype=np.float64)
        data = AudioData(samples=samples, sample_rate=16000, channels=1)
        assert data.duration == 1.0
        assert data.is_mono

    def test_duration_stereo(self) -> None:
        samples = np.zeros((16000, 2), dtype=np.float64)
        data = AudioData(samples=samples, sample_rate=16000, channels=2)
        assert data.duration == 1.0
        assert not data.is_mono


class TestReadAudioInfo:
    """Tests for read_audio_info."""

    def test_valid_wav(self, wav_16k: Path) -> None:
        info = read_audio_info(wav_16k)
        assert info.sample_rate == 16000
        assert info.channels == 1
        assert info.subtype == "PCM_16"
        assert info.duration == pytest.approx(0.5, abs=0.01)

    def test_missing_file(self, tmp_path: Path) -> None:
        with pytest.raises(AudioFormatError, match="File not found"):
            read_audio_info(tmp_path / "nonexistent.wav")

    def test_invalid_file(self, tmp_path: Path) -> None:
        bad = tmp_path / "bad.wav"
        bad.write_text("not a wav")
        with pytest.raises(AudioFormatError):
            read_audio_info(bad)


class TestReadAudio:
    """Tests for read_audio."""

    def test_read_mono(self, wav_16k: Path) -> None:
        data = read_audio(wav_16k, mono=True)
        assert data.sample_rate == 16000
        assert data.channels == 1
        assert data.samples.ndim == 1
        assert data.is_mono

    def test_read_with_target_sr(self, wav_16k: Path) -> None:
        data = read_audio(wav_16k, target_sr=16000)
        assert data.sample_rate == 16000

    def test_read_wrong_target_sr(self, wav_16k: Path) -> None:
        with pytest.raises(AudioFormatError, match="Expected sample rate"):
            read_audio(wav_16k, target_sr=8000)

    def test_read_missing_file(self, tmp_path: Path) -> None:
        with pytest.raises(AudioFormatError, match="File not found"):
            read_audio(tmp_path / "nonexistent.wav")


class TestWriteAudio:
    """Tests for write_audio."""

    def test_write_and_read_roundtrip(self, tmp_path: Path) -> None:
        sr = 8000
        samples = np.sin(2 * np.pi * 440 * np.linspace(0, 1, sr, endpoint=False)).astype(np.float64)
        path = write_audio(tmp_path / "out.wav", samples, sr)

        assert path.exists()
        data = read_audio(path)
        assert data.sample_rate == sr
        np.testing.assert_allclose(data.samples, samples, atol=1e-4)

    def test_creates_parent_dirs(self, tmp_path: Path) -> None:
        samples = np.zeros(100, dtype=np.float64)
        path = write_audio(tmp_path / "nested" / "dir" / "out.wav", samples, 8000)
        assert path.exists()


class TestGenerateTestWav:
    """Tests for generate_test_wav."""

    def test_generates_valid_wav(self, tmp_path: Path) -> None:
        path = generate_test_wav(tmp_path / "test.wav", frequency=1000, duration=0.1, sample_rate=8000)
        assert path.exists()
        info = read_audio_info(path)
        assert info.sample_rate == 8000
        assert info.channels == 1
        assert info.duration == pytest.approx(0.1, abs=0.01)
