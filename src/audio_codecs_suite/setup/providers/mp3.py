"""Per-codec download and build recipes for MP3 (LAME encoder + mpg123 decoder).

Downloads, configures, and builds LAME (encoder) and mpg123 (decoder)
from source. Both use standard autotools build chains.
"""

from __future__ import annotations

import tarfile
import zipfile
from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.runners import run_build_command
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupProvider, register_provider
from audio_codecs_suite.setup.platform import detect_compiler

_LAME_VERSION = "3.100"
_MPG123_VERSION = "1.32.10"

_LAME_URL = (
    f"https://sourceforge.net/projects/lame/files/lame/"
    f"{_LAME_VERSION}/lame-{_LAME_VERSION}.tar.gz/download"
)
_MPG123_URL = (
    f"https://sourceforge.net/projects/mpg123/files/mpg123/"
    f"{_MPG123_VERSION}/mpg123-{_MPG123_VERSION}.tar.bz2/download"
)


@register_provider
class MP3Provider(SetupProvider):
    """Download and build MP3 codec tools: LAME (encoder) + mpg123 (decoder).

    LAME is the standard MP3 encoder (LGPL v2.1+).
    mpg123 is the standard MP3 decoder (LGPL v2.1).
    """

    codec_name = "mp3"
    required_tools = frozenset({"make"})
    standard_version: ClassVar[str] = "ISO/IEC 11172-3 / 13818-3 (MP3/MPEG Audio Layer III)"
    source_version: ClassVar[str] = f"LAME {_LAME_VERSION} + mpg123 {_MPG123_VERSION}"

    ENCODER_NAME = "lame"
    DECODER_NAME = "mpg123"

    PREBUILT_URLS: ClassVar[dict[str, str]] = {}

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    @override
    def download(self) -> Path:
        """Download LAME and mpg123 source archives."""
        source_dir = self.build_dir / "src"
        source_dir.mkdir(parents=True, exist_ok=True)

        lame_dir = source_dir / f"lame-{_LAME_VERSION}"
        mpg123_dir = source_dir / f"mpg123-{_MPG123_VERSION}"

        # Download + extract LAME
        if not lame_dir.is_dir():
            lame_tar = source_dir / f"lame-{_LAME_VERSION}.tar.gz"
            if not lame_tar.is_file():
                run_build_command(
                    ["curl", "-fsSL", "-o", str(lame_tar), "-L", _LAME_URL],
                    codec_name=self.codec_name,
                )
            with tarfile.open(lame_tar) as tf:
                tf.extractall(source_dir)

        # Download + extract mpg123
        if not mpg123_dir.is_dir():
            mpg123_tar = source_dir / f"mpg123-{_MPG123_VERSION}.tar.bz2"
            if not mpg123_tar.is_file():
                run_build_command(
                    ["curl", "-fsSL", "-o", str(mpg123_tar), "-L", _MPG123_URL],
                    codec_name=self.codec_name,
                )
            with tarfile.open(mpg123_tar) as tf:
                tf.extractall(source_dir)

        return source_dir

    @override
    def build(self, source_dir: Path) -> Path:
        """Build LAME encoder and mpg123 decoder from source."""
        self._bin_dir.mkdir(parents=True, exist_ok=True)
        nproc = str(len(__import__("os").sched_getaffinity(0))) if hasattr(__import__("os"), "sched_getaffinity") else "4"

        # Build LAME encoder
        lame_dir = source_dir / f"lame-{_LAME_VERSION}"
        lame_install = self.build_dir / "lame-install"
        if not (lame_install / "bin" / "lame").is_file():
            run_build_command(
                ["./configure", "--disable-shared", "--enable-static",
                 f"--prefix={lame_install}"],
                codec_name=self.codec_name,
                cwd=lame_dir,
            )
            run_build_command(
                ["make", f"-j{nproc}"],
                codec_name=self.codec_name,
                cwd=lame_dir,
            )
            run_build_command(
                ["make", "install"],
                codec_name=self.codec_name,
                cwd=lame_dir,
            )

        # Build mpg123 decoder
        mpg123_dir = source_dir / f"mpg123-{_MPG123_VERSION}"
        mpg123_install = self.build_dir / "mpg123-install"
        if not (mpg123_install / "bin" / "mpg123").is_file():
            run_build_command(
                ["./configure", "--disable-shared", "--enable-static",
                 f"--prefix={mpg123_install}"],
                codec_name=self.codec_name,
                cwd=mpg123_dir,
            )
            run_build_command(
                ["make", f"-j{nproc}"],
                codec_name=self.codec_name,
                cwd=mpg123_dir,
            )
            run_build_command(
                ["make", "install"],
                codec_name=self.codec_name,
                cwd=mpg123_dir,
            )

        # Copy binaries to bin dir
        import shutil

        shutil.copy2(lame_install / "bin" / "lame", self._bin_dir / "lame")
        shutil.copy2(mpg123_install / "bin" / "mpg123", self._bin_dir / "mpg123")

        return self._bin_dir

    @override
    def license_text(self) -> str:
        return (
            "MP3 Audio Layer III — ISO/IEC 11172-3 / 13818-3\n"
            "\n"
            f"Encoder: LAME {_LAME_VERSION} — LGPL v2.1+\n"
            "  https://lame.sourceforge.net/\n"
            "\n"
            f"Decoder: mpg123 {_MPG123_VERSION} — LGPL v2.1\n"
            "  https://www.mpg123.de/\n"
        )
