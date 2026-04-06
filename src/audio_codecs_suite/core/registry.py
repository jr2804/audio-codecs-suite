"""Codec registry for discovery and management of available codecs."""

from __future__ import annotations

from typing import TYPE_CHECKING

from audio_codecs_suite.exceptions import CodecError

if TYPE_CHECKING:
    from audio_codecs_suite.config import CodecConfig
    from audio_codecs_suite.core.codec import CodecProtocol


class CodecRegistry:
    """Registry for discovering and instantiating codec wrappers.

    Codecs register themselves via the module-level ``registry`` singleton.
    The registry stores codec *classes* (not instances) keyed by name.
    """

    def __init__(self) -> None:
        self._codecs: dict[str, type[CodecProtocol]] = {}

    def register(self, codec_cls: type[CodecProtocol]) -> type[CodecProtocol]:
        """Register a codec class.

        Can be used as a decorator::

            @registry.register
            class AMRNB(CodecProtocol): ...

        Args:
            codec_cls: The codec class to register.

        Returns:
            The same class, unchanged (for decorator use).

        Raises:
            CodecError: If a codec with the same name is already registered.
        """
        name = codec_cls.name
        if name in self._codecs:
            msg = f"Codec '{name}' is already registered"
            raise CodecError(msg)
        self._codecs[name] = codec_cls
        return codec_cls

    def get(self, name: str, config: CodecConfig | None = None) -> CodecProtocol:
        """Instantiate and return a codec by name.

        Args:
            name: Codec identifier (e.g. 'amr-nb').
            config: Optional configuration to pass to the codec.

        Returns:
            An instance of the requested codec.

        Raises:
            CodecError: If the codec is not registered.
        """
        if name not in self._codecs:
            available = ", ".join(sorted(self._codecs.keys())) or "(none)"
            msg = f"Unknown codec '{name}'. Available: {available}"
            raise CodecError(msg)
        return self._codecs[name](config=config)

    def list_names(self) -> list[str]:
        """Return sorted list of all registered codec names."""
        return sorted(self._codecs.keys())

    def list_installed(self, config: CodecConfig | None = None) -> list[str]:
        """Return sorted list of names of installed codecs.

        Args:
            config: Optional configuration for checking installation status.
        """
        installed: list[str] = []
        for name, cls in self._codecs.items():
            instance = cls(config=config)
            if instance.is_installed:
                installed.append(name)
        return sorted(installed)

    def list_all_with_status(self, config: CodecConfig | None = None) -> list[dict[str, str | bool]]:
        """Return list of dicts with codec name and installation status.

        Args:
            config: Optional configuration for checking installation status.
        """
        result: list[dict[str, str | bool]] = []
        for name, cls in sorted(self._codecs.items()):
            instance = cls(config=config)
            result.append({"name": name, "installed": instance.is_installed})
        return result


# Module-level singleton
registry = CodecRegistry()
