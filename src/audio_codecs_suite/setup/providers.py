"""Per-codec download and build recipes.

Each provider knows how to download, extract, and build a specific
codec's SDO reference implementation from source.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
from typing import override

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupProvider, register_provider


def _check_tool(name: str) -> bool:
    """Check if a command-line tool is available on PATH.

    Args:
        name: Name of the executable to find.

    Returns:
        True if the tool is found on PATH.
    """
    return shutil.which(name) is not None


def _run(cmd: list[str], cwd: Path | None = None) -> None:
    """Run a subprocess command, raising BuildError on failure.

    Args:
        cmd: Command and arguments.
        cwd: Working directory for the command.

    Raises:
        BuildError: If the command returns a non-zero exit code.
    """
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)  # noqa: S603
    if result.returncode != 0:
        raise BuildError(
            "unknown",
            f"Command '{' '.join(cmd)}' failed (exit {result.returncode}):\n"
            f"stdout: {result.stdout}\nstderr: {result.stderr}",
        )


@register_provider
class AMRNBProvider(SetupProvider):
    """Download and build the 3GPP AMR-NB floating-point reference codec.

    Source: 3GPP TS 26.104 (float-point ANSI-C source code).
    URL: https://www.3gpp.org/ftp/Specs/archive/26_series/26.104/

    The encoder reads raw 16-bit PCM at 8 kHz and outputs AMR bitstreams.
    The decoder reads AMR bitstreams and outputs raw 16-bit PCM.
    """

    codec_name = "amr-nb"

    # 3GPP TS 26.104 archive (latest version with ANSI-C source)
    SOURCE_URL = (
        "https://www.3gpp.org/ftp/Specs/archive/26_series/26.104/26104-j00.zip"
    )
    # The ANSI-C source is a nested zip inside the main archive
    INNER_ZIP_PATTERN = "*ANSI_C_source_code.zip"

    # Build output executables
    ENCODER_NAME = "encoder"
    DECODER_NAME = "decoder"

    def __init__(self, config: CodecConfig | None = None) -> None:
        super().__init__(config)
        self._bin_dir = self.build_dir / "bin"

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
        """Check if gcc and make are available.

        Returns:
            True if the build prerequisites are met.
        """
        return _check_tool("gcc") and _check_tool("make")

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

            # Download outer zip using curl (handles SSL/redirects)
            _run(["curl", "-fsSL", "-o", str(outer_zip), self.SOURCE_URL])

            # Extract outer zip to find the inner ANSI-C source zip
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

            # Extract inner zip (contains c-code/ directory)
            with zipfile.ZipFile(inner_zip) as zf:
                zf.extractall(source_dir)

        # The source is in source_dir/c-code/
        c_code_dir = source_dir / "c-code"
        if not c_code_dir.is_dir():
            raise BuildError(self.codec_name, f"Expected c-code/ dir not found in {source_dir}")

        return c_code_dir

    def build(self, source_dir: Path) -> Path:
        """Build the AMR-NB encoder and decoder with gcc.

        Args:
            source_dir: Directory containing the c-code/ with makefile.gcc.

        Returns:
            Path to the directory containing built executables.
        """
        self._bin_dir.mkdir(parents=True, exist_ok=True)

        makefile = source_dir / "makefile.gcc"
        if not makefile.is_file():
            raise BuildError(self.codec_name, f"makefile.gcc not found in {source_dir}")

        _run(["make", "-f", "makefile.gcc", "CC=gcc"], cwd=source_dir)

        # Move built executables to bin dir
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

    # 3GPP TS 26.204 archive (latest version with ANSI-C source)
    SOURCE_URL = (
        "https://www.3gpp.org/ftp/Specs/archive/26_series/26.204/26204-j00.zip"
    )
    # The ANSI-C source is a nested zip inside the main archive
    INNER_ZIP_PATTERN = "*ANSI*C_source_code*.zip"

    # Build output executables
    ENCODER_NAME = "encoder"
    DECODER_NAME = "decoder"

    def __init__(self, config: CodecConfig | None = None) -> None:
        super().__init__(config)
        self._bin_dir = self.build_dir / "bin"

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
        """Check if gcc and make are available.

        Returns:
            True if the build prerequisites are met.
        """
        return _check_tool("gcc") and _check_tool("make")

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

            # Download outer zip using curl (handles SSL/redirects)
            _run(["curl", "-fsSL", "-o", str(outer_zip), self.SOURCE_URL])

            # Extract outer zip to find the inner ANSI-C source zip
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

            # Extract inner zip (contains c-code/ directory)
            with zipfile.ZipFile(inner_zip) as zf:
                zf.extractall(source_dir)

        # The source is in source_dir/<dirname>/c-code/
        # Find the c-code directory (may be nested under a versioned dir)
        c_code_dirs = list(source_dir.rglob("c-code"))
        if not c_code_dirs:
            raise BuildError(self.codec_name, f"Expected c-code/ dir not found in {source_dir}")

        return c_code_dirs[0]

    def build(self, source_dir: Path) -> Path:
        """Build the AMR-WB encoder and decoder with gcc.

        Args:
            source_dir: Directory containing the c-code/ with makefile.gcc.

        Returns:
            Path to the directory containing built executables.
        """
        self._bin_dir.mkdir(parents=True, exist_ok=True)

        makefile = source_dir / "makefile.gcc"
        if not makefile.is_file():
            raise BuildError(self.codec_name, f"makefile.gcc not found in {source_dir}")

        # -fcommon is needed for GCC 10+ which defaults to -fno-common,
        # which causes linker errors with the AMR-WB reference code's
        # tentative definitions (e.g. duplicate 'dhf' symbol).
        _run(["make", "-f", "makefile.gcc", "CC=gcc", "CFLAGS=-Wall -I. -O4 -fcommon"], cwd=source_dir)

        # Move built executables to bin dir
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

    # 3GPP TS 26.443 archive (latest version with ANSI-C source)
    SOURCE_URL = (
        "https://www.3gpp.org/ftp/Specs/archive/26_series/26.443/26443-j00.zip"
    )

    # Build output executables
    ENCODER_NAME = "EVS_cod"
    DECODER_NAME = "EVS_dec"

    # Supported bitrates in bps (as required by the EVS encoder CLI)
    NATIVE_BITRATES = (
        5900, 7200, 8000, 9600, 13200, 16400,
        24400, 32000, 48000, 64000, 96000, 128000,
    )
    AMRWB_IO_BITRATES = (
        6600, 8850, 12650, 14250, 15850, 18250, 19850, 23050, 23850,
    )

    def __init__(self, config: CodecConfig | None = None) -> None:
        super().__init__(config)
        self._bin_dir = self.build_dir / "bin"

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
        """Check if gcc and make are available.

        Returns:
            True if the build prerequisites are met.
        """
        return _check_tool("gcc") and _check_tool("make")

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

            # Download outer zip using curl (handles SSL/redirects)
            _run(["curl", "-fsSL", "-o", str(outer_zip), self.SOURCE_URL])

            # Extract outer zip to find the inner ANSI-C source zip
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

            # Extract inner zip (contains c-code/ directory with subdirs)
            with zipfile.ZipFile(inner_zip) as zf:
                zf.extractall(source_dir)

        # The source is in source_dir/c-code/
        c_code_dir = source_dir / "c-code"
        if not c_code_dir.is_dir():
            raise BuildError(self.codec_name, f"Expected c-code/ dir not found in {source_dir}")

        return c_code_dir

    def build(self, source_dir: Path) -> Path:
        """Build the EVS encoder and decoder with gcc.

        Args:
            source_dir: Directory containing c-code/ with Makefile.

        Returns:
            Path to the directory containing built executables.
        """
        self._bin_dir.mkdir(parents=True, exist_ok=True)

        makefile = source_dir / "Makefile"
        if not makefile.is_file():
            raise BuildError(self.codec_name, f"Makefile not found in {source_dir}")

        _run(["make", "CC=gcc", "OPTIM=2"], cwd=source_dir)

        # Move built executables to bin dir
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
