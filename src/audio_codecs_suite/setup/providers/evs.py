"""Per-codec download and build recipes.

Each provider knows how to download, extract, and build a specific
codec's SDO reference implementation from source.
"""

from __future__ import annotations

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

    @staticmethod
    def _patch_makefile_for_windows(makefile: Path) -> None:
        """Patch EVS Makefile for Windows/MinGW compatibility.

        - Replace ``mkdir -p`` with ``mkdir`` (parent dir pre-created by provider)
        - Remove ``cp``/``sed`` dependency-tracking lines (requires POSIX tools)
        """
        content = makefile.read_text()
        if "mkdir -p" in content:
            content = content.replace("mkdir -p $(BUILD)", "mkdir $(BUILD)")
        if "sed -e" in content:
            lines = content.split("\n")
            patched = []
            skip_next = False
            for line in lines:
                if skip_next:
                    skip_next = False
                    continue
                if "sed -e" in line:
                    prev = patched[-1] if patched else ""
                    if prev.rstrip().endswith("\\"):
                        patched[-1] = prev.rstrip().rstrip("\\")
                    continue
                if line.strip().startswith("cp ") and "$*.d" in line:
                    continue
                if "@cp " in line:
                    continue
                patched.append(line)
            content = "\n".join(patched)
        makefile.write_text(content)

    @override
    def build(self, source_dir: Path) -> Path:
        """Build the EVS encoder and decoder."""
        self._ensure_bin_dir()

        makefile = source_dir / "Makefile"
        if not makefile.is_file():
            raise BuildError(self.codec_name, f"Makefile not found in {source_dir}")

        if sys.platform == "win32":
            self._patch_makefile_for_windows(makefile)

        compiler = detect_compiler()
        (source_dir / "build").mkdir(exist_ok=True)
        run_build_command(
            [*make_command(), f"CC={compiler}", "OPTIM=2", "CFLAGS+=-pipe"],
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
