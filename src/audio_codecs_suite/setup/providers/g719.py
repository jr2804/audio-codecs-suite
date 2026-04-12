"""Per-codec download and build recipes for G.719.

Downloads the ITU-T G.719 (2008-06) fixed-point source,
applies patches for modern GCC compatibility (-fcommon),
and builds encoder/decoder executables.
"""

from __future__ import annotations

import re
import shutil
import zipfile
from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.runners import run_build_command
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupProvider, register_provider
from audio_codecs_suite.setup.platform import exe_name

_DOWNLOAD_URL = "https://www.itu.int/rec/dologin_pub.asp?lang=e&id=T-REC-G.719-200806-I!!SOFT-ZST-E&type=items"


@register_provider
class G719Provider(SetupProvider):
    """Download and build ITU-T G.719 (fixed-point).

    Source: ITU-T software package (fixed-point C, 2008-06 Release 1.0a)
    Supports 32, 48, 64 kbps at 16/32/48 kHz.
    """

    codec_name = "g719"
    required_tools = frozenset({"make", "gcc"})
    standard_version: ClassVar[str] = "ITU-T G.719 (2008-06)"
    source_version: ClassVar[str] = "Fix-point Release 1.0a (2008-06)"

    ENCODER_NAME = "encoder"
    DECODER_NAME = "decoder"

    PREBUILT_URLS: ClassVar[dict[str, str]] = {}

    SOURCE_URL = _DOWNLOAD_URL
    ZIP_FILENAME = "T-REC-G.719-200806-I-SOFT-ZST-E.zip"

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    @override
    def download(self) -> Path:
        """Download the ITU-T G.719 software package."""
        source_dir = self.build_dir / "src"
        fixed_dir = source_dir / "Fix-point-200806-Release-1.0a"
        if fixed_dir.is_dir():
            return fixed_dir

        zip_file = self.build_dir / self.ZIP_FILENAME
        if not zip_file.is_file():
            run_build_command(
                ["curl", "-fsSL", "-o", str(zip_file), self.SOURCE_URL],
                codec_name=self.codec_name,
            )

        source_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zip_file) as zf:
            zf.extractall(source_dir)

        if not fixed_dir.is_dir():
            msg = f"Expected directory not found: {fixed_dir}"
            raise BuildError(self.codec_name, msg)

        return fixed_dir

    @override
    def build(self, source_dir: Path) -> Path:
        """Build G.719 encoder and decoder from ITU-T fixed-point source."""
        self._bin_dir.mkdir(parents=True, exist_ok=True)

        gcc_dir = source_dir / "gcc"
        makefile = gcc_dir / "makefile.gcc"

        # Patch makefile to add -fcommon for modern GCC
        if makefile.is_file():
            text = makefile.read_text()
            if "-fcommon" not in text:
                text = re.sub(
                    r"(CFLAGS\s*[+?]?=\s*)",
                    r"\1-fcommon ",
                    text,
                    count=1,
                )
                makefile.write_text(text)

        run_build_command(
            ["make", "-f", "makefile.gcc"],
            codec_name=self.codec_name,
            cwd=gcc_dir,
        )

        # Copy binaries from out/ directory
        out_dir = source_dir / "out"
        for bin_name in (self.ENCODER_NAME, self.DECODER_NAME):
            src = out_dir / bin_name
            dst = self._bin_dir / exe_name(bin_name)
            if src.is_file():
                shutil.copy2(str(src), str(dst))
            else:
                msg = f"Build output not found: {src}"
                raise BuildError(self.codec_name, msg)

        return self._bin_dir

    @override
    def license_text(self) -> str:
        return (
            "ITU-T G.719 — Low-complexity, full-band audio coding\n"
            "\n"
            "© 2008 Polycom, Inc. / ITU-T.\n"
            "Available for evaluation purposes.\n"
            "\n"
            "Reference: https://www.itu.int/rec/T-REC-G.719\n"
        )
