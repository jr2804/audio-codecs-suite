"""Pytest configuration and fixtures for Audio Codecs Suite."""

from __future__ import annotations

from pathlib import Path

import sys

import pytest

from audio_codecs_suite.io.audio import generate_test_wav
from audio_codecs_suite.setup.platform import detect_platform, exe_name

_test_dir = Path(__file__).parent
_data_dir = _test_dir / "data"

PLAT_DIR = detect_platform().dir_name


def plat_bin(name: str) -> str:
    """Return platform-aware binary name (with .exe on Windows)."""
    return exe_name(name)


def write_fake_script(path: Path, *, exit_code: int = 0, stderr_msg: str = "") -> None:
    """Write a cross-platform fake executable script.

    On Windows, creates a .bat file. On Unix, creates a shell script.
    """
    path = Path(path)
    if path.suffix == "":
        path = path.with_suffix(".exe" if sys.platform == "win32" else ".sh")

    if sys.platform == "win32":
        lines = ["@echo off"]
        if stderr_msg:
            lines.append(f"echo {stderr_msg} 1>&2")
        lines.append(f"exit /b {exit_code}")
        path.write_text("\n".join(lines))
    else:
        lines = ["#!/bin/sh"]
        if stderr_msg:
            lines.append(f"echo '{stderr_msg}' >&2")
        lines.append(f"exit {exit_code}")
        path.write_text("\n".join(lines))
        path.chmod(0o755)


@pytest.fixture
def tmp_dir(tmp_path: Path) -> Path:
    """Alias for pytest's tmp_path with _dir naming convention."""
    return tmp_path


@pytest.fixture(scope="session")
def data_dir() -> Path:
    """Return the path to the test data directory."""
    _data_dir.mkdir(exist_ok=True)
    return _data_dir


@pytest.fixture(scope="session")
def wav_8k(data_dir: Path) -> Path:
    """Create a test WAV file at 8 kHz mono."""
    path = data_dir / "test_8k.wav"
    if not path.exists():
        generate_test_wav(path, frequency=440.0, duration=0.5, sample_rate=8000)
    return path


@pytest.fixture(scope="session")
def wav_16k(data_dir: Path) -> Path:
    """Create a test WAV file at 16 kHz mono."""
    path = data_dir / "test_16k.wav"
    if not path.exists():
        generate_test_wav(path, frequency=440.0, duration=0.5, sample_rate=16000)
    return path
