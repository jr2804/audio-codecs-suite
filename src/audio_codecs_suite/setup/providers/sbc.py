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


@register_provider
class SBCProvider(SetupProvider):
    """Download and build Google's libsbc reference implementation.

    Source: https://github.com/google/libsbc
    Build: ``make`` (esbc encoder, dsbc decoder)

    SBC (Bluetooth Sub-band Codec) is a widely-deployed Bluetooth audio codec.
    mSBC is a speech-specific variant for HFP (Hands-Free Profile) at 16 kHz.
    """

    codec_name = "sbc"
    required_tools = frozenset({"make"})

    SOURCE_URL = "https://github.com/google/libsbc.git"

    ENCODER_NAME = "esbc"
    DECODER_NAME = "dsbc"

    PREBUILT_URLS: ClassVar[dict[str, str]] = {}

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    @override
    def download(self) -> Path:
        """Clone the google/libsbc repository."""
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
        """Build libsbc encoder and decoder using make."""
        self._bin_dir.mkdir(parents=True, exist_ok=True)

        compiler = detect_compiler() or "gcc"
        run_build_command(
            ["make", f"CC={compiler}", "tools"],
            codec_name=self.codec_name,
            cwd=source_dir,
        )

        bin_dir = source_dir / "bin"
        for bin_name in (self.ENCODER_NAME, self.DECODER_NAME):
            src_file = bin_dir / exe_name(bin_name)
            if not src_file.is_file():
                raise BuildError(self.codec_name, f"Built executable '{bin_name}' not found in {bin_dir}")
            shutil.copy2(str(src_file), str(self._bin_dir / exe_name(bin_name)))

        return self._bin_dir

    @override
    def license_text(self) -> str:
        return (
            "SBC (Bluetooth Sub-band Codec)\n"
            "Reference implementation: https://github.com/google/libsbc\n"
            "\n"
            "Licensed under the Apache License 2.0.\n"
            "SBC is defined by the Bluetooth SIG.\n"
            "\n"
            "See: https://www.bluetooth.com/specifications/assigned-numbers/audio\n"
        )
