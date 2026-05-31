#!/usr/bin/env python3
"""Minimal pkg-config shim for building opus-tools.

Replaces the bash-only ``_pkgconfig_shim.sh`` with a cross-platform Python
implementation.  Called via ``PKG_CONFIG=<path/to/this/script>`` during the
autotools configure step so that opus-tools can find libopus and libogg
headers/libraries installed in a local staging directory.

Usage:
    python _pkgconfig_shim.py [--version|--help]
    python _pkgconfig_shim.py [--cflags|--libs|--static|--modversion] <package>

Environment:
    OPUS_STAGING_DIR  — root of the staging install prefix (required).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

STAGING = Path(os.environ.get("OPUS_STAGING_DIR", "/nonexistent"))

PACKAGES: dict[str, dict[str, str | list[str]]] = {
    "opus": {
        "cflags": f"-I{STAGING / 'include' / 'opus'}",
        "libs": f"-L{STAGING / 'lib'} -lopus",
        "modversion": "1.6.1",
        "exists_dir": str(STAGING / "lib"),
    },
    "ogg": {
        "cflags": f"-I{STAGING / 'include'}",
        "libs": f"-L{STAGING / 'lib'} -logg",
        "modversion": "1.3.5",
    },
    "opusfile": {
        "cflags": f"-I{STAGING / 'include' / 'opus'}",
        "libs": f"-L{STAGING / 'lib'} -lopusfile",
        "modversion": "0.12",
        "exists_files": [
            str(STAGING / "lib" / "libopusfile.so"),
            str(STAGING / "lib" / "libopusfile.a"),
        ],
    },
    "libopusenc": {
        "cflags": f"-I{STAGING / 'include' / 'opus'}",
        "libs": f"-L{STAGING / 'lib'} -lopusenc",
        "modversion": "0.2",
        "exists_files": [
            str(STAGING / "lib" / "libopusenc.so"),
            str(STAGING / "lib" / "libopusenc.a"),
        ],
    },
}


def main() -> int:
    args = sys.argv[1:]

    if not args or "--help" in args:
        print("pkg-config shim for Opus build")
        return 0

    if "--version" in args:
        print("0.29.2")
        return 0

    want_cflags = "--cflags" in args
    want_libs = "--libs" in args
    want_modversion = "--modversion" in args

    pkg_name = ""
    for arg in args:
        if not arg.startswith("-"):
            pkg_name = arg
            break

    if pkg_name not in PACKAGES:
        print(f"Package '{pkg_name}' not found", file=sys.stderr)
        return 1

    info = PACKAGES[pkg_name]

    if want_cflags:
        print(info["cflags"])
    if want_libs:
        print(info["libs"])
    if want_modversion:
        print(info["modversion"])

    if "exists_dir" in info:
        return 0 if Path(str(info["exists_dir"])).is_dir() else 1

    if "exists_files" in info:
        files = info["exists_files"]
        return 0 if any(Path(str(f)).is_file() for f in files) else 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
