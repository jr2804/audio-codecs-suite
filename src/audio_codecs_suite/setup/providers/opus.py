"""Per-codec download and build recipes.

Each provider knows how to download, extract, and build a specific
codec's SDO reference implementation from source.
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
from audio_codecs_suite.setup.platform import exe_name
from audio_codecs_suite.setup.providers._download import download_file


@register_provider
class OpusProvider(SetupProvider):
    """Download pre-built opus-tools or build libopus from source.

    Source: Xiph.org / Mozilla (pre-built opus-tools 0.2 with libopus 1.6.1)
    URL: https://archive.mozilla.org/pub/opus/win32/opus-tools-0.2-opus-1.3.zip

    Opus is a general-purpose audio codec (not speech-specific) supporting
    multi-channel audio (the first multi-channel codec in this suite).
    The encoder (opusenc) reads WAV and outputs .opus files.
    The decoder (opusdec) reads .opus and outputs WAV.
    """

    codec_name = "opus"
    standard_version: ClassVar[str] = "IETF RFC 6716 (09/2012, updated by RFC 8253)"
    source_version: ClassVar[str] = "Xiph libopus 1.6.1 (01/2026)"
    required_tools: ClassVar[frozenset[str]] = frozenset()

    # Pre-built binaries for supported platforms
    PREBUILT_URLS: ClassVar[dict[str, str]] = {
        "windows": "https://archive.mozilla.org/pub/opus/win32/opus-tools-0.2-opus-1.3.zip",
    }

    ENCODER_NAME = "opusenc"
    DECODER_NAME = "opusdec"

    SOURCE_URL = "https://downloads.xiph.org/releases/opus/opus-1.6.1.tar.gz"

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    @override
    def setup(self) -> Path:
        """Opus setup: try brew pre-built first, then normal download+build."""
        # Already installed?
        if self.is_installed():
            return self.build_dir / "bin"

        system = platform.system().lower()

        # Windows: try pre-built archive
        if system == "windows":
            key = "windows"
            if key in self.PREBUILT_URLS:
                result = self._download_prebuilt(key)
                if result is not None:
                    return result

        # Linux: try brew-installed opus-tools
        if system == "linux":
            brew_dir = self._try_brew_opus()
            if brew_dir is not None:
                return brew_dir

        # Fall back to building from source
        if not self.is_available():
            raise BuildError(self.codec_name, "Prerequisites not met")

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
        """Download libopus source tarball."""
        return self._download_source()

    @override
    def build(self, source_dir: Path) -> Path:
        """Build libopus encoder and decoder from source.

        Requires: autoconf, automake, libtool, pkg-config.
        """
        self._bin_dir.mkdir(parents=True, exist_ok=True)

        if shutil.which("autoconf") is None or shutil.which("automake") is None:
            raise BuildError(
                self.codec_name,
                "autoconf/automake not found — cannot build libopus from source. Install autotools or use a platform with pre-built binaries.",
            )

        configure = source_dir / "configure"
        if not configure.is_file():
            run_build_command(
                ["sh", "autogen.sh"],
                codec_name=self.codec_name,
                cwd=source_dir,
            )
        else:
            run_build_command(
                ["sh", str(configure), f"--prefix={self._bin_dir}"],
                codec_name=self.codec_name,
                cwd=source_dir,
            )

        run_build_command(["make", "-j"], codec_name=self.codec_name, cwd=source_dir)

        for bin_name in (self.ENCODER_NAME, self.DECODER_NAME):
            src_file = source_dir / "programs" / bin_name / exe_name(bin_name)
            if not src_file.is_file():
                src_file = source_dir / exe_name(bin_name)
            if not src_file.is_file():
                raise BuildError(self.codec_name, f"Built '{bin_name}' not found")
            shutil.copy2(str(src_file), str(self._bin_dir / exe_name(bin_name)))

        return self._bin_dir

    @override
    def license_text(self) -> str:
        return (
            "Opus Audio Codec (RFC 6716)\n"
            "Source: https://opus-codec.org / Xiph.org\n"
            "\n"
            "Opus is licensed under the BSD 3-Clause License.\n"
            "Commercial use is permitted. The specification is royalty-free.\n"
            "\n"
            "See: https://opus-codec.org/license/\n"
        )

    def _try_brew_opus(self) -> Path | None:
        """Copy brew-installed opus-tools and shared libs to cache."""
        brew_prefix = shutil.which("opusenc")
        if brew_prefix is None:
            return None

        brew_bin_dir = Path(brew_prefix).parent
        self._bin_dir.mkdir(parents=True, exist_ok=True)

        for bin_name in (self.ENCODER_NAME, self.DECODER_NAME):
            src_file = brew_bin_dir / exe_name(bin_name)
            if src_file.is_file():
                shutil.copy2(str(src_file), str(self._bin_dir / exe_name(bin_name)))

        # Copy shared libraries
        lib_dir = self.build_dir / "lib"
        lib_dir.mkdir(parents=True, exist_ok=True)
        brew_lib = brew_bin_dir.parent / "lib"
        for lib_pattern in ["libopusenc.so*", "libopus.so*", "libFLAC.so*", "libogg.so*"]:
            for lib_file in brew_lib.glob(lib_pattern):
                if lib_file.is_file() and ".so" in lib_file.name:
                    shutil.copy2(str(lib_file), str(lib_dir / lib_file.name))

        return self._bin_dir

    def _download_prebuilt(self, key: str) -> Path:
        """Extract pre-built opus-tools and copy to bin dir."""
        url = self.PREBUILT_URLS[key]
        archive_dir = self.build_dir / "src"
        archive_dir.mkdir(parents=True, exist_ok=True)

        with tempfile.TemporaryDirectory() as tmp:
            zip_file = Path(tmp) / "opus-tools.zip"
            download_file(url, zip_file)

            with zipfile.ZipFile(zip_file) as zf:
                zf.extractall(archive_dir)  # noqa: S202

        # Find and copy extracted tools to bin dir
        self._bin_dir.mkdir(parents=True, exist_ok=True)
        for bin_name in (self.ENCODER_NAME, self.DECODER_NAME):
            # Pre-built archives contain .exe files
            found = list(archive_dir.rglob(f"{bin_name}.exe")) + list(archive_dir.rglob(bin_name))
            if found:
                shutil.copy2(str(found[0]), str(self._bin_dir / exe_name(bin_name)))

        if self.is_installed():
            return self._bin_dir

        raise BuildError(self.codec_name, "opusenc not found in pre-built archive")

    def _download_source(self) -> Path:
        """Download and extract libopus source tarball."""
        source_dir = self.build_dir / "src"
        if source_dir.is_dir():
            return source_dir

        with tempfile.TemporaryDirectory() as tmp:
            tar_file = Path(tmp) / "opus.tar.gz"
            download_file(self.SOURCE_URL, tar_file)

            with tarfile.open(tar_file) as tf:
                members = [m for m in tf.getmembers() if m.isdir() and m.name.startswith("opus-")]
                if not members:
                    raise BuildError(
                        self.codec_name,
                        f"Unexpected tar structure in {self.SOURCE_URL}",
                    )
                prefix = members[0].name
                for m in tf.getmembers():
                    if m.name.startswith(f"{prefix}/"):
                        tf.extract(m, self.build_dir)

        extracted = self.build_dir / prefix
        if not extracted.is_dir():
            raise BuildError(
                self.codec_name,
                f"Source extraction failed: {extracted} not found",
            )
        return extracted
