"""ITU-T G.729.1 embedded variable-rate codec provider."""

from __future__ import annotations

import platform
import shutil
import zipfile
from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.runners import run_build_command
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupProvider, register_provider
from audio_codecs_suite.setup.platform import exe_name, make_command
from audio_codecs_suite.setup.providers._download import download_file
from audio_codecs_suite.setup.providers._extract import safe_extract_zip
from audio_codecs_suite.setup.providers._itu_helpers import (
    find_source_dir,
    patch_typedef_gcc_recursive,
)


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

        self.build_dir.mkdir(parents=True, exist_ok=True)
        try:
            source_dir = self.download()
        except BuildError:
            raise
        except Exception as exc:
            raise BuildError(self.codec_name, f"Download failed: {exc}") from exc

        if platform.system().lower() == "windows":
            prebuilt = self._try_prebuilt(source_dir)
            if prebuilt is not None:
                return prebuilt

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

        workspace = find_source_dir(extract_dir, "Makefile.gcc")
        if workspace is None:
            raise BuildError(self.codec_name, "Could not find workspace in ZIP")

        parent = workspace.parent
        shutil.move(str(parent), str(source_dir))

        patch_typedef_gcc_recursive(source_dir)
        return source_dir

    @override
    def build(self, source_dir: Path) -> Path:
        """Build G.729.1 encoder and decoder using the GCC Makefile."""
        self._ensure_bin_dir()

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
        extract_dir = self.build_dir / "extract"
        for release_dir in extract_dir.rglob("Release"):
            enc = release_dir / "encoder.exe"
            dec = release_dir / "decoder.exe"
            if enc.is_file() and dec.is_file():
                parent_name = release_dir.parent.name.lower()
                if "fixed" in parent_name or "fixed_point" in parent_name or "fixed-point" in parent_name:
                    self._ensure_bin_dir()
                    shutil.copy2(str(enc), str(self._bin_dir / exe_name("encoder")))
                    shutil.copy2(str(dec), str(self._bin_dir / exe_name("decoder")))
                    if self.is_installed():
                        return self._bin_dir
        return None
