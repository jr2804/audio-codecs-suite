"""Codec setup manager — download, extract, and build reference implementations.

The module provides:

- :class:`SetupProvider` — abstract base for per-codec download/build recipes
- :class:`SetupAllResult` — result of setting up all codecs
- :class:`SetupManager` — orchestrator that manages setup providers and runs setups
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path
from typing import ClassVar

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.exceptions import BuildError
from audio_codecs_suite.setup.platform import (
    build_job_count,
    detect_build_tools,
    exe_name,
)


class SetupProvider(ABC):
    """Abstract base class for codec download/build recipes.

    Each codec that requires external reference code implements this
    to define how to download and build its encoder/decoder executables.

    Attributes:
        codec_name: Name of the codec this provider handles.
        required_tools: Tools required to build from source (e.g. frozenset({"make"})).
            Subclasses can override to require cmake instead.
        source_sha256: Optional SHA-256 hex digest of the downloaded archive.
            When set, the download helper verifies the digest and raises
            :exc:`BuildError` on mismatch.
    """

    codec_name: str
    required_tools: ClassVar[frozenset[str]] = frozenset()  # overridden per provider
    source_sha256: ClassVar[str | None] = None  # hex SHA-256 of the downloaded archive

    def __init__(self, config: CodecConfig | None = None) -> None:
        self._config = config or CodecConfig()
        self._bin_dir = self.build_dir / "bin"

    @property
    def build_dir(self) -> Path:
        """Directory where the codec's source is built.

        Returns:
            Path like ``~/.cache/audio-codecs-suite/<codec-name>/``.
        """
        return self._config.cache_dir / self.codec_name

    @property
    def bin_dir(self) -> Path:
        """Directory containing built executables."""
        return self._bin_dir

    def is_available(self) -> bool:
        """Check if a C compiler and required build tools are available.

        A codec is available when the system has a C compiler and all
        tools listed in ``required_tools`` are present.
        """
        available = detect_build_tools()
        return self.required_tools.issubset(set(available))

    @abstractmethod
    def license_text(self) -> str:
        """Return the codec's license text for display."""

    @property
    def encoder_file(self) -> Path:
        """Path to the built encoder executable."""
        return self._bin_dir / exe_name(self.encoder_name)

    @property
    def decoder_file(self) -> Path:
        """Path to the built decoder executable."""
        return self._bin_dir / exe_name(self.decoder_name)

    def is_installed(self) -> bool:
        """Check if executables exist in the platform-aware cache dir.

        Returns:
            True if both encoder and decoder exist (with .exe on Windows).
        """
        return self.encoder_file.is_file() and self.decoder_file.is_file()

    @property
    @abstractmethod
    def encoder_name(self) -> str:
        """Filename of the encoder executable."""

    @property
    @abstractmethod
    def decoder_name(self) -> str:
        """Filename of the decoder executable."""

    @abstractmethod
    def download(self) -> Path:
        """Download the codec's reference source code.

        Returns:
            Path to the directory containing the downloaded source.
        """

    @abstractmethod
    def build(self, source_dir: Path) -> Path:
        """Build the codec's encoder/decoder from source.

        Args:
            source_dir: Directory containing the downloaded source code.

        Returns:
            Path to the directory containing the built executables.
        """

    def setup(self) -> Path:
        """Run the full setup: check installed → prebuilt → download + build.

        Returns:
            Path to the directory containing the built executables.

        Raises:
            BuildError: If any step fails.
        """
        # 1. Already installed?
        if self.is_installed():
            return self.build_dir / "bin"

        # 2. Try pre-built binaries
        prebuilt = self.download_prebuilt()
        if prebuilt is not None:
            return prebuilt

        # 3. Build from source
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

    @staticmethod
    def download_prebuilt() -> Path | None:
        """Download pre-built binaries if available.

        Override in subclasses that support pre-built downloads.

        Returns:
            Path to the binary directory, or None if not available.
        """
        return None

    def _ensure_bin_dir(self) -> None:
        """Create the binary output directory if it does not exist."""
        self._bin_dir.mkdir(parents=True, exist_ok=True)


