"""Tests for __main__ entry point."""

from __future__ import annotations

import subprocess
import sys


def test_main_entry_point() -> None:
    """Python -m audio_codecs_suite should invoke CLI."""
    result = subprocess.run(  # noqa: S603
        [sys.executable, "-m", "audio_codecs_suite", "--help"],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    assert result.returncode == 0
    assert "Usage" in result.stdout or "usage" in result.stdout.lower()
