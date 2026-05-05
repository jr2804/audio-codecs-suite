"""Tests for codec capabilities: ChannelRange, FormatMode, MetadataRequirement."""

from __future__ import annotations

import pytest

from audio_codecs_suite.core.codec import (
    ChannelRange,
    FormatMode,
    MetadataRequirement,
)
from audio_codecs_suite.core.registry import registry

# ── ChannelRange unit tests ──────────────────────────────────────────────


class TestChannelRange:
    """Test ChannelRange dataclass."""

    def test_default_mono(self) -> None:
        cr = ChannelRange()
        assert cr.min == 1
        assert cr.max == 1

    def test_custom_range(self) -> None:
        cr = ChannelRange(2, 8)
        assert cr.min == 2
        assert cr.max == 8

    def test_single_channel(self) -> None:
        cr = ChannelRange(6, 6)
        assert 6 in cr
        assert 5 not in cr
        assert 7 not in cr

    def test_contains_in_range(self) -> None:
        cr = ChannelRange(1, 4)
        for i in range(1, 5):
            assert i in cr

    def test_contains_out_of_range(self) -> None:
        cr = ChannelRange(1, 4)
        assert 0 not in cr
        assert 5 not in cr

    def test_repr_single(self) -> None:
        assert repr(ChannelRange(1, 1)) == "ChannelRange(1)"

    def test_repr_range(self) -> None:
        assert repr(ChannelRange(1, 20)) == "ChannelRange(1–20)"


# ── FormatMode tests ─────────────────────────────────────────────────────


class TestFormatMode:
    """Test FormatMode descriptor."""

    def test_defaults(self) -> None:
        fm = FormatMode("test", "Test Mode")
        assert fm.name == "test"
        assert fm.label == "Test Mode"
        assert fm.channels == ChannelRange(1, 1)
        assert fm.metadata == MetadataRequirement.NONE
        assert fm.bitrates is None

    def test_custom_channels(self) -> None:
        fm = FormatMode("stereo", "Stereo", channels=ChannelRange(2, 2))
        assert fm.channels == ChannelRange(2, 2)
        assert 2 in fm.channels

    def test_required_metadata(self) -> None:
        fm = FormatMode(
            "ism",
            "ISM",
            metadata=MetadataRequirement.REQUIRED,
        )
        assert fm.metadata == MetadataRequirement.REQUIRED

    def test_custom_bitrates(self) -> None:
        fm = FormatMode("test", "Test", bitrates=(13.2, 16.4, 24.4))
        assert fm.bitrates is not None
        assert len(fm.bitrates) == 3


# ── Per-codec capability tests ───────────────────────────────────────────


class TestCodecCapabilities:
    """Test that all registered codecs have correct capabilities."""

    # Mono-only codecs
    @pytest.mark.parametrize(
        "name",
        ["amr", "amr-wb", "g722", "g723", "g726", "g729", "g7291", "codec2"],
    )
    def test_mono_codecs(self, name: str) -> None:
        codec = registry.get(name)
        assert codec.channels == ChannelRange(1, 1)
        assert codec.format_modes == ()
        assert codec.supports_channel_count(1)
        assert not codec.supports_channel_count(2)

    def test_evs_mono(self) -> None:
        codec = registry.get("evs")
        assert codec.channels == ChannelRange(1, 1)
        assert len(codec.format_modes) == 5
        assert codec.get_format_mode("nb") is not None
        assert codec.get_format_mode("amr_wb_io") is not None

    def test_lc3_up_to_2ch(self) -> None:
        codec = registry.get("lc3")
        assert codec.channels == ChannelRange(1, 2)
        assert codec.supports_channel_count(1)
        assert codec.supports_channel_count(2)
        assert not codec.supports_channel_count(3)

    def test_lc3plus_up_to_2ch(self) -> None:
        codec = registry.get("lc3plus")
        assert codec.channels == ChannelRange(1, 2)

    def test_opus_multi_channel(self) -> None:
        codec = registry.get("opus")
        assert codec.channels == ChannelRange(1, 255)
        assert codec.supports_channel_count(1)
        assert codec.supports_channel_count(2)
        assert codec.supports_channel_count(64)
        assert len(codec.format_modes) == 3

        mono = codec.get_format_mode("mono")
        assert mono is not None
        assert mono.channels == ChannelRange(1, 1)

        stereo = codec.get_format_mode("stereo")
        assert stereo is not None
        assert stereo.channels == ChannelRange(2, 2)

    def test_sbc_modes(self) -> None:
        codec = registry.get("sbc")
        assert codec.channels == ChannelRange(1, 2)
        assert len(codec.format_modes) == 2

        sbc = codec.get_format_mode("sbc")
        assert sbc is not None
        assert sbc.channels == ChannelRange(1, 2)

        msbc = codec.get_format_mode("msbc")
        assert msbc is not None
        assert msbc.channels == ChannelRange(1, 1)

    def test_passthrough_any_channels(self) -> None:
        codec = registry.get("passthrough")
        assert codec.channels == ChannelRange(1, 999)
        assert codec.supports_channel_count(128)


