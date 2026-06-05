"""Per-codec download and build recipes.

Each provider knows how to download, extract, and build a specific
codec's SDO reference implementation from source.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.runners import run_build_command
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupProvider, register_provider
from audio_codecs_suite.setup.platform import detect_compiler, exe_name, make_command
from audio_codecs_suite.setup.providers._git import clone_at_tag
from audio_codecs_suite.setup.providers._shims import prepend_shims_to_path


@register_provider
class LC3PlusProvider(SetupProvider):
    """Download and build the LC3plus codec (ETSI TS 103 634).

    Source: https://github.com/arkq/LC3plus

    Builds the floating-point version from src/floating_point/ using make.
    The resulting LC3plus executable handles both encoding and decoding,
    reading/writing WAV files directly.
    """

    codec_name = "lc3plus"
    standard_version: ClassVar[str] = "ETSI TS 103 634 v1.5.1 (08/2023)"
    source_version: ClassVar[str] = "arkq/LC3plus v1.6.1"
    required_tools = frozenset({"make"})

    SOURCE_URL = "https://github.com/arkq/LC3plus.git"
    PINNED_TAG: ClassVar[str] = "v1.6.1"

    ENCODER_NAME = "LC3plus"
    DECODER_NAME = "LC3plus"

    PREBUILT_URLS: ClassVar[dict[str, str]] = {}

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    @override
    def download(self) -> Path:
        """Clone the LC3plus repository."""
        source_dir = self.build_dir / "src"
        if source_dir.is_dir():
            return source_dir

        clone_at_tag(self.SOURCE_URL, source_dir, self.PINNED_TAG, codec_name=self.codec_name)
        return source_dir

    @override
    def build(self, source_dir: Path) -> Path:
        """Build the LC3plus floating-point codec."""
        self._ensure_bin_dir()

        # The upstream Makefile invokes ``cmp -s`` to compare build-flag
        # fingerprints.  On winlibs MinGW there is no cmp, so we add
        # our compiled shims to PATH.
        prepend_shims_to_path()

        float_dir = source_dir / "src" / "floating_point"
        if not float_dir.is_dir():
            raise BuildError(
                self.codec_name,
                f"Floating-point source dir not found at {float_dir}",
            )

        if sys.platform == "win32":
            self._patch_makefile_for_windows(float_dir / "makefile")

        compiler = detect_compiler()
        build_dir = float_dir / "build"
        build_dir.mkdir(exist_ok=True)
        run_build_command(
            [*make_command(), f"CC={compiler}", "OPTIM=2"],
            codec_name=self.codec_name,
            cwd=float_dir,
        )

        exe_file = float_dir / exe_name("LC3plus")
        if not exe_file.is_file():
            raise BuildError(
                self.codec_name,
                "Built executable 'LC3plus' not found",
            )

        shutil.copy2(str(exe_file), str(self._bin_dir / exe_name("LC3plus")))
        return self._bin_dir

    @staticmethod
    def _patch_makefile_for_windows(makefile: Path) -> None:
        """Patch LC3plus Makefile for Windows/MinGW compatibility."""
        if not makefile.is_file():
            return
        content = makefile.read_text()
        content = content.replace("mkdir -p $(BUILD)", "mkdir $(BUILD) 2>nul || cd .")
        makefile.write_text(content)

    @override
    def license_text(self) -> str:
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
