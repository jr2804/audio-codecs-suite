"""Shared download utilities for setup providers."""

from __future__ import annotations

import hashlib
import shutil
import subprocess
from pathlib import Path

import niquests

from audio_codecs_suite.exceptions import BuildError

_USER_AGENT = "audio-codecs-suite/1.0"


def download_file(url: str, dest: Path, *, expected_sha256: str | None = None) -> None:
    """Download a file from a URL to a local path.

    Uses ``niquests`` (primary) which handles SSL certificates via certifi,
    HTTP/2, and connection retries. Falls back to ``curl`` if niquests fails.

    Args:
        url: HTTPS URL to download from.
        dest: Local file path to write to.
        expected_sha256: Optional hex-encoded SHA-256 digest to verify after
            download. If the digest does not match, the downloaded file is
            deleted and a :exc:`BuildError` is raised.

    Raises:
        BuildError: If the download fails, URL scheme is not https, or the
            SHA-256 digest does not match.
    """
    if not url.lower().startswith("https://"):
        raise BuildError("download", f"Only HTTPS URLs are supported, got: {url}")

    try:
        _download_niquests(url, dest)
    except BuildError:
        _download_curl(url, dest)

    if expected_sha256 is not None:
        _verify_sha256(dest, expected_sha256, url)


def _verify_sha256(dest: Path, expected: str, url: str) -> None:
    """Verify SHA-256 digest of a downloaded file.

    Args:
        dest: Path to the downloaded file.
        expected: Expected hex-encoded SHA-256 digest.
        url: Source URL (used in error messages only).

    Raises:
        BuildError: If the digest does not match. Deletes *dest* before raising.
    """
    digest = hashlib.sha256(dest.read_bytes()).hexdigest()
    if digest != expected.lower():
        dest.unlink(missing_ok=True)
        raise BuildError(
            "download",
            f"SHA-256 mismatch for {url}: expected {expected}, got {digest}",
        )


def _download_niquests(url: str, dest: Path) -> None:
    """Download using niquests (primary — handles SSL certs properly)."""
    try:
        session = niquests.Session()
        resp = session.get(url, headers={"User-Agent": _USER_AGENT}, timeout=120)
        resp.raise_for_status()
        content = resp.content
        if content is None:
            raise BuildError("download", f"Empty response from {url}")
        dest.write_bytes(content)
    except Exception as exc:
        raise BuildError("download", f"Failed to download {url}: {exc}") from exc


def _download_curl(url: str, dest: Path) -> None:
    """Download using curl as fallback."""
    curl_file = shutil.which("curl")
    if curl_file is None:
        raise BuildError("download", f"Cannot download {url}: no downloader available")

    try:
        result = subprocess.run(  # noqa: S603 shell=False, list argv only
            [curl_file, "-fsSL", "-o", str(dest), url],
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
    except subprocess.TimeoutExpired:
        raise BuildError("download", f"Download timed out: {url}") from None

    if result.returncode != 0:
        raise BuildError("download", f"curl failed (exit {result.returncode}): {result.stderr}")
    if not dest.is_file():
        raise BuildError("download", f"curl succeeded but output not found: {dest}")
