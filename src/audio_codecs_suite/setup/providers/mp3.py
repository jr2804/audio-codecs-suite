"""Per-codec download and build recipes for MP3 (LAME encoder + mpg123 decoder).

Downloads pre-built Windows binaries when available, otherwise builds
LAME (encoder) and mpg123 (decoder) from source.

Windows pre-built binaries:
  - mpg123: Downloaded from mpg123.de (official win64 build)
  - LAME: Requires system PATH installation (winget/choco/scoop)

Source builds use standard autotools (configure/make).
"""

from __future__ import annotations

import platform
import shutil
import tarfile
import tempfile
import zipfile
from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.runners import run_build_command
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupProvider, register_provider
from audio_codecs_suite.setup.platform import build_job_count, configure_argv, exe_name, make_command
from audio_codecs_suite.setup.providers._download import download_file
from audio_codecs_suite.setup.providers._extract import safe_extract_zip

_LAME_VERSION = "3.100"
_MPG123_VERSION = "1.32.10"

_LAME_URL = f"https://sourceforge.net/projects/lame/files/lame/{_LAME_VERSION}/lame-{_LAME_VERSION}.tar.gz/download"
_MPG123_URL = f"https://sourceforge.net/projects/mpg123/files/mpg123/{_MPG123_VERSION}/mpg123-{_MPG123_VERSION}.tar.bz2/download"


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

    # Pre-built Windows binary URLs
    _MPG123_WIN64_URL = f"https://www.mpg123.de/download/win64/{_MPG123_VERSION}/mpg123-{_MPG123_VERSION}-x86-64.zip"

    # LAME prebuilt Windows x64 binary (RareWares, version 3.100.1).
    # Falls back to PATH lookup / winget when the download fails.
    _LAME_WIN64_URL = "https://www.rarewares.org/files/mp3/lame3.100.1-x64.zip"

    PREBUILT_URLS: ClassVar[dict[str, str]] = {
        "windows-x64": _LAME_WIN64_URL,
    }

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    @override
    def setup(self) -> Path:
        """MP3 setup: try pre-built binaries on Windows, then build from source."""
        if self.is_installed():
            return self.build_dir / "bin"

        system = platform.system().lower()

        # Windows: use pre-built binaries.  Autotools configure does not
        # work reliably under MinGW/MSYS2 (cross-compile detection issues),
        # so prebuilt is the only supported Windows path.
        if system == "windows":
            prebuilt = self._try_prebuilt_windows()
            if prebuilt is not None:
                return prebuilt

        # Build from source (Linux/macOS, or Windows with MinGW)
        if not self.is_available():
            raise BuildError(
                self.codec_name,
                "Prerequisites not met. On Windows, install LAME and mpg123 via winget/choco/scoop, or set up MSYS2/MinGW for source builds.",
            )

        self.build_dir.mkdir(parents=True, exist_ok=True)

        try:
            source_dir = self.download()
        except BuildError:
            raise
        except Exception as exc:
            raise BuildError(self.codec_name, f"Download failed: {exc}") from exc

        try:
            return self.build(source_dir)
        except BuildError:
            raise
        except Exception as exc:
            raise BuildError(self.codec_name, f"Build failed: {exc}") from exc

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
                download_file(_LAME_URL, lame_tar)
            with tarfile.open(lame_tar) as tf:
                tf.extractall(source_dir, filter="data")

        # Download + extract mpg123
        if not mpg123_dir.is_dir():
            mpg123_tar = source_dir / f"mpg123-{_MPG123_VERSION}.tar.bz2"
            if not mpg123_tar.is_file():
                download_file(_MPG123_URL, mpg123_tar)
            with tarfile.open(mpg123_tar) as tf:
                tf.extractall(source_dir, filter="data")

        return source_dir

    @override
    def build(self, source_dir: Path) -> Path:
        """Build LAME encoder and mpg123 decoder from source."""
        self._ensure_bin_dir()
        nproc = str(build_job_count())

        # Build LAME encoder
        lame_dir = source_dir / f"lame-{_LAME_VERSION}"
        lame_install = self.build_dir / "lame-install"
        if not (lame_install / "bin" / exe_name("lame")).is_file():
            run_build_command(
                configure_argv("./configure", "--disable-shared", "--enable-static", f"--prefix={lame_install}"),
                codec_name=self.codec_name,
                cwd=lame_dir,
            )
            run_build_command(
                [*make_command(), f"-j{nproc}"],
                codec_name=self.codec_name,
                cwd=lame_dir,
            )
            run_build_command(
                [*make_command(), "install"],
                codec_name=self.codec_name,
                cwd=lame_dir,
            )

        # Build mpg123 decoder
        mpg123_dir = source_dir / f"mpg123-{_MPG123_VERSION}"
        mpg123_install = self.build_dir / "mpg123-install"
        if not (mpg123_install / "bin" / exe_name("mpg123")).is_file():
            run_build_command(
                configure_argv("./configure", "--disable-shared", "--enable-static", f"--prefix={mpg123_install}"),
                codec_name=self.codec_name,
                cwd=mpg123_dir,
            )
            run_build_command(
                [*make_command(), f"-j{nproc}"],
                codec_name=self.codec_name,
                cwd=mpg123_dir,
            )
            run_build_command(
                [*make_command(), "install"],
                codec_name=self.codec_name,
                cwd=mpg123_dir,
            )

        # Copy binaries to bin dir
        shutil.copy2(lame_install / "bin" / exe_name("lame"), self._bin_dir / exe_name("lame"))
        shutil.copy2(mpg123_install / "bin" / exe_name("mpg123"), self._bin_dir / exe_name("mpg123"))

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

    def _try_prebuilt_windows(self) -> Path | None:
        """Download pre-built mpg123 + LAME for Windows; check PATH first."""
        self._ensure_bin_dir()

        self._acquire_prebuilt_bin("lame", self._download_lame_prebuilt)
        self._acquire_prebuilt_bin("mpg123", self._download_mpg123_prebuilt)

        if self.is_installed():
            return self._bin_dir

        has_lame = (self._bin_dir / exe_name("lame")).is_file()
        has_mpg123 = (self._bin_dir / exe_name("mpg123")).is_file()
        if has_lame != has_mpg123:
            return None

        return None

    def _acquire_prebuilt_bin(self, name: str, download_fn: object) -> None:
        """Try PATH then download to acquire a pre-built binary."""
        if not (self._bin_dir / exe_name(name)).is_file():
            found = shutil.which(name) or shutil.which(f"{name}.exe")
            if found is not None:
                shutil.copy2(str(found), str(self._bin_dir / exe_name(name)))

        if not (self._bin_dir / exe_name(name)).is_file():
            try:
                prebuilt_dir = download_fn()
                if prebuilt_dir is not None:
                    bin_path = self._find_exe_in_dir(prebuilt_dir, name)
                    if bin_path is not None:
                        shutil.copy2(str(bin_path), str(self._bin_dir / exe_name(name)))
                        # Copy companion shared-library DLLs that the
                        # exe links at runtime (lib*.dll).  These are part of
                        # the upstream distribution (e.g. mpg123 ships
                        # libmpg123/libout123/libsyn123 alongside the exe).
                        # Skip codec/front-end DLLs like lame_enc.dll which
                        # are libraries *for other programs*, not runtime
                        # dependencies of the exe itself.
                        for dll in bin_path.parent.glob("lib*.dll"):
                            if not (self._bin_dir / dll.name).is_file():
                                shutil.copy2(str(dll), str(self._bin_dir / dll.name))
            except BuildError:
                pass

    def _download_mpg123_prebuilt(self) -> Path | None:
        """Download and extract pre-built mpg123 for Windows."""
        prebuilt_dir = self.build_dir / "prebuilt-mpg123"
        if prebuilt_dir.is_dir():
            return prebuilt_dir

        try:
            with tempfile.TemporaryDirectory() as tmp:
                zip_file = Path(tmp) / "mpg123.zip"
                download_file(self._MPG123_WIN64_URL, zip_file)

                prebuilt_dir.mkdir(parents=True, exist_ok=True)
                with zipfile.ZipFile(zip_file) as zf:
                    safe_extract_zip(zf, prebuilt_dir)

            return prebuilt_dir
        except Exception:
            return None

    def _download_lame_prebuilt(self) -> Path | None:
        """Download and extract pre-built LAME for Windows (RareWares bundle)."""
        prebuilt_dir = self.build_dir / "prebuilt-lame"
        if prebuilt_dir.is_dir():
            return prebuilt_dir

        try:
            with tempfile.TemporaryDirectory() as tmp:
                zip_file = Path(tmp) / "lame.zip"
                download_file(self._LAME_WIN64_URL, zip_file)

                prebuilt_dir.mkdir(parents=True, exist_ok=True)
                with zipfile.ZipFile(zip_file) as zf:
                    safe_extract_zip(zf, prebuilt_dir)

            return prebuilt_dir
        except Exception:
            return None

    @staticmethod
    def _find_exe_in_dir(directory: Path, name: str) -> Path | None:
        """Find an executable by name (with or without .exe) in a directory tree."""
        for candidate in [directory / f"{name}.exe", directory / name]:
            if candidate.is_file():
                return candidate
        # Search recursively
        for match in directory.rglob(f"{name}.exe"):
            return match
        for match in directory.rglob(name):
            if match.is_file():
                return match
        return None
