"""Platform detection for multi-platform binary support."""

from __future__ import annotations

import os
import platform
import shutil
import sys
from typing import NamedTuple


class PlatformInfo(NamedTuple):
    """Detected platform information.

    Attributes:
        os: Operating system name ("linux", "windows", "macos").
        arch: Architecture name ("x86_64", "arm64", "aarch64").
    """

    os: str
    arch: str

    @property
    def dir_name(self) -> str:
        """Platform directory name for binary paths.

        Returns:
            String like "linux-x86_64" or "macos-arm64".
        """
        return f"{self.os}-{self.arch}"

    @property
    def is_windows(self) -> bool:
        """True on Windows (including MSYS2/MinGW)."""
        return self.os == "windows"

    @property
    def exe_suffix(self) -> str:
        """Executable suffix for this platform ('' on Unix, '.exe' on Windows)."""
        return ".exe" if self.is_windows else ""


def detect_compiler() -> str:
    """Detect available C compiler.

    Checks for GCC first (covers MinGW on Windows), then clang, then MSVC.
    Falls back to ``"gcc"`` when no compiler is detected so callers never
    need to handle ``None``.

    Returns:
        'gcc', 'clang', or 'msvc'.  Defaults to 'gcc'.
    """
    if shutil.which("gcc"):
        return "gcc"
    if shutil.which("clang"):
        return "clang"
    if shutil.which("cl.exe"):
        return "msvc"
    return "gcc"


def has_compiler() -> bool:
    """Return True if a C compiler is actually installed on the system.

    Unlike :func:`detect_compiler` which falls back to ``"gcc"``, this
    returns ``False`` when no compiler is found.
    """
    return any(shutil.which(c) for c in ("gcc", "clang", "cl.exe"))


def detect_build_tools() -> list[str]:
    """Detect available build tools.

    Checks for make, cmake, nmake, and C/C++ compilers.
    On Windows/MSYS2, also checks for mingw32-make.

    Returns:
        Subset of ['make', 'cmake', 'nmake', 'g++', 'gcc'] that are available.
    """
    tools = [tool for tool in ("make", "cmake", "nmake", "g++", "gcc") if shutil.which(tool)]

    if "make" not in tools and sys.platform == "win32" and shutil.which("mingw32-make"):
        tools.append("make")

    return tools


def exe_name(name: str) -> str:
    """Append .exe suffix on Windows if not already present.

    Args:
        name: Base executable name (e.g. "encoder").

    Returns:
        "encoder.exe" on Windows, "encoder" on Unix.
    """
    if detect_platform().is_windows and not name.endswith(".exe"):
        return f"{name}.exe"
    return name


def make_command() -> list[str]:
    """Return the correct make invocation for the current platform.

    On Windows, ``mingw32-make`` may be available instead of ``make``.
    This function returns the appropriate command prefix for passing
    to :func:`run_build_command` along with any additional arguments.

    Returns:
        A single-element list like ``["make"]`` or ``["mingw32-make"]``.

    Example::

        cmd = [*make_command(), "-j", str(nproc)]
        run_build_command(cmd, ...)
    """
    if shutil.which("make"):
        return ["make"]
    if sys.platform == "win32" and shutil.which("mingw32-make"):
        return ["mingw32-make"]
    return ["make"]


def has_make() -> bool:
    """Return True when GNU make is available on PATH.

    Considers both ``make`` (Linux, macOS, MSYS2 with make shim) and
    ``mingw32-make`` (canonical MinGW make name on Windows).  Used by
    providers that need to short-circuit early when no make is
    available, since :func:`make_command` always returns a list (it
    cannot itself signal "not found").

    Returns:
        True if either ``make`` or ``mingw32-make`` is on PATH.
    """
    if shutil.which("make"):
        return True
    return bool(shutil.which("mingw32-make"))


def build_job_count() -> int:
    """Return a reasonable parallel build job count.

    Uses os.sched_getaffinity on Linux, os.cpu_count elsewhere.

    Returns:
        Number of parallel jobs (minimum 1).
    """
    try:
        return len(os.sched_getaffinity(0))  # type: ignore[attr-defined, unused-ignore]
    except AttributeError:
        pass
    count = os.cpu_count()
    return max(1, count) if count else 2


def has_mingw_toolchain() -> bool:
    """Return True when a MinGW / MSYS2 toolchain is available on PATH.

    Checks for ``gcc`` (MinGW gcc) and ``mingw32-make`` (or ``make``).
    Used by MP3 and Opus providers to prefer source builds over
    third-party prebuilt binaries on Windows when a proper toolchain
    is available.

    Returns:
        True when gcc and make are both on PATH.
    """
    if sys.platform != "win32":
        return False
    if not shutil.which("gcc"):
        return False
    return bool(shutil.which("make") or shutil.which("mingw32-make"))


def configure_argv(script: str, *extra_args: str) -> list[str]:
    """Build an argv list for running an autotools configure script.

    On Windows, configure scripts are POSIX shell scripts that cannot
    be executed directly.  This helper wraps the invocation with
    ``bash`` when needed.

    Args:
        script: Path to the configure script.
        *extra_args: Additional arguments forwarded to configure.

    Returns:
        Argv list suitable for :func:`run_build_command`.
    """
    script_str = str(script)
    if detect_platform().is_windows:
        return ["bash", script_str, *extra_args]
    return [script_str, *extra_args]


def math_lib_flag() -> list[str]:
    """Return the linker flag for the math library, if needed.

    On Unix: ``['-lm']``
    On Windows (MinGW): ``[]`` (libm is linked automatically)

    Returns:
        List of linker flags (may be empty).
    """
    if detect_platform().is_windows:
        return []
    return ["-lm"]


def detect_platform() -> PlatformInfo:
    """Detect current OS and architecture.

    Normalizes platform-specific values to consistent names:
    - win32/darwin → windows/macos
    - AMD64 → x86_64

    Returns:
        PlatformInfo with normalized os and arch.
    """
    # Normalize OS
    os_name = sys.platform
    if os_name == "win32":
        os_name = "windows"
    elif os_name == "darwin":
        os_name = "macos"
    else:
        os_name = os_name.lower()

    # Normalize architecture
    machine = platform.machine().lower()
    if machine in ("amd64", "x86_64"):
        arch = "x86_64"
    elif machine in ("aarch64", "arm64"):
        arch = "arm64"
    else:
        arch = machine

    return PlatformInfo(os=os_name, arch=arch)
