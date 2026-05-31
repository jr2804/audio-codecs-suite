"""Per-codec download and build recipes for G.722.1.

Downloads the ITU-T G.722.1 (05/2005) fixed-point source including Annex C,
applies patches for modern GCC compatibility (rename STL round() → itu_round()),
and builds encoder/decoder executables.
"""

from __future__ import annotations

import re
import zipfile
from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.runners import run_build_command
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupProvider, register_provider
from audio_codecs_suite.setup.platform import detect_compiler, math_lib_flag
from audio_codecs_suite.setup.providers._download import download_file
from audio_codecs_suite.setup.providers._extract import safe_extract_zip

_DOWNLOAD_URL = "https://www.itu.int/rec/dologin_pub.asp?lang=e&id=T-REC-G.722.1-200505-I!!SOFT-ZST-E&type=items"

# Source files for encoder build
_ENCODER_SOURCES = [
    "common/common.c",
    "common/huff_tab.c",
    "common/tables.c",
    "common/stl/basop32.c",
    "common/stl/count.c",
    "encode/encode.c",
    "encode/encoder.c",
    "encode/sam2coef.c",
    "encode/dct4_a.c",
]

_DECODER_SOURCES = [
    "common/common.c",
    "common/huff_tab.c",
    "common/tables.c",
    "common/stl/basop32.c",
    "common/stl/count.c",
    "decode/decode.c",
    "decode/decoder.c",
    "decode/coef2sam.c",
    "decode/dct4_s.c",
]


@register_provider
class G7221Provider(SetupProvider):
    """Download and build ITU-T G.722.1 (including Annex C).

    Source: ITU-T software package (fixed-point C, 2005-05 Release 2.1)
    Supports 7 kHz (main body) and 14 kHz (Annex C) modes.
    """

    codec_name = "g7221"
    required_tools = frozenset()  # compiler checked separately by is_available()
    standard_version: ClassVar[str] = "ITU-T G.722.1 (05/2005) incl. Annex C"
    source_version: ClassVar[str] = "Fixed-point Release 2.1 (2008-06)"

    ENCODER_NAME = "g7221_encoder"
    DECODER_NAME = "g7221_decoder"

    PREBUILT_URLS: ClassVar[dict[str, str]] = {}

    SOURCE_URL = _DOWNLOAD_URL
    ZIP_FILENAME = "T-REC-G.722.1-200505-I-SOFT-ZST-E.zip"

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    @override
    def download(self) -> Path:
        """Download the ITU-T G.722.1 software package."""
        source_dir = self.build_dir / "src"
        fixed_dir = source_dir / "Fixed-200505-Rel.2.1"
        if fixed_dir.is_dir():
            return fixed_dir

        zip_file = self.build_dir / self.ZIP_FILENAME
        if not zip_file.is_file():
            download_file(self.SOURCE_URL, zip_file)

        source_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zip_file) as zf:
            safe_extract_zip(zf, source_dir)

        fixed_dir = source_dir / "Software" / "Fixed-200505-Rel.2.1"
        if not fixed_dir.is_dir():
            msg = f"Expected directory not found: {fixed_dir}"
            raise BuildError(self.codec_name, msg)

        # Extract STL files from inner zip
        stl_zip = fixed_dir / "common" / "stl-files.zip"
        if stl_zip.is_file():
            stl_dir = fixed_dir / "common" / "stl"
            stl_dir.mkdir(exist_ok=True)
            with zipfile.ZipFile(stl_zip) as zf:
                safe_extract_zip(zf, stl_dir)
            stl_zip.unlink()

        # Patch for modern GCC: rename STL round() → itu_round()
        self._patch_stl_round(fixed_dir)

        # Patch typedef.h for MinGW GCC (Word16/Flag undefined on Windows)
        self._patch_typedef_for_mingw(fixed_dir)

        return fixed_dir

    @override
    def build(self, source_dir: Path) -> Path:
        """Build G.722.1 encoder and decoder from ITU-T fixed-point source."""
        self._bin_dir.mkdir(parents=True, exist_ok=True)
        compiler = detect_compiler() or "gcc"

        inc_flags = [
            f"-I{source_dir / 'common'}",
            f"-I{source_dir / 'common' / 'stl'}",
            f"-I{source_dir / 'encode'}",
            f"-I{source_dir / 'decode'}",
        ]

        for exe_name, sources in [
            (self.ENCODER_NAME, _ENCODER_SOURCES),
            (self.DECODER_NAME, _DECODER_SOURCES),
        ]:
            src_paths = [str(source_dir / s) for s in sources]
            run_build_command(
                [
                    compiler,
                    "-O2",
                    "-Wall",
                    "-Wno-implicit-int",
                    "-Wno-maybe-uninitialized",
                    *inc_flags,
                    *src_paths,
                    *math_lib_flag(),
                    "-o",
                    str(self._bin_dir / exe_name),
                ],
                codec_name=self.codec_name,
            )

        return self._bin_dir

    @override
    def license_text(self) -> str:
        return (
            "ITU-T G.722.1 — Low-complexity coding at 24 and 32 kbit/s\n"
            "Including Annex C — 14 kHz mode at 24, 32, and 48 kbit/s\n"
            "\n"
            "© 2004 Polycom, Inc. All rights reserved.\n"
            "Royalty-free license from Polycom.\n"
            "\n"
            "Reference: https://www.itu.int/rec/T-REC-G.722.1\n"
        )

    @staticmethod
    def _patch_stl_round(source_dir: Path) -> None:
        """Patch ITU-T STL round() conflict with libc round()."""
        # Rename in STL headers/sources
        for f in source_dir.glob("**/*"):
            if f.is_file() and f.suffix in {".c", ".h"}:
                try:
                    text = f.read_text(errors="replace")
                except OSError:
                    continue
                # Only patch files that contain the STL round function
                if "round" not in text:
                    continue
                text = re.sub(r"\bround\b", "itu_round", text)
                f.write_text(text)

    @staticmethod
    def _patch_typedef_for_mingw(source_dir: Path) -> None:
        """Patch typedef.h to define types for MinGW GCC on Windows.

        The ITU-T STL typedef.h only defines Word16/Word32/Flag inside
        #if guards for MSVC, Cygwin, Sun, and Unix.  MinGW GCC defines
        neither __CYGWIN__ nor __unix__, so none of the guards match and
        the types are never defined — causing compile errors with GCC 16+
        which is stricter about implicit int.

        Fix: add a catch-all #else block with the standard typedefs.
        """
        typedef_h = source_dir / "common" / "stl" / "typedef.h"
        if not typedef_h.is_file():
            return

        text = typedef_h.read_text()
        if "#else" in text and "Word16" in text.split("#else")[-1]:
            return

        old = "#elif defined(__unix__) || defined(__unix)\ntypedef signed char Word8;\ntypedef short Word16;\ntypedef int Word32;\ntypedef int Flag;\n\n#endif"
        new = (
            "#elif defined(__unix__) || defined(__unix)\n"
            "typedef signed char Word8;\n"
            "typedef short Word16;\n"
            "typedef int Word32;\n"
            "typedef int Flag;\n"
            "\n"
            "#else\n"
            "typedef signed char Word8;\n"
            "typedef short Word16;\n"
            "typedef int Word32;\n"
            "typedef int Flag;\n"
            "\n"
            "#endif"
        )
        if old in text:
            typedef_h.write_text(text.replace(old, new))
