"""Per-codec download and build recipes.

Each provider knows how to download, extract, and build a specific
codec's SDO reference implementation from source.
"""

from __future__ import annotations

import os
import platform
import shutil
import zipfile
from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.runners import run_build_command
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupProvider, register_provider
from audio_codecs_suite.setup.platform import detect_compiler, exe_name, make_command, math_lib_flag
from audio_codecs_suite.setup.providers._download import download_file
from audio_codecs_suite.setup.providers._extract import safe_extract_zip
from audio_codecs_suite.setup.providers._git import clone_at_tag

# ── Shared helpers for ITU-T ZIP-download codecs ──────────────────────────


def _find_source_dir(extract_dir: Path, marker: str) -> Path | None:
    """Find source directory containing *marker* file."""
    marker_lower = marker.lower()
    for root, _dirs, files in os.walk(extract_dir):
        if marker_lower in {f.lower() for f in files}:
            return Path(root)
    return None


def _patch_typedef_gcc(source_dir: Path) -> None:
    """Add __GNUC__ support to TYPEDEF.H if needed."""
    for name in ("TYPEDEF.H", "typedef.h"):
        typedef_h = source_dir / name
        if typedef_h.is_file():
            content = typedef_h.read_text()
            if "#elif defined(__GNUC__)" not in content:
                gcc_block = (
                    "#elif defined(__GNUC__)\n"
                    "/* GCC on Linux x86/x86_64 */\n"
                    "typedef short int   Word16;\n"
                    "typedef int         Word32;\n"
                    "typedef int         Flag;\n"
                )
                content = content.replace(
                    "#else\n#error  COMPILER NOT TESTED typedef.h needs to be updated, see readme",
                    f"{gcc_block}#else\n#error  COMPILER NOT TESTED typedef.h needs to be updated, see readme",
                )
                typedef_h.write_text(content)
            return


def _rename_to_lowercase(source_dir: Path) -> None:
    """Rename all .C, .H, .MAK files to lowercase."""
    for item in source_dir.iterdir():
        if item.suffix.upper() in {".C", ".H", ".MAK"}:
            lower_name = item.name.lower()
            if item.name != lower_name:
                item.rename(source_dir / lower_name)


def _compile_and_link(
    source_dir: Path,
    compiler: str,
    c_files: list[str],
    output_name: str,
    codec_name: str,
) -> None:
    """Compile .c files to .o, then link into *output_name*."""
    cflags = ["-Wall", "-O2"]
    for c_file in c_files:
        src_file = source_dir / c_file
        if not src_file.is_file():
            raise BuildError(codec_name, f"Source file not found: {c_file}")
        obj_file = source_dir / c_file.replace(".c", ".o")
        run_build_command(
            [compiler] + cflags + ["-c", str(src_file), "-o", str(obj_file)],
            codec_name=codec_name,
        )

    obj_files = [str(source_dir / f.replace(".c", ".o")) for f in c_files]
    exe_file = source_dir / output_name
    run_build_command(
        [compiler] + obj_files + [*math_lib_flag(), "-o", str(exe_file)],
        codec_name=codec_name,
    )


def _download_itu_zip(url: str, zip_name: str, build_dir: Path) -> Path:
    """Download an ITU-T ZIP and return the source dir."""
    source_dir = build_dir / "src"
    if source_dir.is_dir():
        return source_dir

    zip_file = build_dir / zip_name
    zip_file.parent.mkdir(parents=True, exist_ok=True)
    if not zip_file.is_file():
        download_file(url, zip_file)

    extract_dir = build_dir / "extract"
    extract_dir.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(zip_file, "r") as z:
        safe_extract_zip(z, extract_dir)

    return source_dir


# ── Shared STL base for codecs that live in the ITU-T Software Tool Library ─


