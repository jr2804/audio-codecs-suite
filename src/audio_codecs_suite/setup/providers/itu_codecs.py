"""Per-codec download and build recipes.

Each provider knows how to download, extract, and build a specific
codec's SDO reference implementation from source.
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.runners import run_build_command
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupProvider, register_provider

_STL_SOURCE_URL = "https://github.com/openitu/STL.git"
_STL_REQUIRED_TOOLS = frozenset({"cmake"})


def _stl_license() -> str:
    return (
        "ITU-T Software Tool Library (G.191)\n"
        "Source: https://github.com/openitu/STL\n"
        "\n"
        "The STL is subject to the ITU-T General Public License (ITU-T GPL),\n"
        "a modified version of GPLv1. Commercial use of reference codec code\n"
        "may require licensing from the respective patent holders.\n"
        "\n"
        "See: https://github.com/openitu/STL/blob/master/LICENSE.md\n"
    )


# ── Base provider for codecs from the openitu/STL repository ───────────────


class _STLProvider(SetupProvider):
    """Base for ITU-T codecs delivered via openitu/STL.

    The STL (G.191) is a monolithic CMake project containing all ITU-T codec
    reference implementations. Subclasses specify the CMake target for their
    specific codec executable.
    """

    required_tools: ClassVar[frozenset[str]] = _STL_REQUIRED_TOOLS

    # Subclasses override these
    ENCODER_NAME: ClassVar[str] = ""
    DECODER_NAME: ClassVar[str] = ""
    # CMake target name within the STL build system (e.g. "src/g711test:g711test")
    _cmake_encoder_target: ClassVar[str] = ""
    _cmake_decoder_target: ClassVar[str] = ""

    SOURCE_URL = _STL_SOURCE_URL

    PREBUILT_URLS: ClassVar[dict[str, str]] = {}

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    def download(self) -> Path:  # type: ignore[override]
        """Clone the openitu/STL repository."""
        source_dir = self.build_dir / "src"
        if source_dir.is_dir():
            return source_dir

        run_build_command(
            ["git", "clone", "--depth", "1", self.SOURCE_URL, str(self.build_dir / "src")],
            codec_name=self.codec_name,
        )
        return self.build_dir / "src"

    def build(self, source_dir: Path) -> Path:  # type: ignore[override]
        """Build one or more codec tools from the STL CMake project."""
        self._bin_dir.mkdir(parents=True, exist_ok=True)

        cmake_build_dir = source_dir / "build"
        cmake_build_dir.mkdir(parents=True, exist_ok=True)

        # Configure with CMake (out-of-source)
        cmake_configured = (cmake_build_dir / "Makefile").is_file()
        if not cmake_configured:
            run_build_command(
                ["cmake", ".."],
                codec_name=self.codec_name,
                cwd=cmake_build_dir,
            )

        # Build only the targets for this codec
        targets = [t for t in (self._cmake_encoder_target, self._cmake_decoder_target) if t]
        for target in targets:
            run_build_command(
                ["cmake", "--build", ".", "--target", target],
                codec_name=self.codec_name,
                cwd=cmake_build_dir,
            )

        # Copy built binaries to _bin_dir
        built_bin_dir = cmake_build_dir / "bin"
        for exe_name in (self.ENCODER_NAME, self.DECODER_NAME):
            src_exe = built_bin_dir / exe_name
            if not src_exe.is_file():
                raise BuildError(self.codec_name, f"Built executable '{exe_name}' not found in {built_bin_dir}")
            shutil.copy2(str(src_exe), str(self._bin_dir / exe_name))

        return self._bin_dir

    @override
    def license_text(self) -> str:
        return _stl_license()


# ── G.726 ──────────────────────────────────────────────────────────────────


@register_provider
class G726Provider(_STLProvider):
    """ITU-T G.726 ADPCM codec from openitu/STL.

    G.726 is a wideband codec (16 kHz sample rate) supporting
    40/32/24/16 kbps ADPCM modes.
    """

    codec_name = "g726"
    standard_version: ClassVar[str] = "ITU-T G.726 (12/1990, confirmed 2019)"
    source_version: ClassVar[str] = "ITU-T STL 2024 (G.191 05/2024)"
    ENCODER_NAME = "g726"
    DECODER_NAME = "g726"
    _cmake_encoder_target = "src/g726test:g726test"
    _cmake_decoder_target = "src/g726test:g726test"


# ── G.723 ──────────────────────────────────────────────────────────────────


@register_provider
class G723Provider(_STLProvider):
    """ITU-T G.723.1 dual-rate speech coder from openitu/STL.

    G.723.1 operates at 5.3 kbps (ACELP) or 6.3 kbps (MP-MLQ).
    Sample rate is 8 kHz (narrowband).
    """

    codec_name = "g723"
    standard_version: ClassVar[str] = "ITU-T G.723.1 (05/2006)"
    source_version: ClassVar[str] = "ITU-T STL 2024 (G.191 05/2024)"
    ENCODER_NAME = "g723test"
    DECODER_NAME = "g723test"
    _cmake_encoder_target = "src/g723test:g723test"
    _cmake_decoder_target = "src/g723test:g723test"


# ── G.729 ──────────────────────────────────────────────────────────────────


@register_provider
class G729Provider(_STLProvider):
    """ITU-T G.729 CS-ACELP codec from openitu/STL.

    G.729 operates at 8 kbps (fixed) with 8 kHz sample rate (narrowband).
    This is the Annex A base model.
    """

    codec_name = "g729"
    standard_version: ClassVar[str] = "ITU-T G.729 Annex A (11/2000)"
    source_version: ClassVar[str] = "ITU-T STL 2024 (G.191 05/2024)"
    ENCODER_NAME = "g729test"
    DECODER_NAME = "g729test"
    _cmake_encoder_target = "src/g729test:g729test"
    _cmake_decoder_target = "src/g729test:g729test"


# ── G.729.1 ───────────────────────────────────────────────────────────────


@register_provider
class G729_1Provider(_STLProvider):
    """ITU-T G.729.1 embedded variable-rate codec from openitu/STL.

    G.729.1 operates at 8-32 kbps with 8/16 kHz sample rates.
    It is the embedded extension of G.729.
    """

    codec_name = "g7291"
    standard_version: ClassVar[str] = "ITU-T G.729.1 (05/2006)"
    source_version: ClassVar[str] = "ITU-T STL 2024 (G.191 05/2024)"
    ENCODER_NAME = "g7291test"
    DECODER_NAME = "g7291test"
    _cmake_encoder_target = "src/g7291test:g7291test"
    _cmake_decoder_target = "src/g7291test:g7291test"
