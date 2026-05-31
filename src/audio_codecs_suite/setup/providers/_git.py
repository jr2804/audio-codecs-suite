"""Git clone helpers for pinned provider downloads."""

from __future__ import annotations

from pathlib import Path

from audio_codecs_suite.core.runners import run_build_command


def clone_at_tag(url: str, dest: Path, tag: str, *, codec_name: str) -> None:
    """Clone a git repository at a specific tag using a shallow clone.

    Args:
        url: Git repository URL.
        dest: Destination directory.
        tag: Tag name to clone.
        codec_name: Codec name for error messages.

    Raises:
        BuildError: If the git clone command fails.
    """
    run_build_command(
        ["git", "clone", "--depth", "1", "--branch", tag, url, str(dest)],
        codec_name=codec_name,
    )


def clone_at_commit(url: str, dest: Path, sha: str, *, codec_name: str) -> None:
    """Clone a git repository and check out a specific commit SHA.

    Uses a full clone followed by checkout because shallow fetching by SHA
    is not universally supported across git hosts and versions.

    Args:
        url: Git repository URL.
        dest: Destination directory.
        sha: Full or abbreviated commit SHA to check out.
        codec_name: Codec name for error messages.

    Raises:
        BuildError: If the git clone or checkout command fails.
    """
    run_build_command(
        ["git", "clone", url, str(dest)],
        codec_name=codec_name,
    )
    run_build_command(
        ["git", "-C", str(dest), "checkout", sha],
        codec_name=codec_name,
    )
