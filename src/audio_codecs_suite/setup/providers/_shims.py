"""POSIX shim executables for codecs that depend on GNU tools.

The winlibs MinGW toolchain shipped with the project does not include
``grep``, ``cmp``, ``mkdir``, or other POSIX utilities, but several
upstream codec Makefiles use them in ``$(shell ...)`` or recipe lines.
Building them on Windows requires GNU coreutils (not available) or a
Cygwin/MSYS2 install (not always present).

This module compiles tiny C shims the first time it is invoked and
caches them in the user cache directory:

* ``grep.exe`` — substring match, prints matching lines.
* ``cmp.exe`` — byte-equal comparison, exit 0/1 like GNU ``cmp -s``.
* ``mkdir.exe`` — ``mkdir -p`` creates parent directories.

All are statically linked with ``-static -Os`` and only depend on
``KERNEL32.dll``, so they can be safely prepended to ``PATH`` for the
build subprocess.

Usage::

    from audio_codecs_suite.setup.providers._shims import (
        ensure_shims, prepend_shims_to_path,
    )

    ensure_shims()                    # compile once, no-op on subsequent calls
    prepend_shims_to_path()           # mutates os.environ for the current process
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.exceptions import BuildError


_GREP_C = r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>

static int contains_ci(const char *hay, const char *needle, int case_insensitive) {
    if (!*needle) return 1;
    size_t nlen = strlen(needle);
    for (const char *p = hay; *p; ++p) {
        size_t remaining = strlen(p);
        if (remaining < nlen) break;
        int match = 1;
        for (size_t i = 0; i < nlen; ++i) {
            char a = p[i];
            char b = needle[i];
            if (case_insensitive) {
                a = (char)tolower((unsigned char)a);
                b = (char)tolower((unsigned char)b);
            }
            if (a != b) { match = 0; break; }
        }
        if (match) return 1;
    }
    return 0;
}

static int run(int argc, char **argv) {
    int case_insensitive = 0;
    int argi = 1;
    while (argi < argc && argv[argi][0] == '-' && argv[argi][1]) {
        if (strcmp(argv[argi], "-i") == 0) { case_insensitive = 1; argi++; }
        else if (strcmp(argv[argi], "-s") == 0) { argi++; }
        else if (strcmp(argv[argi], "-q") == 0) { argi++; }
        else if (strcmp(argv[argi], "--") == 0) { argi++; break; }
        else { argi++; }
    }
    if (argi >= argc) return 2;
    const char *pattern = argv[argi];
    int nfiles = argc - argi - 1;
    int matched_any = 0;
    if (nfiles <= 0) {
        char line[8192];
        while (fgets(line, sizeof(line), stdin)) {
            if (contains_ci(line, pattern, case_insensitive)) {
                fputs(line, stdout);
                matched_any = 1;
            }
        }
    } else {
        for (int i = 0; i < nfiles; ++i) {
            FILE *fp = fopen(argv[argi + 1 + i], "r");
            if (!fp) continue;
            char line[8192];
            while (fgets(line, sizeof(line), fp)) {
                if (contains_ci(line, pattern, case_insensitive)) {
                    fputs(line, stdout);
                    matched_any = 1;
                }
            }
            fclose(fp);
        }
    }
    return matched_any ? 0 : 1;
}

int main(int argc, char **argv) { return run(argc, argv); }
"""


_CMP_C = r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int run(int argc, char **argv) {
    int silent = 0;
    int positional = 0;
    const char *paths[2] = {NULL, NULL};
    for (int i = 1; i < argc; ++i) {
        const char *a = argv[i];
        if (a[0] == '-' && a[1] && a[1] != '-') {
            for (const char *p = a + 1; *p; ++p) {
                if (*p == 's') silent = 1;
            }
        } else if (strcmp(a, "-") == 0) {
            paths[positional++] = "-";
        } else {
            paths[positional++] = a;
        }
        if (positional == 2) break;
    }
    if (positional != 2) {
        if (!silent) fprintf(stderr, "cmp: missing operand\n");
        return 2;
    }
    FILE *fps[2];
    fps[0] = (paths[0][0] == '-') ? stdin : fopen(paths[0], "rb");
    fps[1] = (paths[1][0] == '-') ? stdin : fopen(paths[1], "rb");
    if (!fps[0] || !fps[1]) {
        if (!silent) fprintf(stderr, "cmp: cannot open file\n");
        return 2;
    }
    int rc = 0;
    long long offset = 0;
    int c0, c1;
    while ((c0 = fgetc(fps[0])) != EOF && (c1 = fgetc(fps[1])) != EOF) {
        if (c0 != c1) {
            if (!silent) fprintf(stderr, "%s %s differ: byte %lld\n", paths[0], paths[1], offset + 1);
            rc = 1;
            break;
        }
        offset++;
    }
    if (rc == 0) {
        int e0 = feof(fps[0]);
        int e1 = feof(fps[1]);
        if (e0 != e1) {
            if (!silent) fprintf(stderr, "%s %s differ: EOF\n", paths[0], paths[1]);
            rc = 1;
        }
    }
    if (fps[0] != stdin) fclose(fps[0]);
    if (fps[1] != stdin) fclose(fps[1]);
    return rc;
}

