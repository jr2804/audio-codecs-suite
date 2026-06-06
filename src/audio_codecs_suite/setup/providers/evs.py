"""Per-codec download and build recipes.

Each provider knows how to download, extract, and build a specific
codec's SDO reference implementation from source.
"""

from __future__ import annotations

import re
import shutil
import sys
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
from audio_codecs_suite.setup.providers._itu_helpers import patch_typedef_gcc


@register_provider
class EVSProvider(SetupProvider):
    """Download and build the 3GPP EVS floating-point reference codec.

    Source: 3GPP TS 26.443 (ANSI-C source code).
    URL: https://www.3gpp.org/ftp/Specs/archive/26_series/26.443/

    The encoder (EVS_cod) reads raw 16-bit PCM at 8/16/32/48 kHz and outputs
    EVS bitstreams. The decoder (EVS_dec) reads EVS bitstreams and outputs
    raw 16-bit PCM at the specified sample rate.
    """

    codec_name = "evs"
    standard_version: ClassVar[str] = "3GPP TS 26.443 Rel-17 (06/2022)"
    source_version: ClassVar[str] = "3GPP TS 26.443 v17.1.0 (26443-j00.zip)"
    required_tools = frozenset({"make"})

    SOURCE_URL = "https://www.3gpp.org/ftp/Specs/archive/26_series/26.443/26443-j00.zip"

    ENCODER_NAME = "EVS_cod"
    DECODER_NAME = "EVS_dec"

    PREBUILT_URLS: ClassVar[dict[str, str]] = {}

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    @override
    def download(self) -> Path:
        """Download the EVS source from 3GPP FTP.

        Uses stdlib urllib — no external tools required.

        Returns:
            Path to the extracted source directory.
        """
        source_dir = self.build_dir / "src"
        source_dir.mkdir(parents=True, exist_ok=True)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            outer_zip = tmp_dir / "26443-j00.zip"

            download_file(self.SOURCE_URL, outer_zip)

            with zipfile.ZipFile(outer_zip) as zf:
                inner_candidates = [n for n in zf.namelist() if "ANSI-C_source_code" in n and n.endswith(".zip")]
                if not inner_candidates:
                    raise BuildError(self.codec_name, "ANSI C source zip not found in archive")
                inner_name = inner_candidates[0]
                zf.extract(inner_name, tmp_dir)
                inner_zip = tmp_dir / inner_name

            with zipfile.ZipFile(inner_zip) as zf:
                safe_extract_zip(zf, source_dir)

        c_code_dir = source_dir / "c-code"
        if not c_code_dir.is_dir():
            raise BuildError(self.codec_name, f"Expected c-code/ dir not found in {source_dir}")

        return c_code_dir

    @override
    def build(self, source_dir: Path) -> Path:
        """Build the EVS encoder and decoder."""
        self._ensure_bin_dir()

        makefile = source_dir / "Makefile"
        if not makefile.is_file():
            raise BuildError(self.codec_name, f"Makefile not found in {source_dir}")

        if sys.platform == "win32":
            self._patch_makefile_for_windows(makefile)

        # Patch typedef.h for GCC/MinGW support when not already patched.
        # EVS uses ITU-T STL types (Word16, Word32, Flag) that need
        # __GNUC__ branches in typedef.h.
        patch_typedef_gcc(source_dir / "lib_com")
        compiler = detect_compiler()
        (source_dir / "build").mkdir(exist_ok=True)
        make_args = [*make_command(), f"CC={compiler}", "OPTIM=2"]
        run_build_command(
            make_args,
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
            "3GPP EVS Floating-point Speech Codec Reference Implementation\n"
            "Source: TS 26.443\n"
            "\n"
            "This reference code is provided by 3GPP for evaluation purposes.\n"
            "The EVS codec is protected by patents. Use of this code for\n"
            "evaluation and testing is generally permitted. Commercial use\n"
            "may require licensing from the patent holders.\n"
            "\n"
            "See 3GPP website for full terms: https://www.3gpp.org/\n"
        )

    @staticmethod
    def _patch_makefile_for_windows(makefile: Path) -> None:
        """Patch EVS Makefile for Windows/MinGW compatibility.

        - Replace ``mkdir -p`` with ``mkdir`` (parent dir pre-created by provider)
        - Replace the ``@cp`` / ``sed`` / ``rm`` dependency-tracking block with
          a simple ``rm`` — the ``sed`` / ``cp`` lines use POSIX shell syntax
          that fails when ``sh`` is not available.  MinGW's ``sh`` can handle
          them, but the patcher removes them for robustness.
        - Add ``-lws2_32`` to link commands for ntohl/ntohs (Winsock).
        """
        content = makefile.read_text()
        if "mkdir -p" in content:
            content = content.replace("mkdir -p $(BUILD)", "mkdir $(BUILD)")

        # Remove the @cp / sed / rm dependency-tracking continuation block.
        content = re.sub(
            r"\t@cp \$\(BUILD\)/\$\*\.d[^;]*;[^\n]*\\\n"
            r"\tsed -e[^\n]*\\\n"
            r"\t\s*-e[^\n]*\\\n"
            r"\t\$\(RM\) \$\(BUILD\)/\$\*\.d",
            "\t$(RM) $(BUILD)/$*.d",
            content,
        )

        # Add -lws2_32 for ntohl/ntohs (Winsock) to the link commands.
        content = content.replace("-lm -o $(CLI_ENC)", "-lm -lws2_32 -o $(CLI_ENC)")
        content = content.replace("-lm -o $(CLI_DEC)", "-lm -lws2_32 -o $(CLI_DEC)")

        makefile.write_text(content)
