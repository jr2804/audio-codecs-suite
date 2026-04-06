"""Per-codec download and build recipes.

Each provider knows how to download, extract, and build a specific
codec's SDO reference implementation from source.
"""

from __future__ import annotations

import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.runners import run_build_command
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupProvider, register_provider
from audio_codecs_suite.setup.platform import detect_build_tools, detect_compiler


@register_provider
class AMRNBProvider(SetupProvider):
    """Download and build the 3GPP AMR-NB floating-point reference codec.

    Source: 3GPP TS 26.104 (float-point ANSI-C source code).
    URL: https://www.3gpp.org/ftp/Specs/archive/26_series/26.104/

    The encoder reads raw 16-bit PCM at 8 kHz and outputs AMR bitstreams.
    The decoder reads AMR bitstreams and outputs raw 16-bit PCM.
    """

    codec_name = "amr-nb"

    SOURCE_URL = (
        "https://www.3gpp.org/ftp/Specs/archive/26_series/26.104/26104-j00.zip"
    )

    ENCODER_NAME = "encoder"
    DECODER_NAME = "decoder"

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
        """Download the AMR-NB source from 3GPP FTP.

        Uses ``curl`` for robust SSL and redirect handling.

        Returns:
            Path to the extracted source directory.
        """
        source_dir = self.build_dir / "src"
        source_dir.mkdir(parents=True, exist_ok=True)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            outer_zip = tmp_path / "26104-j00.zip"

            run_build_command(
                ["curl", "-fsSL", "-o", str(outer_zip), self.SOURCE_URL],
                codec_name=self.codec_name,
            )

            with zipfile.ZipFile(outer_zip) as zf:
                inner_candidates = [
                    n for n in zf.namelist()
                    if "ANSI_C_source_code" in n and n.endswith(".zip")
                ]
                if not inner_candidates:
                    raise BuildError(self.codec_name, "ANSI C source zip not found in archive")
                inner_name = inner_candidates[0]
                zf.extract(inner_name, tmp_path)
                inner_zip = tmp_path / inner_name

            with zipfile.ZipFile(inner_zip) as zf:
                zf.extractall(source_dir)

        c_code_dir = source_dir / "c-code"
        if not c_code_dir.is_dir():
            raise BuildError(self.codec_name, f"Expected c-code/ dir not found in {source_dir}")

        return c_code_dir

    @override
    def build(self, source_dir: Path) -> Path:
        """Build the AMR-NB encoder and decoder.

        Args:
            source_dir: Directory containing the c-code/ with makefile.gcc.

        Returns:
            Path to the directory containing built executables.
        """
        self._bin_dir.mkdir(parents=True, exist_ok=True)

        makefile = source_dir / "makefile.gcc"
        if not makefile.is_file():
            raise BuildError(self.codec_name, f"makefile.gcc not found in {source_dir}")

        compiler = detect_compiler() or "gcc"
        run_build_command(
            ["make", "-f", "makefile.gcc", f"CC={compiler}"],
            codec_name=self.codec_name,
            cwd=source_dir,
        )

        for exe_name in (self.ENCODER_NAME, self.DECODER_NAME):
            src = source_dir / exe_name
            dst = self._bin_dir / exe_name
            if not src.is_file():
                raise BuildError(self.codec_name, f"Built executable '{exe_name}' not found")
            shutil.move(str(src), str(dst))

        return self._bin_dir

    @override
    def license_text(self) -> str:
        """Return license information for the AMR-NB reference code."""
        return (
            "3GPP AMR-NB Floating-point Speech Codec Reference Implementation\n"
            "Source: TS 26.104\n"
            "\n"
            "This reference code is provided by 3GPP for evaluation purposes.\n"
            "The AMR codec is protected by patents. Use of this code for\n"
            "evaluation and testing is generally permitted. Commercial use\n"
            "may require licensing from the patent holders.\n"
            "\n"
            "See 3GPP website for full terms: https://www.3gpp.org/\n"
        )


