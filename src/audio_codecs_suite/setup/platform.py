"""Platform detection for multi-platform binary support."""

from __future__ import annotations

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


def detect_compiler() -> str | None:
    """Detect available C compiler.

    Returns:
        'gcc', 'clang', 'msvc', or None if no compiler found.
    """
    if shutil.which("gcc"):
        return "gcc"
    if shutil.which("clang"):
        return "clang"
    if shutil.which("cl.exe"):
        return "msvc"
    return None


def detect_build_tools() -> list[str]:
    """Detect available build tools.

    Returns:
        Subset of ['make', 'cmake', 'nmake'] that are available.
    """
    tools: list[str] = []
    for tool in ("make", "cmake", "nmake"):
        if shutil.which(tool):
            tools.append(tool)
    return tools
