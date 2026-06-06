"""Per-codec download and build recipes for IMBE (via g4klx/imbe_vocoder + AMBETools).

Clones two repos from GitHub and builds them with ``make``:
- ``g4klx/imbe_vocoder`` → static library ``imbe.a``
- ``g4klx/AMBETools`` → ``wav2ambe`` (encoder) + ``ambe2wav`` (decoder)

Requires ``g++``, ``make``, and ``libsndfile`` development headers.

Detection strategy for libsndfile (in priority order):
0. Vendored static libsndfile built from source in the cache (always used when
   no system libsndfile is available — see :func:`_ensure_vendored_sndfile`).
1. ``pkg-config --variable=includedir sndfile`` (MSYS2 / Linux / macOS).
2. Probe well-known include paths (Homebrew, MSYS2 roots, winlibs,
   vcpkg, and the official Mega-Nerd installer).

Vendored libsndfile is built with ``ENABLE_EXTERNAL_LIBS=OFF`` and
``ENABLE_MPEG=OFF`` so it has no runtime dependency on FLAC/ogg/vorbis/opus
or LAME/mpg123.  The result is statically linked into ``wav2ambe`` and
``ambe2wav`` to satisfy the project's "single binary, no DLL dependencies"
constraint.

On Linux: ``apt install libsndfile1-dev`` (or equivalent for your distro).
On macOS: ``brew install libsndfile``.
On Windows (MSYS2): ``pacman -S mingw-w64-ucrt-x86_64-libsndfile``.
On Windows (winlibs): libsndfile is not included — the vendored source build
is used automatically.

Supports building on Linux, macOS, and Windows (MinGW/MSYS2).
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.runners import run_build_command
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupProvider, register_provider
from audio_codecs_suite.setup.platform import exe_name, make_command
from audio_codecs_suite.setup.providers._download import download_file
from audio_codecs_suite.setup.providers._git import clone_at_commit


def _find_tool(name: str) -> str | None:
    """Find a tool on PATH, with platform-aware ``.exe`` suffix.

    Args:
        name: Base tool name (e.g. ``"pkg-config"``).

    Returns:
        Resolved path to the executable, or ``None``.
    """
    found = shutil.which(name)
    if found is None:
        found = shutil.which(exe_name(name))
    return found


_IMBE_VOCODER_REPO = "https://github.com/g4klx/imbe_vocoder.git"
_IMBE_VOCODER_COMMIT = "8a6800d3"
_AMBETOOLS_REPO = "https://github.com/g4klx/AMBETools.git"
_AMBETOOLS_COMMIT = "cc5501bd"

# Vendored libsndfile (built from source when no system libsndfile is found)
_SNDFILE_VERSION = "1.2.2"
_SNDFILE_URL = f"https://github.com/libsndfile/libsndfile/releases/download/{_SNDFILE_VERSION}/libsndfile-{_SNDFILE_VERSION}.tar.xz"
# Tag-prefix for the cache subdir so we can bump _SNDFILE_VERSION cleanly
_SNDFILE_CACHE_TAG = f"vendored-sndfile-{_SNDFILE_VERSION}"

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
    pkg_config = _find_tool("pkg-config")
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
    pkg_config = _find_tool("pkg-config")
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
    pkg_config = _find_tool("pkg-config")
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
    pkg_config = _find_tool("pkg-config")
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


def _vendored_sndfile_paths(build_dir: Path) -> tuple[Path, Path] | None:
    """Return ``(include_dir, lib_dir)`` for a previously built vendored libsndfile.

    Returns ``None`` when the vendored libsndfile has not been built yet or
    is incomplete (i.e. the install dir is missing the static library).
    """
    install_dir = build_dir / _SNDFILE_CACHE_TAG
    include_dir = install_dir / "include"
    lib_dir = install_dir / "lib"
    if (include_dir / "sndfile.h").is_file() and (lib_dir / "libsndfile.a").is_file():
        return include_dir, lib_dir
    return None


def _ensure_vendored_sndfile(build_dir: Path) -> tuple[Path, Path]:
    """Build libsndfile from source into the IMBE cache dir, if not already built.

    The vendored build is a self-contained static library with
    ``ENABLE_EXTERNAL_LIBS=OFF`` and ``ENABLE_MPEG=OFF`` so it has no
    runtime dependency on FLAC/ogg/vorbis/opus or LAME/mpg123.  IMBE only
    needs WAV, so the reduced codec set is sufficient.

    The source's ``CMakeLists.txt`` declares
    ``cmake_minimum_required (VERSION 3.1..3.18)`` which fails on cmake 4.x
    because the upper bound is below the current major version.  We relax
    the lower bound to 3.5 (cmake 4's minimum) to make it configure.

    Returns:
        A pair ``(include_dir, lib_dir)`` for use as ``-I<include> -L<lib>``.

    Raises:
        BuildError: If cmake/make is missing, the download fails, or the
            cmake build/install step fails.
    """
    cached = _vendored_sndfile_paths(build_dir)
    if cached is not None:
        return cached

    cmake_bin = _find_tool("cmake")
    if cmake_bin is None:
        msg = (
            "libsndfile is not installed system-wide and cmake is not on PATH. "
            "Install libsndfile-dev (Linux), libsndfile (Homebrew), "
            "mingw-w64-x86_64-libsndfile (MSYS2), or install cmake and retry."
        )
        raise BuildError("imbe", msg)

    install_dir = build_dir / _SNDFILE_CACHE_TAG
    src_dir = build_dir / _SNDFILE_CACHE_TAG / "src"
    install_dir.mkdir(parents=True, exist_ok=True)
    src_dir.mkdir(parents=True, exist_ok=True)

    archive = src_dir / f"libsndfile-{_SNDFILE_VERSION}.tar.xz"
    if not archive.is_file():
        download_file(_SNDFILE_URL, archive)

    extracted = src_dir / f"libsndfile-{_SNDFILE_VERSION}"
    if not extracted.is_dir():
        with tarfile.open(archive) as tf:
            tf.extractall(src_dir, filter="data")

    # Relax the cmake_minimum_required upper bound so cmake 4.x can configure
    cmake_lists = extracted / "CMakeLists.txt"
    original = cmake_lists.read_text(encoding="utf-8")
    patched = original.replace(
        "cmake_minimum_required (VERSION 3.1..3.18)",
        "cmake_minimum_required (VERSION 3.5)",
    )
    if patched != original:
        cmake_lists.write_text(patched, encoding="utf-8")

    build_subdir = src_dir / "build"
    build_subdir.mkdir(exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp_prefix:
        tmp_install = Path(tmp_prefix)
        configure_cmd = [
            cmake_bin,
            "-G",
            "MinGW Makefiles" if sys.platform == "win32" else "Unix Makefiles",
            "-DCMAKE_BUILD_TYPE=Release",
            "-DBUILD_SHARED_LIBS=OFF",
            "-DBUILD_TESTING=OFF",
            "-DBUILD_PROGRAMS=OFF",
            "-DBUILD_EXAMPLES=OFF",
            "-DENABLE_EXTERNAL_LIBS=OFF",
            "-DENABLE_MPEG=OFF",
            f"-DCMAKE_INSTALL_PREFIX={tmp_install}",
            str(extracted),
        ]
        run_build_command(configure_cmd, codec_name="imbe", cwd=build_subdir)

        make_bin_list = make_command()
        run_build_command([*make_bin_list], codec_name="imbe", cwd=build_subdir, timeout=900)
        run_build_command(
            [*make_bin_list, "install"],
            codec_name="imbe",
            cwd=build_subdir,
            timeout=300,
        )

        for sub in ("include", "lib"):
            src_sub = tmp_install / sub
            dst_sub = install_dir / sub
            if src_sub.is_dir():
                if dst_sub.exists():
                    shutil.rmtree(dst_sub)
                shutil.copytree(src_sub, dst_sub)

    result = _vendored_sndfile_paths(build_dir)
    if result is None:
        msg = "Vendored libsndfile build did not produce expected files"
        raise BuildError("imbe", msg)
    return result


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
        """Check for g++, make, and (system libsndfile OR buildable vendored libsndfile).

        Returns True when a system libsndfile header is discoverable, OR
        when the build dir already contains a vendored libsndfile, OR
        when ``cmake`` is on PATH so the vendored build can run.

        Without this last branch, the first build would fail at
        ``is_available()`` even though we have everything we need to build
        the vendored libsndfile.
        """
        if not super().is_available():
            return False
        if _has_sndfile_header():
            return True
        if _vendored_sndfile_paths(self.build_dir) is not None:
            return True
        cmake_bin = _find_tool("cmake")
        return cmake_bin is not None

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
        self._ensure_bin_dir()

        imbe_dir = source_dir / "imbe_vocoder"
        ambe_dir = source_dir / "AMBETools"

        cflags, ldflags, extra_libs, win_libs = self._resolve_sndfile_flags(imbe_dir)

        self._build_imbe_vocoder_lib(imbe_dir, cflags)
        self._build_ambetools(ambe_dir, imbe_dir, cflags, ldflags, extra_libs, win_libs)
        self._install_ambetools_binaries(ambe_dir)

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

    def _resolve_sndfile_flags(
        self,
        imbe_dir: Path,
    ) -> tuple[str, str, str, str]:
        """Resolve ``(cflags, ldflags, extra_libs, win_libs)`` for the build.

        Resolution priority for libsndfile:
        1. System pkg-config (MSYS2 / Homebrew / Linux distros).
        2. Vendored static libsndfile built from source into the cache
           (covers winlibs / bare MinGW / systems without libsndfile).
        3. Otherwise the upstream Makefile's CFLAGS env wins (user
           override); wav2ambe/ambe2wav will fail to link if no
           libsndfile is reachable.

        On Windows, ``-lwinmm`` is added for the Win32 multimedia APIs
        used by AMBETools/Common (``mmioOpenA`` etc.).
        """
        cflags, ldflags = _sndfile_pkg_config_flags()
        if not cflags:
            vendored = _vendored_sndfile_paths(self.build_dir)
            if vendored is None:
                vendored = _ensure_vendored_sndfile(self.build_dir)
            include_dir, lib_dir = vendored
            cflags = f"-I{include_dir}".replace("\\", "/")
            ldflags = f"-L{lib_dir}".replace("\\", "/")
            extra_libs = "-lsndfile"
        else:
            extra_libs = ""

        win_libs = "-lwinmm" if sys.platform == "win32" else ""

        # The upstream AMBETools Makefile expects imbe_vocoder.h at
        # ``../../imbe_vocoder/src/lib`` (i.e. the build_dir's parent of
        # AMBETools), but our layout puts imbe_vocoder next to AMBETools
        # under source_dir.  Append the correct -I path so the
        # compilation finds imbe_vocoder.h on every layout.
        #
        # Use forward slashes even on Windows — mingw32-make interprets
        # backslashes in command-line variable values as escape sequences,
        # silently corrupting paths like C:\Users\... → C<garbage>ers\...
        imbe_header_dir = imbe_dir / "src" / "lib"
        cflags = f"{cflags} -I{imbe_header_dir}".replace("\\", "/").strip()

        return cflags, ldflags, extra_libs, win_libs

    def _build_imbe_vocoder_lib(self, imbe_dir: Path, cflags: str) -> None:
        """Build the ``imbe.a`` static library if not already present."""
        imbe_lib = imbe_dir / "src" / "lib" / "imbe.a"
        if imbe_lib.is_file():
            return
        make_args = [*make_command(), "-j"]
        if cflags:
            make_args.append(f"CFLAGS={cflags}")
        make_args.append("LDFLAGS=-static")
        run_build_command(
            make_args,
            codec_name=self.codec_name,
            cwd=imbe_dir / "src" / "lib",
        )

    def _build_ambetools(
        self,
        ambe_dir: Path,
        imbe_dir: Path,
        cflags: str,
        ldflags: str,
        extra_libs: str,
        win_libs: str,
    ) -> None:
        """Build the wav2ambe + ambe2wav CLI binaries if not already present.

        AMBETools/Common also depends on winmm.dll on Windows, which is
        not auto-linked by libsndfile's static link, so we add ``-lwinmm``
        to ``LIBS`` on Windows.
        """
        encoder_bin = ambe_dir / "WAV2AMBE" / exe_name("wav2ambe")
        decoder_bin = ambe_dir / "AMBE2WAV" / exe_name("ambe2wav")
        if encoder_bin.is_file() and decoder_bin.is_file():
            return

        make_args = [*make_command(), "-j"]
        if cflags:
            make_args.append(f"CFLAGS={cflags}")
        # Merge -static into ldflags so it is not overridden by a second
        # LDFLAGS= argument (GNU make uses the last value on the command
        # line, discarding earlier ones).
        combined_ldflags = f"-static {ldflags}".strip().replace("\\", "/")
        if combined_ldflags:
            make_args.append(f"LDFLAGS={combined_ldflags}")

        # The upstream AMBETools Makefile references imbe.a with
        # the relative path ``../../imbe_vocoder/src/lib/imbe.a``,
        # which assumes a side-by-side clone layout built from the
        # parent directory.  Our cache puts imbe_vocoder *next* to
        # AMBETools under source_dir, so the relative path would
        # resolve one level too high.  We override LIBS to pass the
        # absolute path of imbe.a, the vendored libsndfile, and
        # (on Windows) winmm.
        imbe_lib_path = imbe_dir / "src" / "lib" / "imbe.a"
        libs_parts = [str(imbe_lib_path).replace("\\", "/"), extra_libs, win_libs]
        libs_parts = [p for p in libs_parts if p]
        if libs_parts:
            make_args.append(f"LIBS={' '.join(libs_parts)}")
        run_build_command(
            make_args,
            codec_name=self.codec_name,
            cwd=ambe_dir,
        )

    def _install_ambetools_binaries(self, ambe_dir: Path) -> None:
        """Copy built wav2ambe / ambe2wav into the install bin_dir."""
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