class _STLProvider(SetupProvider):
    """Base for ITU-T codecs delivered via openitu/STL (G.191).

    The STL contains G.711, G.722, G.726, G.727, G.728 among others.
    Subclasses specify the CMake target for their specific codec.
    """

    required_tools: ClassVar[frozenset[str]] = frozenset({"cmake"})

    ENCODER_NAME: ClassVar[str] = ""
    DECODER_NAME: ClassVar[str] = ""
    _cmake_target: ClassVar[str] = ""

    SOURCE_URL = "https://github.com/openitu/STL.git"
    PINNED_TAG: ClassVar[str] = "v2024"
    PREBUILT_URLS: ClassVar[dict[str, str]] = {}

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    @override
    def download(self) -> Path:
        """Clone the openitu/STL repository."""
        source_dir = self.build_dir / "src"
        if source_dir.is_dir():
            return source_dir

        clone_at_tag(self.SOURCE_URL, source_dir, self.PINNED_TAG, codec_name=self.codec_name)
        return source_dir

    @override
    def build(self, source_dir: Path) -> Path:
        """Build the codec tool from the STL CMake project."""
        self._bin_dir.mkdir(parents=True, exist_ok=True)

        cmake_build_dir = source_dir / "build"
        cmake_build_dir.mkdir(parents=True, exist_ok=True)

        cmake_configured = (cmake_build_dir / "Makefile").is_file()
        if not cmake_configured:
            run_build_command(
                ["cmake", "-DCMAKE_POLICY_VERSION_MINIMUM=3.5", ".."],
                codec_name=self.codec_name,
                cwd=cmake_build_dir,
            )

        run_build_command(
            ["cmake", "--build", ".", "--target", self._cmake_target],
            codec_name=self.codec_name,
            cwd=cmake_build_dir,
        )

        exe_file = cmake_build_dir / "bin" / exe_name(self.ENCODER_NAME)
        if not exe_file.is_file():
            raise BuildError(self.codec_name, f"Built executable '{self.ENCODER_NAME}' not found")
        shutil.copy2(str(exe_file), str(self._bin_dir / exe_name(self.ENCODER_NAME)))

        return self._bin_dir

    @override
    def license_text(self) -> str:
        return (
            "ITU-T Software Tool Library (G.191)\n"
            "Source: https://github.com/openitu/STL\n"
            "\n"
            "The STL is subject to the ITU-T General Public License (ITU-T GPL).\n"
            "Commercial use of reference codec code may require licensing\n"
            "from the respective patent holders.\n"
            "\n"
            "See: https://github.com/openitu/STL/blob/master/LICENSE.md\n"
        )


# ── G.726 (in STL) ────────────────────────────────────────────────────────


@register_provider
class G726Provider(_STLProvider):
    """ITU-T G.726 ADPCM codec from openitu/STL.

    G.726 is a wideband codec (16 kHz sample rate) supporting
    40/32/24/16 kbps ADPCM modes.
    """

    codec_name = "g726"
    standard_version: ClassVar[str] = "ITU-T G.726 (12/1990, confirmed 2019)"
    source_version: ClassVar[str] = "ITU-T STL 2024 (G.191 05/2024)"
    ENCODER_NAME = "g726demo"
    DECODER_NAME = "g726demo"
    _cmake_target = "g726demo"


# ── G.723.1 (ITU-T official ZIP download) ─────────────────────────────────


@register_provider
class G723Provider(SetupProvider):
    """ITU-T G.723.1 dual-rate speech coder.

    G.723.1 operates at 5.3 kbps (ACELP) or 6.3 kbps (MP-MLQ).
    Source from official ITU-T reference code (ZIP download).
    """

    codec_name = "g723"
    required_tools = frozenset({"make"})
    standard_version: ClassVar[str] = "ITU-T G.723.1 (05/2006)"
    source_version: ClassVar[str] = "ITU-T G.723.1 ANSI-C v5.2 (03/2006)"

    ENCODER_NAME = "coder"
    DECODER_NAME = "decoder"

    # ITU-T direct download URL (English version)
    SOURCE_URL = "https://www.itu.int/rec/dologin_pub.asp?lang=e&id=T-REC-G.723.1-200605-I!!SOFT-ZST-E&type=items"
    PREBUILT_URLS: ClassVar[dict[str, str]] = {}

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    @override
    def download(self) -> Path:
        """Download and extract the ITU-T G.723.1 reference code ZIP."""
        source_dir = self.build_dir / "src"
        if source_dir.is_dir():
            return source_dir

        zip_file = self.build_dir / "g723.1.zip"
        zip_file.parent.mkdir(parents=True, exist_ok=True)
        if not zip_file.is_file():
            download_file(self.SOURCE_URL, zip_file)

        extract_dir = self.build_dir / "extract"
        extract_dir.mkdir(parents=True, exist_ok=True)

        with zipfile.ZipFile(zip_file, "r") as z:
            safe_extract_zip(z, extract_dir)

        source_dir_found = _find_source_dir(extract_dir, "CODER.C")
        if source_dir_found is None:
            raise BuildError(self.codec_name, "Could not find source directory in ZIP")

        source_dir.mkdir(parents=True, exist_ok=True)
        for item in source_dir_found.iterdir():
            shutil.move(str(item), str(source_dir / item.name))

        _patch_typedef_gcc(source_dir)
        return source_dir

    @override
    def build(self, source_dir: Path) -> Path:
        """Build G.723.1 encoder and decoder."""
        self._bin_dir.mkdir(parents=True, exist_ok=True)
        compiler = detect_compiler() or "cc"
        _rename_to_lowercase(source_dir)

        c_files = [
            "lbccodec.c",
            "coder.c",
            "decod.c",
            "lpc.c",
            "exc_lbc.c",
            "lsp.c",
            "tab_lbc.c",
            "util_lbc.c",
            "basop.c",
            "vad.c",
            "cod_cng.c",
            "dec_cng.c",
            "util_cng.c",
            "tame.c",
        ]
        _compile_and_link(source_dir, compiler, c_files, "lbccodec", self.codec_name)

        shutil.copy2(str(source_dir / exe_name("lbccodec")), str(self._bin_dir / exe_name("lbccodec")))
        shutil.copy2(str(self._bin_dir / exe_name("lbccodec")), str(self._bin_dir / exe_name("coder")))
        shutil.copy2(str(self._bin_dir / exe_name("lbccodec")), str(self._bin_dir / exe_name("decoder")))
        return self._bin_dir

    @override
    def license_text(self) -> str:
        return (
            "ITU-T G.723.1 Speech Coder\n"
            "Source: ITU-T reference ANSI-C code v5.2\n"
            "\n"
            "Copyright (c) 1995, AudioCodes, DSP Group, France Telecom,\n"
            "Universite de Sherbrooke. All rights reserved.\n"
            "Commercial use may require licensing from patent holders.\n"
        )

    @staticmethod
    def _find_source_dir(extract_dir: Path) -> Path | None:
        """Find the actual source directory containing coder.c."""
        for root, _dirs, files in os.walk(extract_dir):
            if "coder.c" in {f.lower() for f in files}:
                return Path(root)
        return None


