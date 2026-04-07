"""Shared download utilities for setup providers."""

from __future__ import annotations

import urllib.error
import urllib.request
from pathlib import Path

from audio_codecs_suite.exceptions import BuildError


def download_file(url: str, dest: Path) -> None:
    """Download a file from a URL to a local path.

    Uses stdlib urllib to avoid external tool dependencies (no curl required).

    Args:
        url: HTTPS URL to download from.
        dest: Local file path to write to.

    Raises:
        BuildError: If the download fails or URL scheme is not https.
    """
    if not url.lower().startswith("https://"):
        raise BuildError("download", f"Only HTTPS URLs are supported, got: {url}")

    try:
        request = urllib.request.Request(url, method="GET")  # noqa: S310
        ctx = urllib.request.urlopen(request, timeout=60)  # noqa: S310
        data = ctx.read()
    except urllib.error.URLError as exc:
        raise BuildError("download", f"Failed to download {url}: {exc.reason}") from exc

    dest.write_bytes(data)
