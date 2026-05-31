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
from audio_codecs_suite.setup.providers._git import clone_at_commit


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
    PINNED_COMMIT: ClassVar[str] = "6e505650"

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

        clone_at_commit(self.SOURCE_URL, source_dir, self.PINNED_COMMIT, codec_name=self.codec_name)
        return source_dir

    @override
    def build(self, source_dir: Path) -> Path:
        """Build libsbc encoder and decoder using make."""
        self._bin_dir.mkdir(parents=True, exist_ok=True)

        self._patch_esbc_for_msbc(source_dir)

        compiler = detect_compiler() or "gcc"
        run_build_command(
            [*make_command(), f"CC={compiler}", "tools"],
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

    def _patch_esbc_for_msbc(self, source_dir: Path) -> None:
        """Patch tools/esbc.c to add -m flag for mSBC (HFP) encoding.

        The upstream esbc tool only supports standard SBC encoding.  mSBC
        (Bluetooth HFP) requires a different frame structure with sync word
        0xad and fixed parameters (15 blocks, 8 subbands, bitpool 26).
        The libsbc library already supports mSBC at the API level via the
        ``sbc_frame.msbc`` flag, but the CLI tool does not expose it.

        This patch adds ``-m`` to esbc so it can produce proper mSBC frames
        that dsbc (which auto-detects mSBC via sbc_probe) can decode.
        """
        esbc_c = source_dir / "tools" / "esbc.c"
        original = esbc_c.read_text(encoding="utf-8")

        patched = original.replace(
            '        "\\t-h\\t"     "Display help\\n"\n',
            '        "\\t-h\\t"     "Display help\\n"\n        "\\t-m\\t"     "mSBC mode (HFP speech, 16 kHz mono, bitpool 26)\\n"\n',
        ).replace(
            "                case 'h': fprintf(stderr, usage, argv[0]); exit(0);\n                case 'j': frame->mode = SBC_MODE_JOINT_STEREO; break;",
            "                case 'h': fprintf(stderr, usage, argv[0]); exit(0);\n"
            "                case 'm':\n"
            "                    frame->msbc = true;\n"
            "                    frame->nblocks = 15;\n"
            "                    frame->nsubbands = 8;\n"
            "                    frame->bam = SBC_BAM_LOUDNESS;\n"
            "                    frame->bitpool = 26;\n"
            "                    break;\n"
            "                case 'j': frame->mode = SBC_MODE_JOINT_STEREO; break;",
        )

        if patched == original:
            raise BuildError(
                self.codec_name,
                "Failed to patch tools/esbc.c for mSBC support: expected anchor strings not found (upstream source may have changed)",
            )

        esbc_c.write_text(patched, encoding="utf-8")
