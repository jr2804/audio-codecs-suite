"""Audio I/O utilities for WAV file reading and writing."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf

from audio_codecs_suite.exceptions import AudioFormatError


@dataclass(frozen=True)
class AudioInfo:
    """Metadata about an audio file.

    Attributes:
        sample_rate: Sample rate in Hz.
        channels: Number of audio channels.
        frames: Total number of frames (samples per channel).
        subtype: Soundfile subtype string (e.g. 'PCM_16').
        duration: Duration in seconds.
    """

    sample_rate: int
    channels: int
    frames: int
    subtype: str
    duration: float


@dataclass(frozen=True)
class AudioData:
    """Audio signal data with metadata.

    Attributes:
        samples: Audio samples as numpy array (shape: frames or frames x channels).
        sample_rate: Sample rate in Hz.
        channels: Number of audio channels.
    """

    samples: np.ndarray
    sample_rate: int
    channels: int

    @property
    def duration(self) -> float:
        """Duration in seconds."""
        return self.samples.shape[0] / self.sample_rate

    @property
    def is_mono(self) -> bool:
        """Whether the audio is mono (single channel)."""
        return self.channels == 1


def read_audio_info(path: Path) -> AudioInfo:
    """Read metadata from a WAV file without loading samples.

    Args:
        path: Path to the audio file.

    Returns:
        ``AudioInfo`` with file metadata.

    Raises:
        AudioFormatError: If the file cannot be read.
    """
    path = Path(path)
    if not path.is_file():
        raise AudioFormatError(str(path), "File not found")

    try:
        info = sf.info(str(path))
    except Exception as exc:
        raise AudioFormatError(str(path), str(exc)) from exc

    return AudioInfo(
        sample_rate=int(info.samplerate),
        channels=info.channels,
        frames=info.frames,
        subtype=info.subtype,
        duration=info.duration,
    )


def read_audio(path: Path, mono: bool = True, target_sr: int | None = None) -> AudioData:
    """Read audio from a WAV file.

    Args:
        path: Path to the audio file.
        mono: If True, convert to mono by averaging channels.
        target_sr: If set, validate that the file matches this sample rate.

    Returns:
        ``AudioData`` with samples and metadata.

    Raises:
        AudioFormatError: If the file cannot be read or format is invalid.
    """
    path = Path(path)
    if not path.is_file():
        raise AudioFormatError(str(path), "File not found")

    try:
        samples, sr = sf.read(str(path), always_2d=False)
    except Exception as exc:
        raise AudioFormatError(str(path), str(exc)) from exc

    if target_sr is not None and sr != target_sr:
        raise AudioFormatError(
            str(path),
            f"Expected sample rate {target_sr}, got {sr}",
        )

    channels = 1
    if samples.ndim == 2:
        channels = samples.shape[1]
        if mono:
            samples = samples.mean(axis=1)
            channels = 1

    return AudioData(
        samples=samples.astype(np.float64),
        sample_rate=int(sr),
        channels=channels,
    )


def write_audio(
    path: Path,
    samples: np.ndarray,
    sample_rate: int,
    subtype: str = "PCM_16",
) -> Path:
    """Write audio samples to a WAV file.

    Args:
        path: Output file path.
        samples: Audio samples as numpy array.
        sample_rate: Sample rate in Hz.
        subtype: Soundfile subtype (e.g. 'PCM_16', 'PCM_24').

    Returns:
        Path to the written file.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    sf.write(str(path), samples, sample_rate, subtype=subtype)
    return path


def generate_test_wav(
    path: Path,
    frequency: float = 440.0,
    duration: float = 1.0,
    sample_rate: int = 16000,
    amplitude: float = 0.5,
) -> Path:
    """Generate a sine wave test WAV file.

    Args:
        path: Output file path.
        frequency: Frequency of the sine wave in Hz.
        duration: Duration in seconds.
        sample_rate: Sample rate in Hz.
        amplitude: Amplitude (0.0 to 1.0).

    Returns:
        Path to the generated file.
    """
    t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
    samples = (amplitude * np.sin(2 * np.pi * frequency * t)).astype(np.float64)
    return write_audio(path, samples, sample_rate)
