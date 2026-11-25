"""Per-codec download and build recipes.

Each provider knows how to download, extract, and build a specific
codec's SDO reference implementation from source.
"""

from __future__ import annotations

import os
import platform
import shutil
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.runners import run_build_command
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.manager import SetupProvider, register_provider
from audio_codecs_suite.setup.platform import configure_argv, exe_name, has_make, make_command
from audio_codecs_suite.setup.providers._download import download_file
from audio_codecs_suite.setup.providers._extract import safe_extract_zip

_HERE = Path(__file__).parent
_PKGCONFIG_SHIM = f'"{sys.executable}" "{_HERE / "_pkgconfig_shim.py"}"'


@register_provider
class OpusProvider(SetupProvider):
    """Download and build Opus codec tools from source.

    Opus is a general-purpose audio codec (not speech-specific) supporting
    multi-channel audio (the first multi-channel codec in this suite).
    The encoder (opusenc) reads WAV and outputs .opus files.
    The decoder (opusdec) reads .opus and outputs WAV.

    Build strategy:
      - libopus and libogg via CMake (both ship CMakeLists.txt)
      - opus-tools via autotools with a pkg-config shim pointing at staging
    """

    codec_name = "opus"
    standard_version: ClassVar[str] = "IETF RFC 6716 (09/2012, updated by RFC 8253)"
    source_version: ClassVar[str] = "Xiph libopus 1.6.1, libogg 1.3.5, opus-tools 0.2"
    required_tools: ClassVar[frozenset[str]] = frozenset()

    # Pre-built binaries for supported platforms
    PREBUILT_URLS: ClassVar[dict[str, str]] = {
        "windows": "https://archive.mozilla.org/pub/opus/win32/opus-tools-0.2-opus-1.3.zip",
    }

    ENCODER_NAME = "opusenc"
    DECODER_NAME = "opusdec"

    OSUOSL = "https://ftp.osuosl.org/pub/xiph/releases/opus"
    MIRROR = "https://ftp.osuosl.org/pub/xiph/releases"
    OPUS_URL = f"{OSUOSL}/opus-1.6.1.tar.gz"
    OGG_URL = f"{MIRROR}/ogg/libogg-1.3.5.tar.gz"
    TOOLS_URL = f"{OSUOSL}/opus-tools-0.2.tar.gz"

    @property
    def encoder_name(self) -> str:
        return self.ENCODER_NAME

    @property
    def decoder_name(self) -> str:
        return self.DECODER_NAME

    @override
    def setup(self) -> Path:
        """Opus setup: try pre-built first, then normal download+build."""
        if self.is_installed():
            return self.build_dir / "bin"

        system = platform.system().lower()

        # Windows: use pre-built binaries.  Autotools configure does not
        # work reliably under MinGW/MSYS2 (cross-compile detection issues,
        # conftest path problems), so prebuilt is the only supported path.
        if system == "windows":
            key = "windows"
            if key in self.PREBUILT_URLS:
                result = self._download_prebuilt(key)
                if result is not None:
                    return result

        if system == "linux":
            brew_dir = self._try_brew_opus()
            if brew_dir is not None:
                return brew_dir

        return self._do_source_build()

    @override
    def download(self) -> Path:
        """Download libopus, libogg, and opus-tools sources."""
        # Extract all three — returns libopus src dir
        self._extract_tarball(self.OPUS_URL)
        self._extract_tarball(self.OGG_URL)
        self._extract_tarball(self.TOOLS_URL)

        src_dir = self.build_dir / "src"
        for d in sorted(src_dir.iterdir()):
            if d.is_dir() and d.name.startswith("opus-") and not d.name.startswith("opus-tools"):
                return d
        raise BuildError(self.codec_name, "libopus source directory not found after extraction")

    @override
    def build(self, source_dir: Path) -> Path:
        """Build libopus, libogg, and opus-tools from source.

        Strategy:
          1. libopus via CMake → install to staging
          2. libogg via CMake → install to staging
          3. opus-tools via autotools (configure) with a pkg-config shim
        """
        self._ensure_bin_dir()

        if not has_make():
            raise BuildError(self.codec_name, "make not found — cannot build opus from source")

        cmake_bin = shutil.which("cmake")
        if cmake_bin is None:
            raise BuildError(self.codec_name, "cmake not found — cannot build opus from source")

        staging = self.build_dir / "staging"
        staging.mkdir(parents=True, exist_ok=True)

        # 1. Build libopus via CMake
        libopus_src = self._find_extracted_dir("opus-", exclude="opus-tools")
        self._cmake_build(
            libopus_src,
            staging,
            cmake_bin,
            extra_defs={
                "OPUS_BUILD_SHARED": "ON",
                "OPUS_BUILD_TESTING": "OFF",
                "OPUS_BUILD_PROGRAMS": "OFF",
            },
        )

        # 2. Build libogg via CMake
        libogg_src = self._find_extracted_dir("libogg-")
        self._cmake_build(
            libogg_src,
            staging,
            cmake_bin,
            extra_defs={
                "BUILD_TESTING": "OFF",
                "BUILD_SHARED_LIBS": "ON",
            },
        )

        # 3. Build opus-tools via autotools + pkg-config shim
        tools_src = self._find_extracted_dir("opus-tools-")
        self._build_opus_tools(tools_src, staging)

        # 4. Copy binaries
        self._copy_built_binaries(tools_src, staging)

        # 5. Copy shared libraries
        self._copy_shared_libs(staging)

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

    def _copy_built_binaries(self, tools_src: Path, staging: Path) -> None:
        """Copy built binaries from staging to bin dir."""
        for bin_name in (self.ENCODER_NAME, self.DECODER_NAME):
            src = staging / "bin" / bin_name
            if not src.is_file():
                src = staging / "bin" / f"{bin_name}.exe"
            if not src.is_file():
                bin_candidates = list(tools_src.rglob(bin_name))
                if bin_candidates:
                    src = bin_candidates[0]
            if not src.is_file():
                raise BuildError(
                    self.codec_name,
                    f"Built '{bin_name}' not found in {staging / 'bin'}",
                )
            shutil.copy2(str(src), str(self._bin_dir / bin_name))

    def _copy_shared_libs(self, staging: Path) -> None:
        """Copy shared libraries from staging to lib dir."""
        lib_dir = self.build_dir / "lib"
        lib_dir.mkdir(parents=True, exist_ok=True)
        if sys.platform == "win32":
            lib_patterns = ["*opus*.dll", "*ogg*.dll"]
        else:
            lib_patterns = ["libopus*.so*", "libogg*.so*"]
        for pattern in lib_patterns:
            for lib_file in staging.rglob(pattern):
                shutil.copy2(str(lib_file), str(lib_dir / lib_file.name))

    def _do_source_build(self) -> Path:
        """Download and build from source, wrapping errors."""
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

    def _find_extracted_dir(self, prefix: str, exclude: str = "") -> Path:
        """Find an extracted source directory by name prefix."""
        src_dir = self.build_dir / "src"
        for d in sorted(src_dir.iterdir()):
            if d.is_dir() and d.name.startswith(prefix) and (not exclude or exclude not in d.name):
                return d
        raise BuildError(
            self.codec_name,
            f"Source directory starting with '{prefix}' not found in {src_dir}",
        )

    def _cmake_build(
        self,
        src_dir: Path,
        prefix: Path,
        cmake_bin: str,
        extra_defs: dict[str, str] | None = None,
    ) -> None:
        """Run cmake + make + make install for a CMake-based project."""
        build_sub = src_dir / "_build"
        build_sub.mkdir(parents=True, exist_ok=True)

        defs = {
            "CMAKE_INSTALL_PREFIX": str(prefix),
            "CMAKE_BUILD_TYPE": "Release",
            "CMAKE_POLICY_VERSION_MINIMUM": "3.5",
            **(extra_defs or {}),
        }
        defs_args = [f"-D{k}={v}" for k, v in defs.items()]

        run_build_command(
            [cmake_bin, str(src_dir), *defs_args],
            codec_name=self.codec_name,
            cwd=build_sub,
            timeout=120,
        )
        nproc = str(os.cpu_count() or 1)
        run_build_command(
            [cmake_bin, "--build", ".", "-j", nproc],
            codec_name=self.codec_name,
            cwd=build_sub,
            timeout=300,
        )
        run_build_command(
            [cmake_bin, "--install", "."],
            codec_name=self.codec_name,
            cwd=build_sub,
            timeout=120,
        )

    def _build_opus_tools(self, tools_src: Path, staging: Path) -> None:
        """Build opus-tools via autotools configure+make, using a pkg-config shim."""
        cfg = tools_src / "configure"
        if not cfg.is_file():
            raise BuildError(
                self.codec_name,
                f"No configure script found in {tools_src}",
            )

        old_pkg_config = os.environ.get("PKG_CONFIG")
        old_staging = os.environ.get("OPUS_STAGING_DIR")
        os.environ["PKG_CONFIG"] = _PKGCONFIG_SHIM
        os.environ["OPUS_STAGING_DIR"] = str(staging)
        try:
            nproc = str(os.cpu_count() or 1)
            run_build_command(
                configure_argv(cfg, f"--prefix={staging}", "--disable-doc", "--disable-oggtest"),
                codec_name=self.codec_name,
                cwd=tools_src,
                timeout=120,
            )
            run_build_command(
                [*make_command(), "-j", nproc],
                codec_name=self.codec_name,
                cwd=tools_src,
                timeout=300,
            )
            run_build_command(
                [*make_command(), "install"],
                codec_name=self.codec_name,
                cwd=tools_src,
                timeout=120,
            )
        finally:
            if old_pkg_config is not None:
                os.environ["PKG_CONFIG"] = old_pkg_config
            else:
                os.environ.pop("PKG_CONFIG", None)
            if old_staging is not None:
                os.environ["OPUS_STAGING_DIR"] = old_staging
            else:
                os.environ.pop("OPUS_STAGING_DIR", None)

    def _try_brew_opus(self) -> Path | None:
        brew_prefix = shutil.which("opusenc")
        if brew_prefix is None:
            return None

        brew_bin_dir = Path(brew_prefix).parent
        self._ensure_bin_dir()

        for bin_name in (self.ENCODER_NAME, self.DECODER_NAME):
            src_file = brew_bin_dir / exe_name(bin_name)
            if src_file.is_file():
                shutil.copy2(str(src_file), str(self._bin_dir / exe_name(bin_name)))

        lib_dir = self.build_dir / "lib"
        lib_dir.mkdir(parents=True, exist_ok=True)
        brew_lib = brew_bin_dir.parent / "lib"
        for lib_pattern in ["libopusenc.so*", "libopus.so*", "libFLAC.so*", "libogg.so*"]:
            for lib_file in brew_lib.glob(lib_pattern):
                if lib_file.is_file() and ".so" in lib_file.name:
                    shutil.copy2(str(lib_file), str(lib_dir / lib_file.name))

        return self._bin_dir

    def _download_prebuilt(self, key: str) -> Path:
        url = self.PREBUILT_URLS[key]
        archive_dir = self.build_dir / "src"
        archive_dir.mkdir(parents=True, exist_ok=True)

        with tempfile.TemporaryDirectory() as tmp:
            zip_file = Path(tmp) / "opus-tools.zip"
            download_file(url, zip_file)
            with zipfile.ZipFile(zip_file) as zf:
                safe_extract_zip(zf, archive_dir)

        self._ensure_bin_dir()
        for bin_name in (self.ENCODER_NAME, self.DECODER_NAME):
            found = list(archive_dir.rglob(f"{bin_name}.exe")) + list(archive_dir.rglob(bin_name))
            if found:
                shutil.copy2(str(found[0]), str(self._bin_dir / exe_name(bin_name)))

        if self.is_installed():
            return self._bin_dir
        raise BuildError(self.codec_name, "opusenc not found in pre-built archive")

    def _extract_tarball(self, url: str) -> Path:
        """Download and extract a .tar.gz tarball into build_dir/src/."""
        src_dir = self.build_dir / "src"
        src_dir.mkdir(parents=True, exist_ok=True)

        fname = url.rstrip("/").split("/")[-1]
        prefix = fname.removesuffix(".tar.gz")
        extracted = src_dir / prefix
        if extracted.is_dir():
            return extracted

        with tempfile.TemporaryDirectory() as tmp:
            tar_file = Path(tmp) / fname
            download_file(url, tar_file)
            with tarfile.open(tar_file) as tf:
                members = tf.getmembers()
                top = None
                for m in members:
                    parts = m.name.split("/")
                    if m.isdir() and len(parts) >= 1:
                        top = parts[0]
                        break
                if not top:
                    raise BuildError(self.codec_name, f"Unexpected tar structure in {url}")
                target = src_dir / top
                if target.exists():
                    return target
                for m in members:
                    tf.extract(m, src_dir, filter="data")

        extracted = src_dir / prefix
        if not extracted.is_dir():
            raise BuildError(
                self.codec_name,
                f"Source extraction failed: {extracted} not found from {url}",
            )
        return extracted
