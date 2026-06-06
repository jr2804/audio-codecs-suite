"""Per-codec download and build recipes for G.718.

Downloads the ITU-T G.718 (2011-01) fixed-point source including Annex B (SWB),
applies patches for modern GCC compatibility, and builds encoder/decoder executables.

We build only Part 3 (SWB Annex B), which is a superset supporting NB (8 kHz),
WB (16 kHz), and SWB (32 kHz) modes.

On Windows, the ITU archive includes pre-built Part 1 binaries (NB + WB only)
under both ``bin_gcc/`` and ``bin_msvc/``. These are used as a fallback when
no compiler is available — NB (8 kHz) and WB (16 kHz) modes work, but
SWB (32 kHz) requires building Part 3 from source.

Supports building on Linux, macOS, and Windows (MinGW/MSYS2).
"""

from __future__ import annotations

import platform
import re
import shutil
import zipfile
from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.runners import run_build_command
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupProvider, register_provider
from audio_codecs_suite.setup.platform import exe_name, has_mingw_toolchain, make_command, math_lib_flag
from audio_codecs_suite.setup.providers._download import download_file
from audio_codecs_suite.setup.providers._extract import safe_extract_zip
from audio_codecs_suite.setup.providers._itu_helpers import patch_typedef_gcc

_DOWNLOAD_URL = "https://www.itu.int/rec/dologin.asp?lang=e&id=T-REC-G.718-201101-I!Cor3!SOFT-ZST-E&type=items"

# Directory names inside the ITU ZIP
_PART1_DIR = "G.718_V1.6_Part1_fixed_point_MB_26072010"
_PART3_DIR = "G.718_V1.6_Part3_swb_mono_AnnexB_26072010"


