"""Pre-flight environment and toolchain check.

Provides a :func:`run_doctor` function that inspects the current platform
for the build tools required by each registered codec provider and
returns a structured :class:`DoctorReport` suitable for CLI rendering.

The doctor does not attempt builds; it only reports which tools are
present and which codecs can be built from source given the current
environment.  Codecs that have a prebuilt-binary fallback are also
flagged as 'installable' even if source-build is unavailable.
"""

from __future__ import annotations

import shutil
import sys
from dataclasses import dataclass, field

from audio_codecs_suite.setup.manager import SetupManager, _providers, get_provider, list_provider_names
from audio_codecs_suite.setup.platform import (
    detect_build_tools,
    detect_compiler,
    detect_platform,
)


@dataclass(frozen=True)
class ToolCheck:
    """Result of checking for a single external tool.

    Attributes:
        name: Tool name as resolved by ``shutil.which`` (e.g. ``"make"``).
        available: True when the executable was found on ``PATH``.
        path: Resolved path of the executable, or None if missing.
    """

    name: str
    available: bool
    path: str | None


@dataclass(frozen=True)
class CodecStatus:
    """Doctor status for a single codec.

    Attributes:
        codec_name: Name of the codec in the provider registry.
        installed: True if encoder + decoder executables are present.
        source_buildable: True if all ``required_tools`` and a C compiler
            are available to build this codec from source.
        prebuilt_available: True if the provider advertises a prebuilt
            Windows binary URL (``PREBUILT_URLS`` non-empty).
        missing_tools: Tools required but not found (subset of provider's
            ``required_tools`` plus 'compiler' when no compiler detected).
    """

    codec_name: str
    installed: bool
    source_buildable: bool
    prebuilt_available: bool
    missing_tools: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class DoctorReport:
    """Aggregate result of a pre-flight environment check.

    Attributes:
        platform: Detected platform name (linux/macos/windows).
        tools: Per-tool availability results.
        codecs: Per-codec status entries.
    """

    platform: str
    tools: list[ToolCheck]
    codecs: list[CodecStatus]

    @property
    def all_ok(self) -> bool:
        """True when every codec is either installed or buildable/prebuilt-installable."""
        return all(c.installed or c.source_buildable or c.prebuilt_available for c in self.codecs)


# Tools that are always inspected by the doctor.  Some providers need
# additional tools (e.g. ``pkg-config`` for IMBE) which are added per-codec
# via the provider's ``required_tools`` attribute.
_DOCTOR_TOOLS: tuple[str, ...] = (
    "gcc",
    "g++",
    "make",
    "cmake",
    "git",
    "pkg-config",
    "curl",
)


def _check_tool(name: str) -> ToolCheck:
    """Check whether a single tool is on ``PATH``.

    Args:
        name: Tool name to look up.

    Returns:
        :class:`ToolCheck` with availability and resolved path.
    """
    path = shutil.which(name)
    if path is None and sys.platform == "win32":
        # mingw32-make is the canonical MinGW make; check explicitly.
        if name == "make":
            path = shutil.which("mingw32-make")
    return ToolCheck(name=name, available=path is not None, path=path)


def _check_codec_status(manager: SetupManager, codec_name: str) -> CodecStatus:
    """Build a :class:`CodecStatus` for a single codec.

    Args:
        manager: Setup manager for installation checks.
        codec_name: Codec to inspect.

    Returns:
        Aggregated status; never raises — missing providers are
        reported as non-installable with all tools missing.
    """
    installed = manager.is_codec_installed(codec_name)

    # Provider class lookup is by registry, not by instantiation, so we
    # can introspect required_tools + prebuilt URL set without building.
    try:
        provider_cls = _providers.get(codec_name)
        if provider_cls is None:
            return CodecStatus(
                codec_name=codec_name,
                installed=installed,
                source_buildable=False,
                prebuilt_available=False,
                missing_tools=["(provider not registered)"],
            )
        get_provider(codec_name, manager._config)  # noqa: SLF001  access _config through public API not available, only for doctor report
    except Exception as exc:  # provider __init__ may probe the FS
        return CodecStatus(
            codec_name=codec_name,
            installed=installed,
            source_buildable=False,
            prebuilt_available=False,
            missing_tools=[f"(provider init failed: {exc})"],
        )

    required: frozenset[str] = getattr(provider_cls, "required_tools", frozenset())
    available = set(detect_build_tools())
    if detect_compiler() is not None:
        available.add("compiler")

    missing: list[str] = []
    if detect_compiler() is None:
        missing.append("compiler")
    for tool in required:
        if tool not in available:
            missing.append(tool)

    prebuilt = bool(getattr(provider_cls, "PREBUILT_URLS", {}))

    return CodecStatus(
        codec_name=codec_name,
        installed=installed,
        source_buildable=not missing,
        prebuilt_available=prebuilt,
        missing_tools=missing,
    )


def run_doctor(manager: SetupManager | None = None) -> DoctorReport:
    """Run the full pre-flight environment check.

    Args:
        manager: Optional :class:`SetupManager` to reuse.  A new one is
            created when omitted.

    Returns:
        :class:`DoctorReport` listing tool availability and per-codec
        build/install status.  Suitable for direct CLI rendering.
    """
    mgr = manager or SetupManager()
    platform_info = detect_platform()
    tools = [_check_tool(t) for t in _DOCTOR_TOOLS]
    codecs = [_check_codec_status(mgr, name) for name in list_provider_names()]
    return DoctorReport(platform=platform_info.os, tools=tools, codecs=codecs)