# ── G.729 Annex A (ITU-T official ZIP download) ───────────────────────────


@register_provider
class G729Provider(SetupProvider):
    """ITU-T G.729 CS-ACELP codec.

    G.729 operates at 8 kbps fixed, 8 kHz sample rate (narrowband).
    Source from official ITU-T reference code (ZIP download).
    """

    codec_name = "g729"
    required_tools = frozenset({"make"})
    standard_version: ClassVar[str] = "ITU-T G.729 (06/2012)"
    source_version: ClassVar[str] = "ITU-T G.729 ANSI-C v3.3 (2012 edition)"

    ENCODER_NAME = "coder"
    DECODER_NAME = "decoder"

    SOURCE_URL = "https://www.itu.int/rec/dologin_pub.asp?lang=e&id=T-REC-G.729-201206-I!!SOFT-ZST-E&type=items"
    PREBUILT_URLS: ClassVar[dict[str, str]] = {}

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    @override
    def download(self) -> Path:
        """Download and extract the ITU-T G.729 reference code ZIP."""
        source_dir = self.build_dir / "src"
        if source_dir.is_dir():
            return source_dir

        zip_file = self.build_dir / "g729.zip"
        zip_file.parent.mkdir(parents=True, exist_ok=True)
        if not zip_file.is_file():
            download_file(self.SOURCE_URL, zip_file)

        extract_dir = self.build_dir / "extract"
        extract_dir.mkdir(parents=True, exist_ok=True)

        with zipfile.ZipFile(zip_file, "r") as z:
            safe_extract_zip(z, extract_dir)

        source_dir_found = _find_source_dir(extract_dir, "CODER.C")
        if source_dir_found is None:
            raise BuildError(self.codec_name, "Could not find source directory in ZIP")

        source_dir.mkdir(parents=True, exist_ok=True)
        for item in source_dir_found.iterdir():
            shutil.move(str(item), str(source_dir / item.name))

        return source_dir

    @override
    def build(self, source_dir: Path) -> Path:
        """Build G.729 encoder and decoder via makefiles."""
        self._bin_dir.mkdir(parents=True, exist_ok=True)
        compiler = detect_compiler() or "gcc"
        _rename_to_lowercase(source_dir)

        make_flags = [f"CC={compiler}", "CFLAGS=-O2 -Wall"]
        for makefile, target in [("coder.mak", "coder"), ("decoder.mak", "decoder")]:
            run_build_command(
                [*make_command(), "-f", makefile] + make_flags + [target],
                codec_name=self.codec_name,
                cwd=source_dir,
            )

        for bin_name in ("coder", "decoder"):
            src_file = source_dir / exe_name(bin_name)
            if not src_file.is_file():
                raise BuildError(self.codec_name, f"Built executable '{bin_name}' not found")
            shutil.copy2(str(src_file), str(self._bin_dir / exe_name(bin_name)))

        return self._bin_dir

    @override
    def license_text(self) -> str:
        return (
            "ITU-T G.729 Speech Coder\n"
            "Source: ITU-T reference ANSI-C code\n"
            "\n"
            "Copyright (c) 1996, AT&T, France Telecom, NTT,\n"
            "Universite de Sherbrooke, Lucent Technologies.\n"
            "Commercial use may require licensing from patent holders.\n"
        )


