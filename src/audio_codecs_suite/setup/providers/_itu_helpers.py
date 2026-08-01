"""Shared helpers for ITU-T codec providers.

Common utilities for downloading, extracting, patching, and building
ITU-T reference implementations delivered as ZIP archives.
"""

from __future__ import annotations

import os
import shutil
import zipfile
from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.runners import run_build_command
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupProvider
from audio_codecs_suite.setup.platform import exe_name, math_lib_flag
from audio_codecs_suite.setup.providers._download import download_file
from audio_codecs_suite.setup.providers._extract import safe_extract_zip
from audio_codecs_suite.setup.providers._git import clone_at_tag


class STLProvider(SetupProvider):
    """Base for ITU-T codecs delivered via openitu/STL (G.191).

    The STL contains G.711, G.722, G.726, G.727, G.728 among others.
    Subclasses specify the CMake target for their specific codec.
    """

    required_tools: ClassVar[frozenset[str]] = frozenset({"cmake"})

    ENCODER_NAME: ClassVar[str] = ""
    DECODER_NAME: ClassVar[str] = ""
    _cmake_target: ClassVar[str] = ""

    SOURCE_URL = "https://github.com/openitu/STL.git"
    PINNED_TAG: ClassVar[str] = "v2024"
    PREBUILT_URLS: ClassVar[dict[str, str]] = {}

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    @override
    def download(self) -> Path:
        """Clone the openitu/STL repository."""
        source_dir = self.build_dir / "src"
        if source_dir.is_dir():
            return source_dir

        clone_at_tag(self.SOURCE_URL, source_dir, self.PINNED_TAG, codec_name=self.codec_name)
        return source_dir

    @override
    def build(self, source_dir: Path) -> Path:
        """Build the codec tool from the STL CMake project."""
        self._ensure_bin_dir()

        cmake_build_dir = source_dir / "build"
        cmake_build_dir.mkdir(parents=True, exist_ok=True)

        cmake_configured = (cmake_build_dir / "Makefile").is_file()
        if not cmake_configured:
            run_build_command(
                ["cmake", "-DCMAKE_POLICY_VERSION_MINIMUM=3.5", ".."],
                codec_name=self.codec_name,
                cwd=cmake_build_dir,
            )

        run_build_command(
            ["cmake", "--build", ".", "--target", self._cmake_target],
            codec_name=self.codec_name,
            cwd=cmake_build_dir,
        )

        exe_file = cmake_build_dir / "bin" / exe_name(self.ENCODER_NAME)
        if not exe_file.is_file():
            raise BuildError(self.codec_name, f"Built executable '{self.ENCODER_NAME}' not found")
        shutil.copy2(str(exe_file), str(self._bin_dir / exe_name(self.ENCODER_NAME)))

        return self._bin_dir

    @override
    def license_text(self) -> str:
        return (
            "ITU-T Software Tool Library (G.191)\n"
            "Source: https://github.com/openitu/STL\n"
            "\n"
            "The STL is subject to the ITU-T General Public License (ITU-T GPL).\n"
            "Commercial use of reference codec code may require licensing\n"
            "from the respective patent holders.\n"
            "\n"
            "See: https://github.com/openitu/STL/blob/master/LICENSE.md\n"
        )


def find_source_dir(extract_dir: Path, marker: str) -> Path | None:
    """Find source directory containing *marker* file."""
    marker_lower = marker.lower()
    for root, _dirs, files in os.walk(extract_dir):
        if marker_lower in {f.lower() for f in files}:
            return Path(root)
    return None


def patch_typedef_gcc(source_dir: Path) -> None:
    """Add __GNUC__ support to TYPEDEF.H if needed."""
    for name in ("TYPEDEF.H", "typedef.h"):
        typedef_h = source_dir / name
        if typedef_h.is_file():
            _patch_single_typedef(typedef_h)
            return


def patch_typedef_gcc_recursive(base_dir: Path) -> None:
    """Patch all typedef.h files under *base_dir* for GCC support."""
    for root, _dirs, files in os.walk(base_dir):
        for fname in files:
            if fname.lower() == "typedef.h":
                _patch_single_typedef(Path(root) / fname)


def _patch_single_typedef(typedef_h: Path) -> None:
    """Patch a single typedef.h to support GCC/MinGW."""
    content = typedef_h.read_text()
    if "__GNUC__" in content:
        return

    if "#else\n#error  COMPILER NOT TESTED" in content:
        gcc_block = (
            "#elif defined(__GNUC__)\n"
            "/* GCC/MinGW on Windows x86/x86_64 */\n"
            "typedef short int   Word16;\n"
            "typedef int         Word32;\n"
            "typedef int         Flag;\n"
        )
        content = content.replace(
            "#else\n#error  COMPILER NOT TESTED typedef.h needs to be updated, see readme",
            f"{gcc_block}#else\n#error  COMPILER NOT TESTED typedef.h needs to be updated, see readme",
        )
        typedef_h.write_text(content)
    elif "defined(__unix__)" in content:
        content = content.replace(
            "defined(__unix__) || defined(__unix)",
            "defined(__unix__) || defined(__unix) || defined(__GNUC__)",
        )
        if "__GNUC__" not in content:
            content = content.replace(
                "defined(__unix__)",
                "defined(__GNUC__) || defined(__unix__)",
            )
        typedef_h.write_text(content)


def rename_to_lowercase(source_dir: Path) -> None:
    """Rename all .C, .H, .MAK files to lowercase."""
    for item in source_dir.iterdir():
        if item.suffix.upper() in {".C", ".H", ".MAK"}:
            lower_name = item.name.lower()
            if item.name != lower_name:
                item.rename(source_dir / lower_name)


def compile_and_link(
    source_dir: Path,
    compiler: str,
    c_files: list[str],
    output_name: str,
    codec_name: str,
) -> None:
    """Compile .c files to .o, then link into *output_name*."""
    cflags = ["-Wall", "-O2"]
    for c_file in c_files:
        src_file = source_dir / c_file
        if not src_file.is_file():
            raise BuildError(codec_name, f"Source file not found: {c_file}")
        obj_file = source_dir / c_file.replace(".c", ".o")
        run_build_command(
            [compiler] + cflags + ["-c", str(src_file), "-o", str(obj_file)],
            codec_name=codec_name,
        )

    obj_files = [str(source_dir / f.replace(".c", ".o")) for f in c_files]
    exe_file = source_dir / output_name
    run_build_command(
        [compiler] + obj_files + [*math_lib_flag(), "-o", str(exe_file)],
        codec_name=codec_name,
    )


def extract_itu_zip(url: str, zip_name: str, build_dir: Path) -> Path:
    """Download an ITU-T ZIP and return the source dir."""
    source_dir = build_dir / "src"
    if source_dir.is_dir():
        return source_dir

    zip_file = build_dir / zip_name
    zip_file.parent.mkdir(parents=True, exist_ok=True)
    if not zip_file.is_file():
        download_file(url, zip_file)

    extract_dir = build_dir / "extract"
    extract_dir.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(zip_file, "r") as z:
        safe_extract_zip(z, extract_dir)

    return source_dir
