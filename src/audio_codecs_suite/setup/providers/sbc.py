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
from audio_codecs_suite.setup.platform import detect_compiler


@register_provider
class SBCProvider(SetupProvider):
    """Download and build Google's libsbc reference implementation.

    Source: https://github.com/google/libsbc
    Build: CMake (esbc encoder, dsbc decoder)

    SBC (Bluetooth Sub-band Codec) is a widely-deployed Bluetooth audio codec.
    mSBC is a speech-specific variant for HFP (Hands-Free Profile) at 16 kHz.

    Note: SBC is not an ITU-T or 3GPP SDO — it is defined by the Bluetooth SIG
    and the reference implementation is maintained by Google.
    """

    codec_name = "sbc"
    standard_version: ClassVar[str] = "Bluetooth SIG SBC (Bluetooth 2.0+EDR, 2004)"
    source_version: ClassVar[str] = "google/libsbc (git HEAD)"
    required_tools = frozenset({"cmake", "make"})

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
        """Build libsbc encoder and decoder using CMake."""
        self._bin_dir.mkdir(parents=True, exist_ok=True)

        build_dir = source_dir / "build"
        build_dir.mkdir(parents=True, exist_ok=True)

        compiler = detect_compiler() or "gcc"
        run_build_command(
            ["cmake", "-DCMAKE_C_COMPILER=" + compiler, ".."],
            codec_name=self.codec_name,
            cwd=build_dir,
        )
        run_build_command(
            ["cmake", "--build", ".", "-j"],
            codec_name=self.codec_name,
            cwd=build_dir,
        )

        for exe_name in (self.ENCODER_NAME, self.DECODER_NAME):
            src = build_dir / "tools" / exe_name
            if not src.is_file():
                raise BuildError(self.codec_name, f"Built executable '{exe_name}' not found")
            shutil.copy2(str(src), str(self._bin_dir / exe_name))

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