# ── G.729.1 (ITU-T official ZIP download) ─────────────────────────────────


@register_provider
class G729_1Provider(SetupProvider):
    """ITU-T G.729.1 embedded variable-rate codec.

    G.729.1 operates at 8-32 kbps with 16 kHz sample rate (wideband).
    Source from official ITU-T reference code (ZIP download).
    """

    codec_name = "g7291"
    required_tools = frozenset({"make"})
    standard_version: ClassVar[str] = "ITU-T G.729.1 (05/2006)"
    source_version: ClassVar[str] = "ITU-T G.729.1 Fixed-point ANSI-C v1.1.a (12/2006)"

    ENCODER_NAME = "encoder"
    DECODER_NAME = "decoder"

    SOURCE_URL = "https://www.itu.int/rec/dologin_pub.asp?lang=e&id=T-REC-G.729.1-200605-I!!SOFT-ZST-E&type=items"
    PREBUILT_URLS: ClassVar[dict[str, str]] = {}

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    @override
    def setup(self) -> Path:
        """G.729.1 setup: try pre-built binaries on Windows, then build from source."""
        if self.is_installed():
            return self.build_dir / "bin"

        # Download + extract
        self.build_dir.mkdir(parents=True, exist_ok=True)
        try:
            source_dir = self.download()
        except BuildError:
            raise
        except Exception as exc:
            raise BuildError(self.codec_name, f"Download failed: {exc}") from exc

        # On Windows: try pre-built binaries from the Release/ directory
        if platform.system().lower() == "windows":
            prebuilt = self._try_prebuilt(source_dir)
            if prebuilt is not None:
                return prebuilt

        # Build from source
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
        """Download and extract G.729.1 from ITU-T."""
        source_dir = self.build_dir / "src"
        if source_dir.is_dir():
            return source_dir

        zip_file = self.build_dir / "g7291.zip"
        zip_file.parent.mkdir(parents=True, exist_ok=True)
        if not zip_file.is_file():
            download_file(self.SOURCE_URL, zip_file)

        extract_dir = self.build_dir / "extract"
        extract_dir.mkdir(parents=True, exist_ok=True)

        with zipfile.ZipFile(zip_file, "r") as z:
            safe_extract_zip(z, extract_dir)

        # Find the workspace directory (contains Makefile.gcc)
        workspace = _find_source_dir(extract_dir, "Makefile.gcc")
        if workspace is None:
            raise BuildError(self.codec_name, "Could not find workspace in ZIP")

        # Move the entire parent directory to preserve ../src/ relative paths
        parent = workspace.parent
        shutil.move(str(parent), str(source_dir))

        return source_dir

    @override
    def build(self, source_dir: Path) -> Path:
        """Build G.729.1 encoder and decoder using the GCC Makefile."""
        self._bin_dir.mkdir(parents=True, exist_ok=True)

        workspace = source_dir / "workspace"
        if not (workspace / "Makefile.gcc").is_file():
            raise BuildError(self.codec_name, "workspace/Makefile.gcc not found")

        run_build_command(
            [*make_command(), "-f", "Makefile.gcc"],
            codec_name=self.codec_name,
            cwd=workspace,
        )

        for bin_name in ("encoder", "decoder"):
            src_file = workspace / exe_name(bin_name)
            if not src_file.is_file():
                raise BuildError(self.codec_name, f"Built executable '{bin_name}' not found")
            shutil.copy2(str(src_file), str(self._bin_dir / exe_name(bin_name)))

        return self._bin_dir

    @override
    def license_text(self) -> str:
        return "ITU-T G.729.1 Embedded Variable-Rate Codec\nSource: ITU-T reference ANSI-C code\n\nCommercial use may require licensing from patent holders.\n"

    def _try_prebuilt(self, source_dir: Path) -> Path | None:
        """Check for pre-built Windows binaries in the extracted archive."""
        # The ITU-T ZIP contains pre-built .exe files under
        # G.729.1_Fixed_point_V1.1.A/Release/
        extract_dir = self.build_dir / "extract"
        for release_dir in extract_dir.rglob("Release"):
            enc = release_dir / "encoder.exe"
            dec = release_dir / "decoder.exe"
            if enc.is_file() and dec.is_file():
                # Check it's the fixed-point version (not floating-point)
                parent_name = release_dir.parent.name.lower()
                if "fixed" in parent_name or "fixed_point" in parent_name or "fixed-point" in parent_name:
                    self._bin_dir.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(str(enc), str(self._bin_dir / exe_name("encoder")))
                    shutil.copy2(str(dec), str(self._bin_dir / exe_name("decoder")))
                    if self.is_installed():
                        return self._bin_dir
        return None
