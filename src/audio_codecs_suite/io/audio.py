"""Audio I/O utilities for reading, writing, and converting audio files.

All file I/O uses ``soundfile`` exclusively. RAW/PCM headerless files
require explicit parameters (sample rate, channels, bit depth).
Resampling uses ``soxr`` (SoX Resampler) when the source sample rate
doesn't match the target.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf
import soxr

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
        samples: Audio samples as numpy array. Shape is ``(frames,)`` for
            mono or ``(frames, channels)`` for multi-channel. Always float64.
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


def read_audio_info(audio_file: Path) -> AudioInfo:
    """Read metadata from an audio file without loading samples.

    Args:
        audio_file: Path to the audio file.

    Returns:
        ``AudioInfo`` with file metadata.

    Raises:
        AudioFormatError: If the file cannot be read.
    """
    audio_file = Path(audio_file)
    if not audio_file.is_file():
        raise AudioFormatError(str(audio_file), "File not found")

    try:
        info = sf.info(str(audio_file))
    except Exception as exc:
        raise AudioFormatError(str(audio_file), str(exc)) from exc

    return AudioInfo(
        sample_rate=int(info.samplerate),
        channels=info.channels,
        frames=info.frames,
        subtype=info.subtype,
        duration=info.duration,
    )


def read_audio(
    audio_file: Path,
    target_sr: int | None = None,
) -> AudioData:
    """Read audio from a file, preserving all channels.

    If ``target_sr`` is set and differs from the file's sample rate,
    the audio is resampled using ``soxr``.

    Args:
        audio_file: Path to the audio file.
        target_sr: If set, resample to this rate if needed.

    Returns:
        ``AudioData`` with samples and metadata.

    Raises:
        AudioFormatError: If the file cannot be read or format is invalid.
    """
    audio_file = Path(audio_file)
    if not audio_file.is_file():
        raise AudioFormatError(str(audio_file), "File not found")

    try:
        samples, sr = sf.read(str(audio_file), always_2d=False)
    except Exception as exc:
        raise AudioFormatError(str(audio_file), str(exc)) from exc

    channels = 1
    if samples.ndim == 2:
        channels = samples.shape[1]

    samples = samples.astype(np.float64)

    if target_sr is not None and sr != target_sr:
        samples = resample(samples, sr, target_sr)
        sr = target_sr

    return AudioData(samples=samples, sample_rate=int(sr), channels=channels)


def read_raw_pcm(
    pcm_file: Path,
    sample_rate: int,
    channels: int = 1,
    dtype: str = "int16",
) -> AudioData:
    """Read a raw PCM (headerless) audio file.

    Args:
        pcm_file: Path to the raw PCM file.
        sample_rate: Sample rate in Hz.
        channels: Number of audio channels.
        dtype: Numpy dtype string (e.g. 'int16', 'float32').

    Returns:
        ``AudioData`` with samples and metadata.

    Raises:
        AudioFormatError: If the file cannot be read.
    """
    pcm_file = Path(pcm_file)
    if not pcm_file.is_file():
        raise AudioFormatError(str(pcm_file), "File not found")

    try:
        samples = np.fromfile(str(pcm_file), dtype=dtype)
    except Exception as exc:
        raise AudioFormatError(str(pcm_file), str(exc)) from exc

    samples = samples.astype(np.float64)

    if channels > 1:
        if len(samples) % channels != 0:
            msg = f"PCM data length {len(samples)} not divisible by {channels} channels"
            raise AudioFormatError(str(pcm_file), msg)
        samples = samples.reshape(-1, channels)

    return AudioData(samples=samples, sample_rate=sample_rate, channels=channels)


def write_audio(
    output_file: Path,
    samples: np.ndarray,
    sample_rate: int,
    subtype: str = "PCM_16",
) -> Path:
    """Write audio samples to a WAV file.

    Args:
        output_file: Output file path.
        samples: Audio samples as numpy array.
        sample_rate: Sample rate in Hz.
        subtype: Soundfile subtype (e.g. 'PCM_16', 'PCM_24').

    Returns:
        Path to the written file.
    """
    output_file = Path(output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(output_file), samples, sample_rate, subtype=subtype)
    return output_file


def resample(
    samples: np.ndarray,
    from_sr: int,
    to_sr: int,
) -> np.ndarray:
    """Resample audio using soxr (SoX Resampler).

    Args:
        samples: Audio samples as numpy array. Shape ``(frames,)`` or
            ``(frames, channels)``.
        from_sr: Source sample rate in Hz.
        to_sr: Target sample rate in Hz.

    Returns:
        Resampled audio array with the same shape convention.
    """
    if from_sr == to_sr:
        return samples

    return soxr.resample(samples, from_sr, to_sr)


def to_int16(samples: np.ndarray) -> np.ndarray:
    """Convert float64 samples to int16, clipping to valid range.

    Args:
        samples: Audio samples as float64 numpy array.

    Returns:
        Int16 samples, same shape.
    """
    return np.clip(samples * 32767, -32768, 32767).astype(np.int16)


def generate_test_wav(
    output_file: Path,
    frequency: float = 440.0,
    duration: float = 1.0,
    sample_rate: int = 16000,
    amplitude: float = 0.5,
) -> Path:
    """Generate a sine wave test WAV file.

    Args:
        output_file: Output file path.
        frequency: Frequency of the sine wave in Hz.
        duration: Duration in seconds.
        sample_rate: Sample rate in Hz.
        amplitude: Amplitude (0.0 to 1.0).

    Returns:
        Path to the generated file.
    """
    t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
    samples = (amplitude * np.sin(2 * np.pi * frequency * t)).astype(np.float64)
    return write_audio(output_file, samples, sample_rate)
