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
from audio_codecs_suite.setup.platform import detect_compiler, exe_name
from audio_codecs_suite.setup.providers._git import clone_at_tag


@register_provider
class Codec2Provider(SetupProvider):
    """Download and build David Rowe's Codec 2 (open source low-bitrate speech codec).

    Source: https://github.com/drowe67/codec2
    Build: ``cmake && cmake --build .`` (v1.2.0)

    Codec 2 supports multiple modes from 700 to 3200 bit/s.
    The encoder (c2enc) reads raw 16-bit PCM and outputs .c2 files.
    The decoder (c2dec) reads .c2 files and outputs raw 16-bit PCM.

    Note: Codec 2 is an open-source project, not an ITU-T SDO reference.
    """

    codec_name = "codec2"
    standard_version: ClassVar[str] = "Codec 2 (open-source, not an SDO standard)"
    source_version: ClassVar[str] = "drowe67/codec2 v1.2.0"
    required_tools = frozenset({"cmake", "make"})

    SOURCE_URL = "https://github.com/drowe67/codec2.git"
    PINNED_TAG: ClassVar[str] = "1.2.0"

    ENCODER_NAME = "c2enc"
    DECODER_NAME = "c2dec"

    PREBUILT_URLS: ClassVar[dict[str, str]] = {}

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    @override
    def download(self) -> Path:
        """Clone the codec2 repository."""
        source_dir = self.build_dir / "src"
        if source_dir.is_dir():
            return source_dir

        clone_at_tag(self.SOURCE_URL, source_dir, self.PINNED_TAG, codec_name=self.codec_name)
        return source_dir

    @override
    def build(self, source_dir: Path) -> Path:
        """Build Codec 2 encoder and decoder using CMake."""
        self._ensure_bin_dir()

        build_dir = source_dir / "build"
        build_dir.mkdir(parents=True, exist_ok=True)

        compiler = detect_compiler()
        run_build_command(
            [
                "cmake",
                f"-DCMAKE_C_COMPILER={compiler}",
                "-DCMAKE_EXE_LINKER_FLAGS=-static",
                "-DCMAKE_FIND_LIBRARY_SUFFIXES=.a",
                "..",
            ],
            codec_name=self.codec_name,
            cwd=build_dir,
        )
        run_build_command(
            ["cmake", "--build", ".", "-j"],
            codec_name=self.codec_name,
            cwd=build_dir,
        )

        for bin_name in (self.ENCODER_NAME, self.DECODER_NAME):
            src_file = build_dir / "src" / exe_name(bin_name)
            if not src_file.is_file():
                raise BuildError(self.codec_name, f"Built executable '{bin_name}' not found")
            shutil.copy2(str(src_file), str(self._bin_dir / exe_name(bin_name)))

        # If codec2 was built as a shared library, the executables
        # depend on libcodec2.<ext> at runtime.  Copy any matching file
        # alongside the binaries so the codec works in-place without
        # requiring the user to set LD_LIBRARY_PATH / PATH.
        for lib_file in build_dir.rglob("libcodec2*"):
            if lib_file.is_file() and lib_file.suffix in (".dll", ".so", ".dylib"):
                shutil.copy2(str(lib_file), str(self._bin_dir / lib_file.name))

        return self._bin_dir

    @override
    def license_text(self) -> str:
        return (
            "Codec 2 Open Source Speech Codec\n"
            "Source: https://github.com/drowe67/codec2\n"
            "\n"
            "Codec 2 is licensed under the LGPL 2.1.\n"
            "Commercial use of Codec 2 modes may require licensing.\n"
            "\n"
            "See: https://github.com/drowe67/codec2/blob/master/LICENSE\n"
        )
