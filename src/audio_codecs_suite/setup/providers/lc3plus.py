"""Per-codec download and build recipes.

Each provider knows how to download, extract, and build a specific
codec's SDO reference implementation from source.
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.runners import run_build_command
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupProvider, register_provider
from audio_codecs_suite.setup.platform import detect_build_tools, detect_compiler


@register_provider
class LC3PlusProvider(SetupProvider):
    """Download and build the LC3plus codec (ETSI TS 103 634).

    Source: https://github.com/arkq/LC3plus

    Builds the floating-point version from src/floating_point/ using make.
    The resulting LC3plus executable handles both encoding and decoding,
    reading/writing WAV files directly.
    """

    codec_name = "lc3plus"

    SOURCE_URL = "https://github.com/arkq/LC3plus.git"

    ENCODER_NAME = "LC3plus"
    DECODER_NAME = "LC3plus"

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
        """Check if a C compiler and make are available."""
        compiler = detect_compiler()
        tools = detect_build_tools()
        return compiler is not None and "make" in tools

    @override
    def download(self) -> Path:
        """Clone the LC3plus repository.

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
        """Build the LC3plus floating-point codec.

        Args:
            source_dir: Directory containing the cloned LC3plus source.

        Returns:
            Path to the directory containing built executables.
        """
        self._bin_dir.mkdir(parents=True, exist_ok=True)

        fp_dir = source_dir / "src" / "floating_point"
        if not fp_dir.is_dir():
            raise BuildError(
                self.codec_name,
                f"Floating-point source dir not found at {fp_dir}",
            )

        compiler = detect_compiler() or "gcc"
        run_build_command(
            ["make", f"CC={compiler}", "OPTIM=2"],
            codec_name=self.codec_name,
            cwd=fp_dir,
        )

        exe_src = fp_dir / "LC3plus"
        if not exe_src.is_file():
            raise BuildError(
                self.codec_name,
                "Built executable 'LC3plus' not found",
            )

        shutil.copy2(str(exe_src), str(self._bin_dir / "LC3plus"))
        return self._bin_dir

    @override
    def license_text(self) -> str:
        """Return license information for the LC3plus reference code."""
        return (
            "LC3plus Codec (ETSI TS 103 634)\n"
            "Source: https://github.com/arkq/LC3plus\n"
            "\n"
            "Copyright licence is solely granted through ETSI Intellectual\n"
            "Property Rights Policy, 3rd April 2019. No patent licence is\n"
            "granted by implication, estoppel or otherwise.\n"
            "\n"
            "See ETSI website for full terms: https://www.etsi.org/\n"
        )
