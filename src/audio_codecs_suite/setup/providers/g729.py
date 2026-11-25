"""ITU-T G.729 CS-ACELP codec provider."""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.runners import run_build_command
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupProvider, register_provider
from audio_codecs_suite.setup.platform import detect_compiler, exe_name, make_command
from audio_codecs_suite.setup.providers._download import download_file
from audio_codecs_suite.setup.providers._extract import safe_extract_zip
from audio_codecs_suite.setup.providers._itu_helpers import (
    find_source_dir,
    patch_typedef_gcc,
    rename_to_lowercase,
)


@register_provider
class G729Provider(SetupProvider):
    """ITU-T G.729 CS-ACELP codec.

    G.729 operates at 8 kbps fixed, 8 kHz sample rate (narrowband).
    Source from official ITU-T reference code (ZIP download).
    """

    codec_name = "g729"
    required_tools = frozenset({"make"})
    standard_version: ClassVar[str] = "ITU-T G.729 (06/2012)"
    source_version: ClassVar[str] = "ITU-T G.729 ANSI-C v3.3 (2012 edition)"

    ENCODER_NAME = "coder"
    DECODER_NAME = "decoder"

    SOURCE_URL = "https://www.itu.int/rec/dologin_pub.asp?lang=e&id=T-REC-G.729-201206-I!!SOFT-ZST-E&type=items"
    PREBUILT_URLS: ClassVar[dict[str, str]] = {}

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    @override
    def download(self) -> Path:
        """Download and extract the ITU-T G.729 reference code ZIP."""
        source_dir = self.build_dir / "src"
        if source_dir.is_dir():
            return source_dir

        zip_file = self.build_dir / "g729.zip"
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
        """Build G.729 encoder and decoder via makefiles."""
        self._ensure_bin_dir()
        compiler = detect_compiler()
        rename_to_lowercase(source_dir)

        make_flags = [f"CC={compiler}", "CFLAGS=-O2 -Wall"]
        for makefile, target in [("coder.mak", "coder"), ("decoder.mak", "decoder")]:
            run_build_command(
                [*make_command(), "-f", makefile] + make_flags + [target],
                codec_name=self.codec_name,
                cwd=source_dir,
            )

        for bin_name in ("coder", "decoder"):
            src_file = source_dir / exe_name(bin_name)
            if not src_file.is_file():
                raise BuildError(self.codec_name, f"Built executable '{bin_name}' not found")
            shutil.copy2(str(src_file), str(self._bin_dir / exe_name(bin_name)))

        return self._bin_dir

    @override
    def license_text(self) -> str:
        return (
            "ITU-T G.729 Speech Coder\n"
            "Source: ITU-T reference ANSI-C code\n"
            "\n"
            "Copyright (c) 1996, AT&T, France Telecom, NTT,\n"
            "Universite de Sherbrooke, Lucent Technologies.\n"
            "Commercial use may require licensing from patent holders.\n"
        )
