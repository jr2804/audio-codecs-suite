"""Tests for codec registry."""

from __future__ import annotations

import pytest

from audio_codecs_suite.core.registry import CodecRegistry, registry
from audio_codecs_suite.exceptions import CodecError


class TestCodecRegistry:
    """Tests for CodecRegistry."""

    def test_singleton_has_passthrough(self) -> None:
        names = registry.list_names()
        assert "passthrough" in names

    def test_get_unknown_codec(self) -> None:
        with pytest.raises(CodecError, match="Unknown codec"):
            registry.get("nonexistent-codec")

    def test_register_duplicate(self) -> None:
        from audio_codecs_suite.codecs.passthrough import PassthroughCodec

        fresh = CodecRegistry()
        fresh.register(PassthroughCodec)
        with pytest.raises(CodecError, match="already registered"):
            fresh.register(PassthroughCodec)

    def test_get_returns_instance(self) -> None:
        codec = registry.get("passthrough")
        assert codec.name == "passthrough"

    def test_list_names_sorted(self) -> None:
        names = registry.list_names()
        assert names == sorted(names)

    def test_list_installed_includes_passthrough(self) -> None:
        installed = registry.list_installed()
        assert "passthrough" in installed

    def test_list_all_with_status(self) -> None:
        statuses = registry.list_all_with_status()
        assert len(statuses) >= 1
        passthrough = next(s for s in statuses if s["name"] == "passthrough")
        assert passthrough["installed"] is True
