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
from audio_codecs_suite.setup.platform import detect_compiler, exe_name, make_command
from audio_codecs_suite.setup.providers._git import clone_at_tag


@register_provider
class LC3Provider(SetupProvider):
    """Download and build the Bluetooth SIG LC3 codec from google/liblc3.

    Source: https://github.com/google/liblc3
    Build: ``make LC3_PLUS=0 LC3_PLUS_HR=0`` (LC3-only, no LC3plus features)

    Produces ``elc3`` (encoder) and ``dlc3`` (decoder) CLI tools.
    Both read WAV files directly.
    """

    codec_name = "lc3"
    standard_version: ClassVar[str] = "Bluetooth SIG LC3 (Bluetooth 5.2+, 2020)"
    source_version: ClassVar[str] = "google/liblc3 v1.1.3"
    required_tools = frozenset({"make"})

    SOURCE_URL = "https://github.com/google/liblc3.git"
    PINNED_TAG: ClassVar[str] = "v1.1.3"

    ENCODER_NAME = "elc3"
    DECODER_NAME = "dlc3"

    PREBUILT_URLS: ClassVar[dict[str, str]] = {}

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    @override
    def download(self) -> Path:
        """Clone the google/liblc3 repository."""
        source_dir = self.build_dir / "src"
        if source_dir.is_dir():
            return source_dir

        clone_at_tag(self.SOURCE_URL, source_dir, self.PINNED_TAG, codec_name=self.codec_name)
        return source_dir

    @override
    def build(self, source_dir: Path) -> Path:
        """Build the LC3 encoder (elc3) and decoder (dlc3) tools.

        Builds LC3-only (no LC3plus features) via ``LC3_PLUS=0 LC3_PLUS_HR=0``.
        """
        self._bin_dir.mkdir(parents=True, exist_ok=True)

        compiler = detect_compiler() or "gcc"
        run_build_command(
            [*make_command(), f"CC={compiler}", "LC3_PLUS=0", "LC3_PLUS_HR=0", "tools"],
            codec_name=self.codec_name,
            cwd=source_dir,
        )

        for bin_name in (self.ENCODER_NAME, self.DECODER_NAME):
            exe_file = source_dir / "bin" / exe_name(bin_name)
            if not exe_file.is_file():
                raise BuildError(self.codec_name, f"Built executable '{bin_name}' not found in bin/")
            shutil.copy2(str(exe_file), str(self._bin_dir / exe_name(bin_name)))

        return self._bin_dir

    @override
    def license_text(self) -> str:
        return (
            "LC3 Bluetooth SIG Codec (specified in LE Audio)\n"
            "Source: https://github.com/google/liblc3\n"
            "\n"
            "LC3 is royalty-free for implementations conforming to the Bluetooth\n"
            "SIG specification. Commercial use may require licensing from\n"
            "the patent holders listed in the Bluetooth SIG patent pool.\n"
            "\n"
            "See: https://www.bluetooth.com/specifications/leases/\n"
            "    https://www.bluetooth.com/specifications/specs/\n"
        )
