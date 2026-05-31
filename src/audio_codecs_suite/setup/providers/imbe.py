"""Per-codec download and build recipes for IMBE (via g4klx/imbe_vocoder + AMBETools).

Clones two repos from GitHub and builds them with ``make``:
- ``g4klx/imbe_vocoder`` → static library ``imbe.a``
- ``g4klx/AMBETools`` → ``wav2ambe`` (encoder) + ``ambe2wav`` (decoder)

Requires ``g++``, ``make``, and ``libsndfile`` development headers.

On Linux: ``apt install libsndfile1-dev`` (or equivalent for your distro).
On macOS: ``brew install libsndfile``.
On Windows (MSYS2): ``pacman -S mingw-w64-ucrt-x86_64-libsndfile``.
On Windows (winlibs): libsndfile is not included — use MSYS2 or install separately.

Supports building on Linux, macOS, and Windows (MinGW/MSYS2).
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.runners import run_build_command
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupProvider, register_provider
from audio_codecs_suite.setup.platform import exe_name, make_command
from audio_codecs_suite.setup.providers._git import clone_at_commit

_IMBE_VOCODER_REPO = "https://github.com/g4klx/imbe_vocoder.git"
_IMBE_VOCODER_COMMIT = "8a6800d3"
_AMBETOOLS_REPO = "https://github.com/g4klx/AMBETools.git"
_AMBETOOLS_COMMIT = "cc5501bd"

# Standard include paths to search for sndfile.h
_INCLUDE_SEARCH_PATHS = [
    "/usr/include",
    "/usr/local/include",
    "/opt/homebrew/include",
    "/mingw64/include",
    "/ucrt64/include",
]


def _has_sndfile_header() -> bool:
    """Check if sndfile.h is available in standard include paths."""
    return any(Path(path, "sndfile.h").is_file() for path in _INCLUDE_SEARCH_PATHS)


@register_provider
class IMBEProvider(SetupProvider):
    """Download and build IMBE codec tools: wav2ambe + ambe2wav.

    Uses g4klx/imbe_vocoder (P25 IMBE software encoder/decoder by Pavel Yazev)
    via the g4klx/AMBETools CLI wrapper.  GPLv2 licensed.

    Requires g++, make, and libsndfile-dev.
    On Windows: use MSYS2/MinGW64 environment with g++, make, and libsndfile.
    """

    codec_name = "imbe"
    required_tools = frozenset({"make", "g++"})
    standard_version: ClassVar[str] = "TIA-102.BABA-1 (P25 IMBE Vocoder)"
    source_version: ClassVar[str] = "g4klx/imbe_vocoder + AMBETools (20230907)"

    ENCODER_NAME = "wav2ambe"
    DECODER_NAME = "ambe2wav"

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    @override
    def is_available(self) -> bool:
        """Check for g++, make, and libsndfile headers."""
        if not super().is_available():
            return False
        # Check for sndfile.h (required by AMBETools WAVFileReader/Writer)
        return _has_sndfile_header()

    @override
    def download(self) -> Path:
        """Clone imbe_vocoder and AMBETools from GitHub."""
        source_dir = self.build_dir / "src"
        source_dir.mkdir(parents=True, exist_ok=True)

        imbe_dir = source_dir / "imbe_vocoder"
        ambe_dir = source_dir / "AMBETools"

        if not imbe_dir.is_dir():
            clone_at_commit(_IMBE_VOCODER_REPO, imbe_dir, _IMBE_VOCODER_COMMIT, codec_name=self.codec_name)

        if not ambe_dir.is_dir():
            clone_at_commit(_AMBETOOLS_REPO, ambe_dir, _AMBETOOLS_COMMIT, codec_name=self.codec_name)

        return source_dir

    @override
    def build(self, source_dir: Path) -> Path:
        """Build imbe_vocoder library + AMBETools CLI binaries."""
        self._bin_dir.mkdir(parents=True, exist_ok=True)

        imbe_dir = source_dir / "imbe_vocoder"
        ambe_dir = source_dir / "AMBETools"

        # Build imbe_vocoder static library
        imbe_lib = imbe_dir / "src" / "lib" / "imbe.a"
        if not imbe_lib.is_file():
            run_build_command(
                [*make_command(), "-j"],
                codec_name=self.codec_name,
                cwd=imbe_dir / "src" / "lib",
            )

        # Build AMBETools (expects imbe_vocoder at ../../imbe_vocoder relative to AMBETools)
        # The directory layout already matches since both are under source_dir
        encoder_bin = ambe_dir / "WAV2AMBE" / exe_name("wav2ambe")
        decoder_bin = ambe_dir / "AMBE2WAV" / exe_name("ambe2wav")

        if not encoder_bin.is_file() or not decoder_bin.is_file():
            run_build_command(
                [*make_command(), "-j"],
                codec_name=self.codec_name,
                cwd=ambe_dir,
            )

        # Copy binaries to install dir (with platform-correct naming)
        for sub_dir, bin_name in [
            ("WAV2AMBE", "wav2ambe"),
            ("AMBE2WAV", "ambe2wav"),
        ]:
            src = ambe_dir / sub_dir / exe_name(bin_name)
            if not src.is_file():
                # Fallback: try without .exe (some MinGW setups produce no extension)
                src = ambe_dir / sub_dir / bin_name
            dst = self._bin_dir / exe_name(bin_name)
            if src.is_file():
                shutil.copy2(str(src), str(dst))
            else:
                msg = f"Build output not found: {ambe_dir / sub_dir / bin_name}"
                raise BuildError(self.codec_name, msg)

        return self._bin_dir

    @override
    def license_text(self) -> str:
        return (
            "IMBE Vocoder — TIA-102.BABA-1 (APCO Project 25 Phase 1)\n"
            "\n"
            "Encoder/Decoder: g4klx/imbe_vocoder by Pavel Yazev — GPLv2\n"
            "  https://github.com/g4klx/imbe_vocoder\n"
            "\n"
            "CLI tools: g4klx/AMBETools by Jonathan Naylor G4KLX — GPLv2\n"
            "  https://github.com/g4klx/AMBETools\n"
            "\n"
            "Note: This software implementation is for educational and\n"
            "evaluation purposes. The IMBE vocoder is subject to patents\n"
            "held by DVSI (Digital Voice Systems, Inc.).\n"
        )
