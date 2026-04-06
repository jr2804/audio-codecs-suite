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
    read_raw_pcm,
    resample,
    to_int16,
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

    def test_read_preserves_channels(self, wav_16k: Path) -> None:
        data = read_audio(wav_16k)
        assert data.sample_rate == 16000
        assert data.channels == 1
        assert data.samples.ndim == 1
        assert data.is_mono

    def test_read_with_matching_target_sr(self, wav_16k: Path) -> None:
        data = read_audio(wav_16k, target_sr=16000)
        assert data.sample_rate == 16000

    def test_read_resamples_to_target_sr(self, wav_16k: Path) -> None:
        """Reading with a different target_sr should resample, not raise."""
        data = read_audio(wav_16k, target_sr=8000)
        assert data.sample_rate == 8000

    def test_read_missing_file(self, tmp_path: Path) -> None:
        with pytest.raises(AudioFormatError, match="File not found"):
            read_audio(tmp_path / "nonexistent.wav")


class TestReadRawPcm:
    """Tests for read_raw_pcm."""

    def test_read_mono_int16(self, tmp_path: Path) -> None:
        samples = np.array([100, -200, 300, -400], dtype=np.int16)
        pcm_path = tmp_path / "mono.raw"
        samples.tofile(str(pcm_path))

        data = read_raw_pcm(pcm_path, sample_rate=16000, channels=1, dtype="int16")
        assert data.channels == 1
        assert data.sample_rate == 16000
        assert len(data.samples) == 4

    def test_read_stereo_int16(self, tmp_path: Path) -> None:
        samples = np.array([100, 200, 300, 400, 500, 600], dtype=np.int16)
        pcm_path = tmp_path / "stereo.raw"
        samples.tofile(str(pcm_path))

        data = read_raw_pcm(pcm_path, sample_rate=16000, channels=2, dtype="int16")
        assert data.channels == 2
        assert data.samples.shape == (3, 2)

    def test_read_missing_file(self, tmp_path: Path) -> None:
        with pytest.raises(AudioFormatError, match="File not found"):
            read_raw_pcm(tmp_path / "nonexistent.raw", sample_rate=16000)


class TestResample:
    """Tests for resample function."""

    def test_same_rate_noop(self) -> None:
        samples = np.zeros(16000, dtype=np.float64)
        result = resample(samples, 16000, 16000)
        assert result is samples

    def test_downsample_mono(self) -> None:
        samples = np.zeros(16000, dtype=np.float64)
        result = resample(samples, 16000, 8000)
        assert len(result) == 8000

    def test_downsample_stereo(self) -> None:
        samples = np.zeros((16000, 2), dtype=np.float64)
        result = resample(samples, 16000, 8000)
        assert result.shape[0] == 8000
        assert result.shape[1] == 2


class TestToInt16:
    """Tests for to_int16 conversion."""

    def test_float_to_int16(self) -> None:
        samples = np.array([0.0, 0.5, -0.5, 1.0, -1.0], dtype=np.float64)
        result = to_int16(samples)
        assert result.dtype == np.int16
        assert result[0] == 0
        assert result[1] > 0
        assert result[2] < 0

    def test_clipping(self) -> None:
        samples = np.array([2.0, -2.0], dtype=np.float64)
        result = to_int16(samples)
        assert result[0] == 32767
        assert result[1] == -32768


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
