"""Subprocess runner helper for codec commands."""

from __future__ import annotations

import os
import platform
import subprocess
from pathlib import Path

from audio_codecs_suite.exceptions import BuildError, CodecError


def run_codec_command(
    cmd: list[str],
    *,
    operation: str,
    codec_name: str,
    timeout: int = 300,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
) -> None:
    """Run a codec CLI command, raise CodecError on failure.

    Args:
        cmd: Command and arguments to execute.
        operation: Description of the operation (e.g. "encoding", "decoding").
        codec_name: Name of the codec for error messages.
        timeout: Maximum execution time in seconds.
        cwd: Working directory for the command.
        env: Optional environment variables for the subprocess.

    Raises:
        CodecError: If the command fails or times out.
    """
    if not isinstance(cmd, list):
        msg = "cmd must be a list, never a string (no shell=True)"
        raise TypeError(msg)
    try:
        result = subprocess.run(  # noqa: S603 shell=False, list argv only
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            cwd=cwd,
            env=env,
        )
    except subprocess.TimeoutExpired:
        msg = f"{codec_name} {operation} timed out"
        raise CodecError(msg) from None

    if result.returncode != 0:
        msg = f"{codec_name} {operation} failed (exit {result.returncode}): {result.stderr}"
        raise CodecError(msg)


def _build_env(env: dict[str, str] | None) -> dict[str, str] | None:
    """Ensure TMP/TEMP point to a valid Windows path on Windows.

    Some 3GPP makefiles use ``TMP`` as a make variable (e.g.
    ``TMP=$(MODE:NORM=)``), which shadows the environment variable and
    breaks GCC temp file creation.  This ensures a valid Windows-style
    temp path is always available.
    """
    if platform.system() != "Windows":
        return env
    base = os.environ.copy()
    if env is not None:
        base.update(env)
    # Ensure TMP/TEMP point to a Windows-valid path (not /tmp from MSYS2)
    win_tmp = os.environ.get("TMP", os.environ.get("TEMP", os.environ.get("USERPROFILE", "")))
    if win_tmp and not win_tmp.startswith("/"):
        base.setdefault("TMP", win_tmp)
        base.setdefault("TEMP", win_tmp)
    return base


def run_build_command(
    cmd: list[str],
    *,
    codec_name: str,
    cwd: Path | None = None,
    timeout: int = 600,
    env: dict[str, str] | None = None,
) -> None:
    """Run a build command, raise BuildError on failure.

    Args:
        cmd: Command and arguments to execute.
        codec_name: Name of the codec for error messages.
        cwd: Working directory for the build.
        timeout: Maximum execution time in seconds.
        env: Optional environment variables for the subprocess.

    Raises:
        BuildError: If the command fails or times out.
    """
    if not isinstance(cmd, list):
        msg = "cmd must be a list, never a string (no shell=True)"
        raise TypeError(msg)
    try:
        result = subprocess.run(  # noqa: S603 shell=False, list argv only
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            cwd=cwd,
            env=_build_env(env),
        )
    except subprocess.TimeoutExpired:
        msg = f"Build timed out for {codec_name}"
        raise BuildError(codec_name, msg) from None

    if result.returncode != 0:
        msg = f"Build failed for {codec_name} (exit {result.returncode}): {result.stderr}"
        raise BuildError(codec_name, msg)
