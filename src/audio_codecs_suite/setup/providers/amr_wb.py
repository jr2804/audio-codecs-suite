"""Per-codec download and build recipes.

Each provider knows how to download, extract, and build a specific
codec's SDO reference implementation from source.
"""

from __future__ import annotations

import os
import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.runners import run_build_command
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupProvider, register_provider
from audio_codecs_suite.setup.platform import detect_compiler, exe_name, make_command
from audio_codecs_suite.setup.providers._download import download_file
from audio_codecs_suite.setup.providers._extract import safe_extract_zip


@register_provider
class AMRWBProvider(SetupProvider):
    """Download and build the 3GPP AMR-WB floating-point reference codec.

    Source: 3GPP TS 26.204 (float-point ANSI-C source code).
    URL: https://www.3gpp.org/ftp/Specs/archive/26_series/26.204/

    The encoder reads raw 16-bit PCM at 16 kHz and outputs AMR-WB bitstreams.
    The decoder reads AMR-WB bitstreams and outputs raw 16-bit PCM.
    """

    codec_name = "amr-wb"
    standard_version: ClassVar[str] = "3GPP TS 26.204 Rel-15 (06/2018)"
    source_version: ClassVar[str] = "3GPP TS 26.204 v15.2.0 (26204-j00.zip)"
    required_tools = frozenset({"make"})

    SOURCE_URL = "https://www.3gpp.org/ftp/Specs/archive/26_series/26.204/26204-j00.zip"

    ENCODER_NAME = "encoder"
    DECODER_NAME = "decoder"

    PREBUILT_URLS: ClassVar[dict[str, str]] = {}

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    @override
    def download(self) -> Path:
        """Download the AMR-WB source from 3GPP FTP.

        Uses stdlib urllib — no external tools required.

        Returns:
            Path to the extracted source directory.
        """
        source_dir = self.build_dir / "src"
        source_dir.mkdir(parents=True, exist_ok=True)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            outer_zip = tmp_dir / "26204-j00.zip"

            download_file(self.SOURCE_URL, outer_zip)

            with zipfile.ZipFile(outer_zip) as zf:
                inner_candidates = [n for n in zf.namelist() if "ANSI" in n and "C_source_code" in n and n.endswith(".zip")]
                if not inner_candidates:
                    raise BuildError(self.codec_name, "ANSI C source zip not found in archive")
                inner_name = inner_candidates[0]
                zf.extract(inner_name, tmp_dir)
                inner_zip = tmp_dir / inner_name

            with zipfile.ZipFile(inner_zip) as zf:
                safe_extract_zip(zf, source_dir)

        c_code_dirs = list(source_dir.rglob("c-code"))
        if not c_code_dirs:
            raise BuildError(self.codec_name, f"Expected c-code/ dir not found in {source_dir}")

        return c_code_dirs[0]

    @override
    def build(self, source_dir: Path) -> Path:
        """Build the AMR-WB encoder and decoder."""
        self._ensure_bin_dir()

        makefile = source_dir / "makefile.gcc"
        if not makefile.is_file():
            raise BuildError(self.codec_name, f"makefile.gcc not found in {source_dir}")

        compiler = detect_compiler()
        # Pass TMP as make variable to override the makefile's TMP=$(MODE:NORM=)
        # which shadows the environment TMP and breaks GCC temp file creation on Windows.
        tmp_dir = os.environ.get("TMP", os.environ.get("TEMP", tempfile.gettempdir()))
        run_build_command(
            [
                *make_command(),
                "-f",
                "makefile.gcc",
                f"CC={compiler}",
                "CFLAGS=-pipe -Wall -I. -O4 -fcommon -Wno-implicit-function-declaration",
                f"TMP={tmp_dir}",
            ],
            codec_name=self.codec_name,
            cwd=source_dir,
        )

        for bin_name in (self.ENCODER_NAME, self.DECODER_NAME):
            src_file = source_dir / exe_name(bin_name)
            dst_file = self._bin_dir / exe_name(bin_name)
            if not src_file.is_file():
                raise BuildError(self.codec_name, f"Built executable '{bin_name}' not found")
            shutil.move(str(src_file), str(dst_file))

        return self._bin_dir

    @override
    def license_text(self) -> str:
        return (
            "3GPP AMR-WB Floating-point Speech Codec Reference Implementation\n"
            "Source: TS 26.204\n"
            "\n"
            "This reference code is provided by 3GPP for evaluation purposes.\n"
            "The AMR-WB codec is protected by patents. Use of this code for\n"
            "evaluation and testing is generally permitted. Commercial use\n"
            "may require licensing from the patent holders.\n"
            "\n"
            "See 3GPP website for full terms: https://www.3gpp.org/\n"
        )
