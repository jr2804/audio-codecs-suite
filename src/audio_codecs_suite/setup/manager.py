"""Codec setup manager — download, extract, and build reference implementations.

The module provides:

- :class:`SetupProvider` — abstract base for per-codec download/build recipes
- :class:`SetupManager` — orchestrator that manages setup providers and runs setups
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import TYPE_CHECKING

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.exceptions import BuildError

if TYPE_CHECKING:
    pass


class SetupProvider(ABC):
    """Abstract base class for codec download/build recipes.

    Each codec that requires external reference code implements this
    to define how to download and build its encoder/decoder executables.

    Attributes:
        codec_name: Name of the codec this provider handles.
    """

    codec_name: str

    def __init__(self, config: CodecConfig | None = None) -> None:
        self._config = config or CodecConfig()

    @property
    def build_dir(self) -> Path:
        """Directory where the codec's source is built.

        Returns:
            Path like ``~/.cache/audio-codecs-suite/<codec-name>/``.
        """
        return self._config.cache_dir / self.codec_name

    @abstractmethod
    def is_available(self) -> bool:
        """Check if prerequisites for building are met.

        Returns:
            True if the system has all required tools (compiler, cmake, etc.).
        """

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
        """Run the full setup: download + build.

        Returns:
            Path to the directory containing the built executables.

        Raises:
            BuildError: If any step fails.
        """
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

    @abstractmethod
    def license_text(self) -> str:
        """Return the codec's license text for display."""


# Provider registry: maps codec name → provider class
_providers: dict[str, type[SetupProvider]] = {}


def register_provider(cls: type[SetupProvider]) -> type[SetupProvider]:
    """Register a setup provider class.

    Can be used as a decorator::

        @register_provider
        class AMRNBProvider(SetupProvider): ...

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
        manager.setup_codec("amr-nb")
    """

    def __init__(self, config: CodecConfig | None = None) -> None:
        self._config = config or CodecConfig()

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

    def setup_all(self) -> dict[str, Path]:
        """Set up all registered codecs.

        Returns:
            Dict mapping codec name to the built executables directory.

        Raises:
            BuildError: If any codec fails to set up.
        """
        results: dict[str, Path] = {}
        for name in list_provider_names():
            try:
                results[name] = self.setup_codec(name)
            except BuildError:
                raise
        return results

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
        return provider.is_available()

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