@register_provider
class G718Provider(SetupProvider):
    """Download and build ITU-T G.718 (fixed-point incl. Annex B SWB).

    Source: ITU-T software package (V1.6 Part 3, SWB Annex B)
    Supports NB (8 kHz), WB (16 kHz), SWB (32 kHz).
    Bitrates: 8–48 kbps depending on mode.

    On Windows, pre-built Part 1 binaries (NB + WB) are used as fallback
    when no compiler is available. SWB (32 kHz) requires building Part 3
    from source with MinGW/GCC.

    Build requirements: gcc, make.
    On Windows: use MSYS2/MinGW64 environment with gcc and make.
    """

    codec_name = "g718"
    required_tools = frozenset({"make"})
    standard_version: ClassVar[str] = "ITU-T G.718 (2011-01) incl. Annex B"
    source_version: ClassVar[str] = "V1.6 Part 3 SWB Annex B (2010-07)"

    ENCODER_NAME = "vbr_enc"
    DECODER_NAME = "vbr_dec"

    PREBUILT_URLS: ClassVar[dict[str, str]] = {}

    SOURCE_URL = _DOWNLOAD_URL
    ZIP_FILENAME = "T-REC-G.718-201101-I-SOFT-ZST-E.zip"

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    @override
    def setup(self) -> Path:
        """G.718 setup: try pre-built Windows binaries, then build Part 3."""
        if self.is_installed():
            return self.build_dir / "bin"

        # Download + extract (always needed — either for pre-built or source)
        self.build_dir.mkdir(parents=True, exist_ok=True)
        try:
            source_dir = self.download()
        except BuildError:
            raise
        except Exception as exc:
            raise BuildError(self.codec_name, f"Download failed: {exc}") from exc

        # On Windows: try pre-built Part 1 binaries (NB + WB only)
        # when no MinGW toolchain is present. The prebuilt binaries
        # ship in Cygwin-built form and require cygwin1.dll at
        # runtime, which a MinGW-only system does not have — so
        # prefer the source build (Part 3) in that case.
        if platform.system().lower() == "windows" and not has_mingw_toolchain():
            prebuilt = self._try_prebuilt_part1()
            if prebuilt is not None:
                return prebuilt

        # Build Part 3 from source (full NB + WB + SWB support)
        if not self.is_available():
            raise BuildError(self.codec_name, "Prerequisites not met")

        try:
            return self.build(source_dir)
        except BuildError:
            raise
        except Exception as exc:
            raise BuildError(self.codec_name, f"Build failed: {exc}") from exc

    @override
    def download(self) -> Path:
        """Download the ITU-T G.718 software package."""
        source_dir = self.build_dir / "src"
        soft_dir = source_dir / "Soft"
        part3_dir = soft_dir / _PART3_DIR
        if part3_dir.is_dir():
            return part3_dir

        zip_file = self.build_dir / self.ZIP_FILENAME
        if not zip_file.is_file():
            download_file(self.SOURCE_URL, zip_file)

        source_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zip_file) as zf:
            safe_extract_zip(zf, source_dir)

        if not part3_dir.is_dir():
            msg = f"Expected directory not found: {part3_dir}"
            raise BuildError(self.codec_name, msg)

        return part3_dir

    @override
    def build(self, source_dir: Path) -> Path:
        """Build G.718 encoder and decoder from Part 3 (SWB Annex B)."""
        self._ensure_bin_dir()

        workspace_dir = source_dir / "workspace"
        makefile = workspace_dir / "makefile"

        if not makefile.is_file():
            msg = f"Makefile not found: {makefile}"
            raise BuildError(self.codec_name, msg)

        self._patch_makefile(makefile)

        # Patch typedef.h for GCC/MinGW — the ITU typedef.h has no
        # __GNUC__ branch, so Word16/Word32/Flag types are undefined.
        patch_typedef_gcc(source_dir / "src" / "basic_op")

        # Create required directories
        bin_gcc = source_dir / "bin_gcc"
        build_dir = workspace_dir / "build"
        bin_gcc.mkdir(parents=True, exist_ok=True)
        build_dir.mkdir(parents=True, exist_ok=True)

        run_build_command(
            [*make_command()],
            codec_name=self.codec_name,
            cwd=workspace_dir,
        )

        # Copy binaries from bin_gcc/
        for bin_name in (self.ENCODER_NAME, self.DECODER_NAME):
            # On Windows/MinGW, output may have .exe extension
            src = bin_gcc / exe_name(bin_name)
            if not src.is_file():
                src = bin_gcc / bin_name  # fallback: no extension
            dst = self._bin_dir / exe_name(bin_name)
            if src.is_file():
                shutil.copy2(str(src), str(dst))
            else:
                msg = f"Build output not found: {bin_gcc / bin_name}"
                raise BuildError(self.codec_name, msg)

        return self._bin_dir

    @override
    def license_text(self) -> str:
        return (
            "ITU-T G.718 — Audio coding at 8, 12, 16, 24, 32 kbps\n"
            "Including Annex B — SWB extension\n"
            "\n"
            "© 2010-2011 ITU-T.\n"
            "Available for evaluation purposes.\n"
            "\n"
            "Reference: https://www.itu.int/rec/T-REC-G.718\n"
        )

    def _try_prebuilt_part1(self) -> Path | None:
        """Check for pre-built Part 1 binaries in the extracted archive.

        The ITU ZIP contains pre-built Windows .exe files under
        Part1/bin_gcc/ and Part1/bin_msvc/. Both are usable regardless
        of which compiler produced them.

        Note: Part 1 binaries only support NB (8 kHz) and WB (16 kHz).
        SWB (32 kHz) requires building Part 3 from source.
        """
        source_dir = self.build_dir / "src"
        soft_dir = source_dir / "Soft"
        part1_dir = soft_dir / _PART1_DIR

        if not part1_dir.is_dir():
            return None

        self._ensure_bin_dir()

        # Try bin_gcc first, then bin_msvc
        for bin_subdir in ("bin_gcc", "bin_msvc"):
            bin_dir = part1_dir / bin_subdir
            enc = bin_dir / "vbr_enc.exe"
            dec = bin_dir / "vbr_dec.exe"
            if enc.is_file() and dec.is_file():
                shutil.copy2(str(enc), str(self._bin_dir / exe_name("vbr_enc")))
                shutil.copy2(str(dec), str(self._bin_dir / exe_name("vbr_dec")))
                if self.is_installed():
                    return self._bin_dir

        return None

    @staticmethod
    def _patch_makefile(makefile: Path) -> None:
        """Patch ITU makefile for modern GCC and cross-platform build."""
        text = makefile.read_text()

        # Replace brace expansion in CFLAGS_INC with explicit -I paths
        # (brace expansion is a bash feature, not available in Windows make)
        text = re.sub(
            r"CFLAGS_INC\s*[+?]?=\s*.*",
            (
                "CFLAGS_INC ="
                " -I../src/lib_enc_fx"
                " -I../src/lib_dec_fx"
                " -I../src/lib_com_fx"
                " -I../src/music_enh_lib_fx"
                " -I../src/SWB_fx"
                " -I../src/basic_math"
                " -I../src/basic_op"
            ),
            text,
            count=1,
        )

        # Replace strict C99 flags with -fcommon for modern GCC
        text = text.replace(
            "-Wall -pedantic -ansi -std=c9x",
            "-Wall -fcommon",
        )

        # Add platform-correct math library flag (-lm on Unix, nothing on Windows)
        math_flags = " ".join(math_lib_flag())
        if "-lm" in text:
            text = text.replace("-lm", math_flags)
        elif math_flags:
            # Append math flag to link line if present
            text = re.sub(
                r"(-lm)",
                math_flags,
                text,
            )

        # Static linking — no DLL dependencies at runtime
        if "-static" not in text:
            text = re.sub(
                r"(\$\{?CC\}?\s)",
                r"\1-static ",
                text,
            )

        makefile.write_text(text)