@dataclass
class SetupAllResult:
    """Result of setting up all codecs.

    Attributes:
        succeeded: Mapping of codec name to binary directory path.
        failed: Mapping of codec name to error message.
    """

    succeeded: dict[str, Path] = field(default_factory=dict)
    failed: dict[str, str] = field(default_factory=dict)

    @property
    def all_ok(self) -> bool:
        """Whether all codecs were set up successfully."""
        return not self.failed


# Provider registry: maps codec name → provider class
_providers: dict[str, type[SetupProvider]] = {}


def register_provider(cls: type[SetupProvider]) -> type[SetupProvider]:
    """Register a setup provider class.

    Can be used as a decorator::

        @register_provider
        class AMRProvider(SetupProvider): ...

    Args:
        cls: The provider class to register.

    Returns:
        The same class, unchanged (for decorator use).
    """
    _providers[cls.codec_name] = cls
    return cls


def get_provider(codec_name: str, config: CodecConfig | None = None) -> SetupProvider:
    """Get a setup provider instance for a codec.

    Args:
        codec_name: Name of the codec.
        config: Optional configuration.

    Returns:
        An instance of the setup provider.

    Raises:
        BuildError: If no provider is registered for the codec.
    """
    if codec_name not in _providers:
        available = ", ".join(sorted(_providers.keys())) or "(none)"
        msg = f"No setup provider for codec '{codec_name}'. Available: {available}"
        raise BuildError(codec_name, msg)
    return _providers[codec_name](config=config)


def list_provider_names() -> list[str]:
    """Return sorted list of registered provider names."""
    return sorted(_providers.keys())


class SetupManager:
    """Orchestrates codec setup: download, build, and status tracking.

    Usage::

        manager = SetupManager()
        manager.setup_codec("amr")
    """

    def __init__(self, config: CodecConfig | None = None) -> None:
        self._config = config or CodecConfig()

    @property
    def config(self) -> CodecConfig:
        """Return the codec configuration."""
        return self._config

    def setup_codec(self, codec_name: str) -> Path:
        """Download and build a codec's reference implementation.

        Args:
            codec_name: Name of the codec to set up.

        Returns:
            Path to the directory containing the built executables.

        Raises:
            BuildError: If setup fails or no provider is found.
        """
        provider = get_provider(codec_name, self._config)
        return provider.setup()

    def setup_all(self) -> SetupAllResult:
        """Set up all registered codecs gracefully in parallel.

        Each provider runs in its own build directory and does not share
        state with the others, so they are safe to build concurrently.
        Per-provider errors are captured without aborting the remaining
        builds, and all failures are reported at the end.

        Concurrency is bounded by :func:`build_job_count` (typically
        ``os.cpu_count()``).

        Returns:
            SetupAllResult with succeeded and failed mappings.
        """
        result = SetupAllResult()
        provider_names = list_provider_names()
        if not provider_names:
            return result
        max_workers = max(1, min(len(provider_names), build_job_count()))
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = {pool.submit(self.setup_codec, name): name for name in provider_names}
            for future in as_completed(futures):
                name = futures[future]
                try:
                    result.succeeded[name] = future.result()
                except BuildError as exc:
                    result.failed[name] = str(exc)
        return result

    def is_codec_installed(self, codec_name: str) -> bool:
        """Check if a codec is already installed (built).

        Args:
            codec_name: Name of the codec.

        Returns:
            True if the codec's build directory contains executables.
        """
        try:
            provider = get_provider(codec_name, self._config)
        except BuildError:
            return False
        return provider.is_installed()

    def get_license(self, codec_name: str) -> str:
        """Get license text for a codec.

        Args:
            codec_name: Name of the codec.

        Returns:
            License text string.

        Raises:
            BuildError: If no provider is found.
        """
        provider = get_provider(codec_name, self._config)
        return provider.license_text()
