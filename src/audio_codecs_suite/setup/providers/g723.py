"""ITU-T G.723.1 dual-rate speech codec provider."""

from __future__ import annotations

import os
import shutil
import zipfile
from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupProvider, register_provider
from audio_codecs_suite.setup.platform import detect_compiler, exe_name
from audio_codecs_suite.setup.providers._download import download_file
from audio_codecs_suite.setup.providers._extract import safe_extract_zip
from audio_codecs_suite.setup.providers._itu_helpers import (
    compile_and_link,
    find_source_dir,
    patch_typedef_gcc,
    rename_to_lowercase,
)


@register_provider
class G723Provider(SetupProvider):
    """ITU-T G.723.1 dual-rate speech coder.

    G.723.1 operates at 5.3 kbps (ACELP) or 6.3 kbps (MP-MLQ).
    Source from official ITU-T reference code (ZIP download).
    """

    codec_name = "g723"
    required_tools = frozenset({"make"})
    standard_version: ClassVar[str] = "ITU-T G.723.1 (05/2006)"
    source_version: ClassVar[str] = "ITU-T G.723.1 ANSI-C v5.2 (03/2006)"

    ENCODER_NAME = "coder"
    DECODER_NAME = "decoder"

    SOURCE_URL = "https://www.itu.int/rec/dologin_pub.asp?lang=e&id=T-REC-G.723.1-200605-I!!SOFT-ZST-E&type=items"
    PREBUILT_URLS: ClassVar[dict[str, str]] = {}

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    @override
    def download(self) -> Path:
        """Download and extract the ITU-T G.723.1 reference code ZIP."""
        source_dir = self.build_dir / "src"
        if source_dir.is_dir():
            return source_dir

        zip_file = self.build_dir / "g723.1.zip"
        zip_file.parent.mkdir(parents=True, exist_ok=True)
        if not zip_file.is_file():
            download_file(self.SOURCE_URL, zip_file)

        extract_dir = self.build_dir / "extract"
        extract_dir.mkdir(parents=True, exist_ok=True)

        with zipfile.ZipFile(zip_file, "r") as z:
            safe_extract_zip(z, extract_dir)

        source_dir_found = find_source_dir(extract_dir, "CODER.C")
        if source_dir_found is None:
            raise BuildError(self.codec_name, "Could not find source directory in ZIP")

        source_dir.mkdir(parents=True, exist_ok=True)
        for item in source_dir_found.iterdir():
            shutil.move(str(item), str(source_dir / item.name))

        patch_typedef_gcc(source_dir)
        return source_dir

    @override
    def build(self, source_dir: Path) -> Path:
        """Build G.723.1 encoder and decoder."""
        self._ensure_bin_dir()
        compiler = detect_compiler()
        rename_to_lowercase(source_dir)

        c_files = [
            "lbccodec.c",
            "coder.c",
            "decod.c",
            "lpc.c",
            "exc_lbc.c",
            "lsp.c",
            "tab_lbc.c",
            "util_lbc.c",
            "basop.c",
            "vad.c",
            "cod_cng.c",
            "dec_cng.c",
            "util_cng.c",
            "tame.c",
        ]
        compile_and_link(source_dir, compiler, c_files, "lbccodec", self.codec_name)

        shutil.copy2(str(source_dir / exe_name("lbccodec")), str(self._bin_dir / exe_name("lbccodec")))
        shutil.copy2(str(self._bin_dir / exe_name("lbccodec")), str(self._bin_dir / exe_name("coder")))
        shutil.copy2(str(self._bin_dir / exe_name("lbccodec")), str(self._bin_dir / exe_name("decoder")))
        return self._bin_dir

    @override
    def license_text(self) -> str:
        return (
            "ITU-T G.723.1 Speech Coder\n"
            "Source: ITU-T reference ANSI-C code v5.2\n"
            "\n"
            "Copyright (c) 1995, AudioCodes, DSP Group, France Telecom,\n"
            "Universite de Sherbrooke. All rights reserved.\n"
            "Commercial use may require licensing from patent holders.\n"
        )

    @staticmethod
    def _find_source_dir(extract_dir: Path) -> Path | None:
        """Find the actual source directory containing coder.c."""
        for root, _dirs, files in os.walk(extract_dir):
            if "coder.c" in {f.lower() for f in files}:
                return Path(root)
        return None
