"""Tests for __main__ entry point and __about__ fallback paths."""

from __future__ import annotations

import subprocess
import sys


def test_main_entry_point() -> None:
    """Python -m audio_codecs_suite should invoke CLI."""
    result = subprocess.run(
        [sys.executable, "-m", "audio_codecs_suite", "--help"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=10,
        check=False,
    )
    assert result.returncode == 0
    assert "Usage" in result.stdout or "usage" in result.stdout.lower()


def test_main_version() -> None:
    """Python -m audio_codecs_suite --version prints version."""
    result = subprocess.run(
        [sys.executable, "-m", "audio_codecs_suite", "--version"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=10,
        check=False,
    )
    assert result.returncode == 0
    # Should print something (either real version or 0.0.0)
    assert result.stdout.strip() or result.stderr.strip()
