"""Per-codec download and build recipes.

Each provider knows how to download, extract, and build a specific
codec's SDO reference implementation from source.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.runners import run_build_command
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupProvider, register_provider
from audio_codecs_suite.setup.platform import detect_compiler


@register_provider
class G722Provider(SetupProvider):
    """Download and build the ITU-T G.722 codec via sippy/libg722.

    Source: https://github.com/sippy/libg722

    Builds the libg722 library with CMake, then compiles the contrib
    CLI wrapper (g722_cli.c) to produce g722_encoder and g722_decoder
    executables that read/write raw 16-bit PCM at 16 kHz.
    """

    codec_name = "g722"
    standard_version: ClassVar[str] = "ITU-T G.722 (11/1988, confirmed 2012)"
    source_version: ClassVar[str] = "sippy/libg722 (git HEAD)"
    required_tools = frozenset({"cmake"})

    SOURCE_URL = "https://github.com/sippy/libg722.git"

    ENCODER_NAME = "g722_encoder"
    DECODER_NAME = "g722_decoder"

    PREBUILT_URLS: ClassVar[dict[str, str]] = {}

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    @override
    def download(self) -> Path:
        """Clone the libg722 repository."""
        source_dir = self.build_dir / "src"
        if source_dir.is_dir():
            return source_dir

        run_build_command(
            ["git", "clone", "--depth", "1", self.SOURCE_URL, str(source_dir)],
            codec_name=self.codec_name,
        )
        return source_dir

    @override
    def build(self, source_dir: Path) -> Path:
        """Build libg722 and the contrib CLI wrapper."""
        self._bin_dir.mkdir(parents=True, exist_ok=True)

        build_dir = source_dir / "build"
        build_dir.mkdir(exist_ok=True)

        run_build_command(
            ["cmake", "-DENABLE_SHARED_LIB=OFF", str(source_dir)],
            codec_name=self.codec_name,
            cwd=build_dir,
        )
        run_build_command(
            ["make"],
            codec_name=self.codec_name,
            cwd=build_dir,
        )

        contrib_dir = Path(__file__).resolve().parent.parent.parent.parent / "contrib"
        compiler = detect_compiler() or "gcc"
        for exe_name in ("g722_encoder", "g722_decoder"):
            run_build_command(
                [
                    compiler,
                    "-O2",
                    "-Wall",
                    f"-I{source_dir}",
                    str(contrib_dir / "g722_cli.c"),
                    f"-L{build_dir}",
                    "-lg722",
                    "-lm",
                    "-o",
                    str(self._bin_dir / exe_name),
                ],
                codec_name=self.codec_name,
            )

        for exe_name in (self.ENCODER_NAME, self.DECODER_NAME):
            if not (self._bin_dir / exe_name).is_file():
                raise BuildError(
                    self.codec_name,
                    f"Built executable '{exe_name}' not found",
                )

        return self._bin_dir

    @override
    def license_text(self) -> str:
        return (
            "ITU-T G.722 Codec (sippy/libg722)\n"
            "Source: https://github.com/sippy/libg722\n"
            "\n"
            "Based on code by Steve Underwood, placed in the public domain.\n"
            "Based on a single channel G.722 codec (Copyright (c) CMU 1993).\n"
            "\n"
            "This software is provided 'as is' without warranty of any kind.\n"
        )
