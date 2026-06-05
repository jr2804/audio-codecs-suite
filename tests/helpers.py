"""Test helpers — shared constants and utility functions for test files.

This module exists because ``conftest.py`` is reserved for pytest fixtures,
hooks, and plugin configuration.  Module-level constants and non-fixture
helpers live here instead.
"""

from __future__ import annotations

import sys
from pathlib import Path

from audio_codecs_suite.setup.platform import detect_platform, exe_name

PLAT_DIR: str = detect_platform().dir_name
"""Platform directory name (e.g. ``\"linux-x86_64\"``, ``\"windows-x86_64\"``)."""


def plat_bin(name: str) -> str:
    r"""Return platform-aware binary name (with ``.exe`` on Windows).

    Args:
        name: Base executable name (e.g. ``\"encoder\"``).

    Returns:
        ``\"encoder.exe\"`` on Windows, ``\"encoder\"`` on Unix.
    """
    return exe_name(name)


def write_fake_script(path: Path, *, exit_code: int = 0, stderr_msg: str = "") -> None:
    """Write a cross-platform fake executable script.

    On Windows, creates a ``.bat`` file.  On Unix, creates a shell script
    with executable permission.

    Args:
        path: Output path for the script.
        exit_code: Exit code the script should return.
        stderr_msg: Optional message to write to stderr before exiting.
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
