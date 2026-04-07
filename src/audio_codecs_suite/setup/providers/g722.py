"""Per-codec download and build recipes.

Each provider knows how to download, extract, and build a specific
codec's SDO reference implementation from source.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.runners import run_build_command
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupProvider, register_provider
from audio_codecs_suite.setup.platform import detect_build_tools, detect_compiler


@register_provider
class G722Provider(SetupProvider):
    """Download and build the ITU-T G.722 codec via sippy/libg722.

    Source: https://github.com/sippy/libg722

    Builds the libg722 library with CMake, then compiles the contrib
    CLI wrapper (g722_cli.c) to produce g722_encoder and g722_decoder
    executables that read/write raw 16-bit PCM at 16 kHz.
    """

    codec_name = "g722"

    SOURCE_URL = "https://github.com/sippy/libg722.git"

    ENCODER_NAME = "g722_encoder"
    DECODER_NAME = "g722_decoder"

    PREBUILT_URLS: ClassVar[dict[str, str]] = {}

    def __init__(self, config: CodecConfig | None = None) -> None:
        super().__init__(config)
        self._bin_dir = self.build_dir / "bin"

    @property
    def encoder_name(self) -> str:
        """Filename of the encoder executable."""
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        """Filename of the decoder executable."""
        return self.DECODER_NAME

    @property
    def encoder_path(self) -> Path:
        """Path to the built encoder executable."""
        return self._bin_dir / self.ENCODER_NAME

    @property
    def decoder_path(self) -> Path:
        """Path to the built decoder executable."""
        return self._bin_dir / self.DECODER_NAME

    @override
    def is_available(self) -> bool:
        """Check if a C compiler and cmake are available."""
        compiler = detect_compiler()
        tools = detect_build_tools()
        return compiler is not None and "cmake" in tools

    @override
    def download(self) -> Path:
        """Clone the libg722 repository.

        Returns:
            Path to the cloned source directory.
        """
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
        """Build libg722 and the contrib CLI wrapper.

        Args:
            source_dir: Directory containing the cloned libg722 source.

        Returns:
            Path to the directory containing built executables.
        """
        self._bin_dir.mkdir(parents=True, exist_ok=True)

        # Build libg722 with CMake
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

        # Build contrib CLI wrapper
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
        """Return license information for the G.722 reference code."""
        return (
            "ITU-T G.722 Codec (sippy/libg722)\n"
            "Source: https://github.com/sippy/libg722\n"
            "\n"
            "Based on code by Steve Underwood, placed in the public domain.\n"
            "Based on a single channel G.722 codec (Copyright (c) CMU 1993).\n"
            "\n"
            "This software is provided 'as is' without warranty of any kind.\n"
        )


