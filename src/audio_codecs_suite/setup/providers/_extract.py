"""Safe archive extraction utilities for setup providers."""

from __future__ import annotations

import zipfile
from pathlib import Path

from audio_codecs_suite.exceptions import BuildError


def safe_extract_zip(zf: zipfile.ZipFile, dest: Path) -> None:
    """Extract a ZIP archive, rejecting members with path traversal sequences.

    Validates every archive member path against the destination directory
    before extraction to prevent ZIP Slip attacks.

    Args:
        zf: Open ZipFile object to extract from.
        dest: Destination directory. Created if it does not exist.

    Raises:
        BuildError: If any member path would escape the destination directory.
    """
    resolved = dest.resolve()
    for member in zf.infolist():
        target = (resolved / member.filename).resolve()
        try:
            target.relative_to(resolved)
        except ValueError:
            raise BuildError(
                "extract",
                f"Path traversal attempt in ZIP: {member.filename}",
            ) from None
        zf.extract(member, dest)