@register_provider
class AMRWBProvider(SetupProvider):
    """Download and build the 3GPP AMR-WB floating-point reference codec.

    Source: 3GPP TS 26.204 (float-point ANSI-C source code).
    URL: https://www.3gpp.org/ftp/Specs/archive/26_series/26.204/

    The encoder reads raw 16-bit PCM at 16 kHz and outputs AMR-WB bitstreams.
    The decoder reads AMR-WB bitstreams and outputs raw 16-bit PCM.
    """

    codec_name = "amr-wb"

    SOURCE_URL = (
        "https://www.3gpp.org/ftp/Specs/archive/26_series/26.204/26204-j00.zip"
    )

    ENCODER_NAME = "encoder"
    DECODER_NAME = "decoder"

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
        """Download the AMR-WB source from 3GPP FTP.

        Uses ``curl`` for robust SSL and redirect handling.

        Returns:
            Path to the extracted source directory.
        """
        source_dir = self.build_dir / "src"
        source_dir.mkdir(parents=True, exist_ok=True)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            outer_zip = tmp_path / "26204-j00.zip"

            run_build_command(
                ["curl", "-fsSL", "-o", str(outer_zip), self.SOURCE_URL],
                codec_name=self.codec_name,
            )

            with zipfile.ZipFile(outer_zip) as zf:
                inner_candidates = [
                    n for n in zf.namelist()
                    if "ANSI" in n and "C_source_code" in n and n.endswith(".zip")
                ]
                if not inner_candidates:
                    raise BuildError(self.codec_name, "ANSI C source zip not found in archive")
                inner_name = inner_candidates[0]
                zf.extract(inner_name, tmp_path)
                inner_zip = tmp_path / inner_name

            with zipfile.ZipFile(inner_zip) as zf:
                zf.extractall(source_dir)

        c_code_dirs = list(source_dir.rglob("c-code"))
        if not c_code_dirs:
            raise BuildError(self.codec_name, f"Expected c-code/ dir not found in {source_dir}")

        return c_code_dirs[0]

    @override
    def build(self, source_dir: Path) -> Path:
        """Build the AMR-WB encoder and decoder.

        Args:
            source_dir: Directory containing the c-code/ with makefile.gcc.

        Returns:
            Path to the directory containing built executables.
        """
        self._bin_dir.mkdir(parents=True, exist_ok=True)

        makefile = source_dir / "makefile.gcc"
        if not makefile.is_file():
            raise BuildError(self.codec_name, f"makefile.gcc not found in {source_dir}")

        compiler = detect_compiler() or "gcc"
        run_build_command(
            ["make", "-f", "makefile.gcc", f"CC={compiler}", "CFLAGS=-Wall -I. -O4 -fcommon"],
            codec_name=self.codec_name,
            cwd=source_dir,
        )

        for exe_name in (self.ENCODER_NAME, self.DECODER_NAME):
            src = source_dir / exe_name
            dst = self._bin_dir / exe_name
            if not src.is_file():
                raise BuildError(self.codec_name, f"Built executable '{exe_name}' not found")
            shutil.move(str(src), str(dst))

        return self._bin_dir

    @override
    def license_text(self) -> str:
        """Return license information for the AMR-WB reference code."""
        return (
            "3GPP AMR-WB Floating-point Speech Codec Reference Implementation\n"
            "Source: TS 26.204\n"
            "\n"
            "This reference code is provided by 3GPP for evaluation purposes.\n"
            "The AMR-WB codec is protected by patents. Use of this code for\n"
            "evaluation and testing is generally permitted. Commercial use\n"
            "may require licensing from the patent holders.\n"
            "\n"
            "See 3GPP website for full terms: https://www.3gpp.org/\n"
        )


@register_provider
class EVSProvider(SetupProvider):
    """Download and build the 3GPP EVS floating-point reference codec.

    Source: 3GPP TS 26.443 (ANSI-C source code).
    URL: https://www.3gpp.org/ftp/Specs/archive/26_series/26.443/

    The encoder (EVS_cod) reads raw 16-bit PCM at 8/16/32/48 kHz and outputs
    EVS bitstreams. The decoder (EVS_dec) reads EVS bitstreams and outputs
    raw 16-bit PCM at the specified sample rate.
    """

    codec_name = "evs"

    SOURCE_URL = (
        "https://www.3gpp.org/ftp/Specs/archive/26_series/26.443/26443-j00.zip"
    )

    ENCODER_NAME = "EVS_cod"
    DECODER_NAME = "EVS_dec"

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
        """Download the EVS source from 3GPP FTP.

        Uses ``curl`` for robust SSL and redirect handling.

        Returns:
            Path to the extracted source directory.
        """
        source_dir = self.build_dir / "src"
        source_dir.mkdir(parents=True, exist_ok=True)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            outer_zip = tmp_path / "26443-j00.zip"

            run_build_command(
                ["curl", "-fsSL", "-o", str(outer_zip), self.SOURCE_URL],
                codec_name=self.codec_name,
            )

            with zipfile.ZipFile(outer_zip) as zf:
                inner_candidates = [
                    n for n in zf.namelist()
                    if "ANSI-C_source_code" in n and n.endswith(".zip")
                ]
                if not inner_candidates:
                    raise BuildError(self.codec_name, "ANSI C source zip not found in archive")
                inner_name = inner_candidates[0]
                zf.extract(inner_name, tmp_path)
                inner_zip = tmp_path / inner_name

            with zipfile.ZipFile(inner_zip) as zf:
                zf.extractall(source_dir)

        c_code_dir = source_dir / "c-code"
        if not c_code_dir.is_dir():
            raise BuildError(self.codec_name, f"Expected c-code/ dir not found in {source_dir}")

        return c_code_dir

    @override
    def build(self, source_dir: Path) -> Path:
        """Build the EVS encoder and decoder.

        Args:
            source_dir: Directory containing c-code/ with Makefile.

        Returns:
            Path to the directory containing built executables.
        """
        self._bin_dir.mkdir(parents=True, exist_ok=True)

        makefile = source_dir / "Makefile"
        if not makefile.is_file():
            raise BuildError(self.codec_name, f"Makefile not found in {source_dir}")

        compiler = detect_compiler() or "gcc"
        run_build_command(
            ["make", f"CC={compiler}", "OPTIM=2"],
            codec_name=self.codec_name,
            cwd=source_dir,
        )

        for exe_name in (self.ENCODER_NAME, self.DECODER_NAME):
            src = source_dir / exe_name
            dst = self._bin_dir / exe_name
            if not src.is_file():
                raise BuildError(self.codec_name, f"Built executable '{exe_name}' not found")
            shutil.move(str(src), str(dst))

        return self._bin_dir

    @override
    def license_text(self) -> str:
        """Return license information for the EVS reference code."""
        return (
            "3GPP EVS Floating-point Speech Codec Reference Implementation\n"
            "Source: TS 26.443\n"
            "\n"
            "This reference code is provided by 3GPP for evaluation purposes.\n"
            "The EVS codec is protected by patents. Use of this code for\n"
            "evaluation and testing is generally permitted. Commercial use\n"
            "may require licensing from the patent holders.\n"
            "\n"
            "See 3GPP website for full terms: https://www.3gpp.org/\n"
        )