int main(int argc, char **argv) { return run(argc, argv); }
"""


_MKDIR_C = r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <errno.h>

static int run(int argc, char **argv) {
    int parents = 0;
    int verbose = 0;
    int argi = 1;
    while (argi < argc && argv[argi][0] == '-' && argv[argi][1]) {
        if (strcmp(argv[argi], "-p") == 0) { parents = 1; argi++; }
        else if (strcmp(argv[argi], "-v") == 0) { verbose = 1; argi++; }
        else if (strcmp(argv[argi], "-m") == 0) { argi += 2; }
        else { argi++; }
    }
    int rc = 0;
    for (int i = argi; i < argc; ++i) {
        const char *path = argv[i];
        /* Strip trailing separators to avoid CreateDirectory failures. */
        size_t plen = strlen(path);
        while (plen > 1 && (path[plen - 1] == '/' || path[plen - 1] == '\\')) {
            plen--;
        }
        char clean[4096];
        if (plen >= sizeof(clean)) {
            fprintf(stderr, "mkdir: path too long\n");
            rc = 1; continue;
        }
        memcpy(clean, path, plen);
        clean[plen] = 0;
        path = clean;
        if (parents) {
            char buf[4096] = {0};
            size_t plen = strlen(path);
            if (plen >= sizeof(buf)) {
                fprintf(stderr, "mkdir: path too long\n");
                rc = 1; continue;
            }
            for (size_t j = 0; j < plen; ++j) {
                char c = path[j];
                buf[j] = c;
                if (c == '/' || c == '\\') {
                    if (j == 0) continue;
                    char saved = buf[j];
                    buf[j] = 0;
                    if (mkdir(buf) != 0 && errno != EEXIST) {
                        fprintf(stderr, "mkdir: cannot create directory '%s'\n", buf);
                        rc = 1;
                    } else if (verbose && errno == 0) {
                        printf("mkdir: created directory '%s'\n", buf);
                    }
                    buf[j] = saved;
                }
            }
            /* Always mkdir the final segment (full path). */
            buf[plen] = 0;
            if (mkdir(buf) != 0 && errno != EEXIST) {
                fprintf(stderr, "mkdir: cannot create directory '%s'\n", buf);
                rc = 1;
            } else if (verbose && errno == 0) {
                printf("mkdir: created directory '%s'\n", buf);
            }
        } else {
            if (mkdir(path) != 0 && errno != EEXIST) {
                fprintf(stderr, "mkdir: cannot create directory '%s'\n", path);
                rc = 1;
            } else if (verbose) {
                printf("mkdir: created directory '%s'\n", path);
            }
        }
    }
    return rc;
}

int main(int argc, char **argv) { return run(argc, argv); }
"""


_SHIMS: list[tuple[str, str, str]] = [
    ("grep.exe", "grep", _GREP_C),
    ("cmp.exe", "cmp", _CMP_C),
    ("mkdir.exe", "mkdir", _MKDIR_C),
]


def _shim_dir() -> Path:
    """Return the directory where the compiled shim binaries are cached."""
    return CodecConfig().cache_dir / "_shims"


def _compile(name: str, source: str, dst: Path) -> None:
    """Compile a single C shim into ``dst`` using the available C compiler.

    Raises:
        BuildError: If no C compiler is on PATH or the build fails.
    """
    compiler = shutil.which("gcc") or shutil.which("cc") or shutil.which("clang")
    if compiler is None:
        raise BuildError(name, "No C compiler (gcc/cc/clang) found - cannot build POSIX shims")
    tmp_src = dst.with_suffix(".c")
    tmp_src.write_text(source, encoding="utf-8")
    try:
        result = subprocess.run(  # noqa: S603 list argv, no shell
            [
                compiler,
                "-Os",
                "-static",
                "-o",
                str(dst),
                str(tmp_src),
                "-lkernel32",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
    finally:
        try:
            tmp_src.unlink()
        except OSError:
            pass
    if result.returncode != 0:
        raise BuildError(
            name,
            f"Shim build failed: {result.stderr or result.stdout}",
        )


def ensure_shims() -> Path:
    """Compile the POSIX shims if they are not already present.

    Returns:
        Directory containing the shim executables (suitable for
        prepending to ``PATH``).
    """
    if sys.platform != "win32":
        return Path()

    d = _shim_dir()
    d.mkdir(parents=True, exist_ok=True)
    for exe_name, name, source in _SHIMS:
        dst = d / exe_name
        if not dst.is_file():
            _compile(name, source, dst)
    return d


def prepend_shims_to_path() -> Path:
    """Add the shim directory to the front of ``os.environ['PATH']``.

    Returns:
        The shim directory (also returned by :func:`ensure_shims`).
    """
    d = ensure_shims()
    cur = os.environ.get("PATH", "")
    sep = ";" if sys.platform == "win32" else ":"
    if str(d) not in cur.split(sep):
        os.environ["PATH"] = f"{d}{sep}{cur}"
    return d
