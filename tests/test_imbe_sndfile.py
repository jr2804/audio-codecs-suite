"""Tests for IMBE libsndfile detection helpers."""

from __future__ import annotations

from pathlib import Path

import pytest

from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.providers.imbe import (
    _SNDFILE_CACHE_TAG,
    _SNDFILE_VERSION,
    _ensure_vendored_sndfile,
    _vendored_sndfile_paths,
)


class TestVendoredSndfilePaths:
    """The vendored-libsndfile cache layout."""

    def test_returns_none_when_missing(self, tmp_path: Path) -> None:
        """An empty build dir has no vendored libsndfile."""
        assert _vendored_sndfile_paths(tmp_path) is None

    def test_returns_none_when_partial(self, tmp_path: Path) -> None:
        """If only the include dir exists, the helper still returns None."""
        install = tmp_path / _SNDFILE_CACHE_TAG
        (install / "include").mkdir(parents=True)
        (install / "include" / "sndfile.h").write_bytes(b"")
        assert _vendored_sndfile_paths(tmp_path) is None

    def test_returns_paths_when_complete(self, tmp_path: Path) -> None:
        """Both sndfile.h and libsndfile.a must be present."""
        install = tmp_path / _SNDFILE_CACHE_TAG
        (install / "include").mkdir(parents=True)
        (install / "include" / "sndfile.h").write_bytes(b"")
        (install / "lib").mkdir(parents=True)
        (install / "lib" / "libsndfile.a").write_bytes(b"")
        result = _vendored_sndfile_paths(tmp_path)
        assert result is not None
        include_dir, lib_dir = result
        assert include_dir == install / "include"
        assert lib_dir == install / "lib"


class TestEnsureVendoredSndfileMissingCmake:
    """If cmake is not on PATH, _ensure_vendored_sndfile must raise a clear error."""

    def test_raises_when_cmake_missing(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """When neither cache nor cmake exist, raise BuildError explaining the fix."""
        # Simulate no cmake on PATH
        monkeypatch.setattr("shutil.which", lambda name, *args, **kwargs: None)
        with pytest.raises(BuildError, match="cmake is not on PATH"):
            _ensure_vendored_sndfile(tmp_path)


def test_sndfile_version_constant() -> None:
    """Pin the vendored libsndfile version so cache keys stay stable."""
    assert _SNDFILE_VERSION == "1.2.2"
    assert _SNDFILE_CACHE_TAG == "vendored-sndfile-1.2.2"
