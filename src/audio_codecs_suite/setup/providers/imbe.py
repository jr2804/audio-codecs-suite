"""Per-codec download and build recipes for IMBE (via g4klx/imbe_vocoder + AMBETools).

Clones two repos from GitHub and builds them with ``make``:
- ``g4klx/imbe_vocoder`` → static library ``imbe.a``
- ``g4klx/AMBETools`` → ``wav2ambe`` (encoder) + ``ambe2wav`` (decoder)

Requires ``g++``, ``make``, and ``libsndfile`` development headers.

Detection strategy for libsndfile (in priority order):
1. ``pkg-config --variable=includedir sndfile`` (MSYS2 / Linux / macOS)
2. Probe well-known include paths (Homebrew, MSYS2 roots, winlibs,
   vcpkg, and the official Mega-Nerd installer).

On Linux: ``apt install libsndfile1-dev`` (or equivalent for your distro).
On macOS: ``brew install libsndfile``.
On Windows (MSYS2): ``pacman -S mingw-w64-ucrt-x86_64-libsndfile``.
On Windows (winlibs): libsndfile is not included — use MSYS2 or install separately.

Supports building on Linux, macOS, and Windows (MinGW/MSYS2).
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.runners import run_build_command
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupProvider, register_provider
from audio_codecs_suite.setup.platform import exe_name, make_command
from audio_codecs_suite.setup.providers._git import clone_at_commit

_IMBE_VOCODER_REPO = "https://github.com/g4klx/imbe_vocoder.git"
_IMBE_VOCODER_COMMIT = "8a6800d3"
_AMBETOOLS_REPO = "https://github.com/g4klx/AMBETools.git"
_AMBETOOLS_COMMIT = "cc5501bd"

# Standard include paths to search for sndfile.h as a last-resort fallback
# when pkg-config is not available.  This list covers:
#   - System / Homebrew (Linux/macOS)
#   - MSYS2 MinGW roots (mingw64, ucrt64, clang64)
#   - winlibs MinGW extra include directories
#   - vcpkg installed tree
#   - Official Mega-Nerd libsndfile Windows installer
_INCLUDE_SEARCH_PATHS = [
    "/usr/include",
    "/usr/local/include",
    "/opt/homebrew/include",
    "/mingw64/include",
    "/ucrt64/include",
    "/clang64/include",
    "/opt/homebrew/opt/libsndfile/include",
    "C:/winlibs/include",
    "C:/vcpkg/installed/x64-windows/include",
    "C:/Program Files/Mega-Nerd/libsndfile/include",
]


def _has_sndfile_via_pkgconfig() -> bool:
    """Probe ``pkg-config`` for the sndfile module.

    This is the canonical way to detect libsndfile on MSYS2, Linux, and
    Homebrew.  Returns False when pkg-config is not on PATH or the
    module is not installed.
    """
    pkg_config = shutil.which("pkg-config")
    if pkg_config is None and sys.platform == "win32":
        pkg_config = shutil.which("pkg-config.exe")
    if pkg_config is None:
        return False
    try:
        result = subprocess.run(  # noqa: S603 list argv, no shell
            [pkg_config, "--exists", "sndfile"],
            capture_output=True,
            timeout=5,
            check=False,
        )
    except (subprocess.TimeoutExpired, OSError):
        return False
    return result.returncode == 0


def _has_sndfile_header() -> bool:
    """Check if sndfile.h is available.

    Tries ``pkg-config --variable=includedir sndfile`` first; falls
    back to probing well-known include paths.
    """
    pkg_config = shutil.which("pkg-config") or (
        shutil.which("pkg-config.exe") if sys.platform == "win32" else None
    )
    if pkg_config is not None:
        try:
            result = subprocess.run(  # noqa: S603 list argv, no shell
                [pkg_config, "--variable=includedir", "sndfile"],
                capture_output=True,
                text=True,
                timeout=5,
                check=True,
            )
            include_dir = result.stdout.strip()
            if include_dir and Path(include_dir, "sndfile.h").is_file():
                return True
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError):
            pass
    return any(Path(path, "sndfile.h").is_file() for path in _INCLUDE_SEARCH_PATHS)


def _has_sndfile_library() -> bool:
    """Check if a libsndfile import library / DLL is discoverable.

    Returns True when ``pkg-config --libs sndfile`` succeeds, which is
    sufficient for the linker step.
    """
    pkg_config = shutil.which("pkg-config") or (
        shutil.which("pkg-config.exe") if sys.platform == "win32" else None
    )
    if pkg_config is None:
        return False
    try:
        result = subprocess.run(  # noqa: S603 list argv, no shell
            [pkg_config, "--libs", "sndfile"],
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError):
        return False
    return bool(result.stdout.strip())


def _sndfile_pkg_config_flags() -> tuple[str, str]:
    """Return ``(cflags, ldflags)`` strings from ``pkg-config sndfile``.

    Returns:
        A pair of strings suitable for passing as ``make`` variables.
        Either string may be empty when pkg-config is unavailable or
        libsndfile is not registered with it.
    """
    pkg_config = shutil.which("pkg-config") or (
        shutil.which("pkg-config.exe") if sys.platform == "win32" else None
    )
    if pkg_config is None:
        return "", ""
    cflags = ""
    ldflags = ""
    try:
        cflags_result = subprocess.run(  # noqa: S603 list argv, no shell
            [pkg_config, "--cflags", "sndfile"],
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
        )
        cflags = cflags_result.stdout.strip()
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError):
        pass
    try:
        ldflags_result = subprocess.run(  # noqa: S603 list argv, no shell
            [pkg_config, "--libs", "sndfile"],
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
        )
        ldflags = ldflags_result.stdout.strip()
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError):
        pass
    return cflags, ldflags


@register_provider
class IMBEProvider(SetupProvider):
    """Download and build IMBE codec tools: wav2ambe + ambe2wav.

    Uses g4klx/imbe_vocoder (P25 IMBE software encoder/decoder by Pavel Yazev)
    via the g4klx/AMBETools CLI wrapper.  GPLv2 licensed.

    Requires g++, make, and libsndfile-dev.
    On Windows: use MSYS2/MinGW64 environment with g++, make, and libsndfile.
    """

    codec_name = "imbe"
    required_tools = frozenset({"make", "g++"})
    standard_version: ClassVar[str] = "TIA-102.BABA-1 (P25 IMBE Vocoder)"
    source_version: ClassVar[str] = "g4klx/imbe_vocoder + AMBETools (20230907)"

    ENCODER_NAME = "wav2ambe"
    DECODER_NAME = "ambe2wav"

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    @override
    def is_available(self) -> bool:
        """Check for g++, make, and libsndfile headers."""
        if not super().is_available():
            return False
        # Check for sndfile.h (required by AMBETools WAVFileReader/Writer)
        return _has_sndfile_header()

    @override
    def download(self) -> Path:
        """Clone imbe_vocoder and AMBETools from GitHub."""
        source_dir = self.build_dir / "src"
        source_dir.mkdir(parents=True, exist_ok=True)

        imbe_dir = source_dir / "imbe_vocoder"
        ambe_dir = source_dir / "AMBETools"

        if not imbe_dir.is_dir():
            clone_at_commit(_IMBE_VOCODER_REPO, imbe_dir, _IMBE_VOCODER_COMMIT, codec_name=self.codec_name)

        if not ambe_dir.is_dir():
            clone_at_commit(_AMBETOOLS_REPO, ambe_dir, _AMBETOOLS_COMMIT, codec_name=self.codec_name)

        return source_dir

    @override
    def build(self, source_dir: Path) -> Path:
        """Build imbe_vocoder library + AMBETools CLI binaries."""
        self._bin_dir.mkdir(parents=True, exist_ok=True)

        imbe_dir = source_dir / "imbe_vocoder"
        ambe_dir = source_dir / "AMBETools"

        # When pkg-config knows about libsndfile, propagate cflags/libs
        # so the upstream Makefiles pick up the right -I/-L flags without
        # us having to patch them.  Otherwise leave the user's CFLAGS
        # environment alone (Homebrew/Linux distros that do not ship
        # a pkg-config .pc file).
        cflags, ldflags = self._sndfile_pkg_config_flags()

        # Build imbe_vocoder static library
        imbe_lib = imbe_dir / "src" / "lib" / "imbe.a"
        if not imbe_lib.is_file():
            make_args = [*make_command(), "-j"]
            if cflags:
                make_args.append(f"CFLAGS={cflags}")
            run_build_command(
                make_args,
                codec_name=self.codec_name,
                cwd=imbe_dir / "src" / "lib",
            )

        # Build AMBETools (expects imbe_vocoder at ../../imbe_vocoder relative to AMBETools)
        # The directory layout already matches since both are under source_dir
        encoder_bin = ambe_dir / "WAV2AMBE" / exe_name("wav2ambe")
        decoder_bin = ambe_dir / "AMBE2WAV" / exe_name("ambe2wav")

        if not encoder_bin.is_file() or not decoder_bin.is_file():
            make_args = [*make_command(), "-j"]
            if cflags:
                make_args.append(f"CFLAGS={cflags}")
            if ldflags:
                make_args.append(f"LDFLAGS={ldflags}")
            run_build_command(
                make_args,
                codec_name=self.codec_name,
                cwd=ambe_dir,
            )

        # Copy binaries to install dir (with platform-correct naming)
        for sub_dir, bin_name in [
            ("WAV2AMBE", "wav2ambe"),
            ("AMBE2WAV", "ambe2wav"),
        ]:
            src = ambe_dir / sub_dir / exe_name(bin_name)
            if not src.is_file():
                # Fallback: try without .exe (some MinGW setups produce no extension)
                src = ambe_dir / sub_dir / bin_name
            dst = self._bin_dir / exe_name(bin_name)
            if src.is_file():
                shutil.copy2(str(src), str(dst))
            else:
                msg = f"Build output not found: {ambe_dir / sub_dir / bin_name}"
                raise BuildError(self.codec_name, msg)

        return self._bin_dir

    @override
    def license_text(self) -> str:
        return (
            "IMBE Vocoder — TIA-102.BABA-1 (APCO Project 25 Phase 1)\n"
            "\n"
            "Encoder/Decoder: g4klx/imbe_vocoder by Pavel Yazev — GPLv2\n"
            "  https://github.com/g4klx/imbe_vocoder\n"
            "\n"
            "CLI tools: g4klx/AMBETools by Jonathan Naylor G4KLX — GPLv2\n"
            "  https://github.com/g4klx/AMBETools\n"
            "\n"
            "Note: This software implementation is for educational and\n"
            "evaluation purposes. The IMBE vocoder is subject to patents\n"
            "held by DVSI (Digital Voice Systems, Inc.).\n"
        )