# ── IVAS capabilities ────────────────────────────────────────────────────


class TestIVASCapabilities:
    """Test IVAS codec has correct channel/mode/metadata annotations."""

    @pytest.fixture
    def ivas(self) -> object:
        return registry.get("ivas")

    def test_overall_channels(self, ivas: object) -> None:
        assert ivas.channels == ChannelRange(1, 20)

    def test_eight_format_modes(self, ivas: object) -> None:
        assert len(ivas.format_modes) == 8

    def test_mono_mode(self, ivas: object) -> None:
        fm = ivas.get_format_mode("mono")
        assert fm is not None
        assert fm.channels == ChannelRange(1, 1)
        assert fm.metadata == MetadataRequirement.NONE
        assert fm.bitrates is not None
        assert 13.2 in fm.bitrates

    def test_stereo_mode(self, ivas: object) -> None:
        fm = ivas.get_format_mode("stereo")
        assert fm is not None
        assert fm.channels == ChannelRange(2, 2)
        assert fm.metadata == MetadataRequirement.NONE

    def test_ism_mode_requires_metadata(self, ivas: object) -> None:
        fm = ivas.get_format_mode("ism")
        assert fm is not None
        assert fm.channels == ChannelRange(1, 4)
        assert fm.metadata == MetadataRequirement.REQUIRED

    def test_sba_mode(self, ivas: object) -> None:
        fm = ivas.get_format_mode("sba")
        assert fm is not None
        assert fm.channels == ChannelRange(4, 16)

    def test_masa_mode_requires_metadata(self, ivas: object) -> None:
        fm = ivas.get_format_mode("masa")
        assert fm is not None
        assert fm.metadata == MetadataRequirement.REQUIRED

    def test_mc_mode(self, ivas: object) -> None:
        fm = ivas.get_format_mode("mc")
        assert fm is not None
        assert fm.channels == ChannelRange(6, 12)

    def test_ism_sba_mode(self, ivas: object) -> None:
        fm = ivas.get_format_mode("ism_sba")
        assert fm is not None
        assert fm.channels == ChannelRange(5, 20)
        assert fm.metadata == MetadataRequirement.REQUIRED

    def test_ism_masa_mode(self, ivas: object) -> None:
        fm = ivas.get_format_mode("ism_masa")
        assert fm is not None
        assert fm.channels == ChannelRange(2, 6)
        assert fm.metadata == MetadataRequirement.REQUIRED

    def test_channel_range_per_mode(self, ivas: object) -> None:
        assert ivas.get_channel_range("mono") == ChannelRange(1, 1)
        assert ivas.get_channel_range("stereo") == ChannelRange(2, 2)
        assert ivas.get_channel_range("mc") == ChannelRange(6, 12)
        assert ivas.get_channel_range("sba") == ChannelRange(4, 16)
        assert ivas.get_channel_range() == ChannelRange(1, 20)

    def test_supports_channel_count_per_mode(self, ivas: object) -> None:
        assert ivas.supports_channel_count(1, "mono")
        assert not ivas.supports_channel_count(2, "mono")
        assert ivas.supports_channel_count(6, "mc")
        assert not ivas.supports_channel_count(4, "mc")

    def test_unknown_mode_returns_default(self, ivas: object) -> None:
        assert ivas.get_channel_range("nonexistent") == ChannelRange(1, 20)
        assert ivas.get_format_mode("nonexistent") is None

    def test_no_metadata_modes(self, ivas: object) -> None:
        """Mono, stereo, SBA, MC should not require metadata."""
        for mode_name in ("mono", "stereo", "sba", "mc"):
            fm = ivas.get_format_mode(mode_name)
            assert fm is not None
            assert fm.metadata == MetadataRequirement.NONE

    def test_metadata_required_modes(self, ivas: object) -> None:
        """ISM, MASA, ISM-SBA, ISM-MASA should require metadata."""
        for mode_name in ("ism", "masa", "ism_sba", "ism_masa"):
            fm = ivas.get_format_mode(mode_name)
            assert fm is not None
            assert fm.metadata == MetadataRequirement.REQUIRED
