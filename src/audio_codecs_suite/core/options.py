"""Composable option dataclasses for codec encode/decode operations.

Options use composition, not deep inheritance. Each option group is a
standalone dataclass covering one concern (bitrate, DTX, bandwidth, etc.).
Per-codec option types compose only the groups they need.

Adding a future codec?  Create a new composed dataclass mixing in only
the groups relevant to that codec.  No base-class changes required.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# ── Composable option groups ─────────────────────────────────────────────


@dataclass(frozen=True)
class BitrateOptions:
    """Bitrate selection — every codec has one.

    Attributes:
        bitrate: Target bitrate in kbps.
    """

    bitrate: float


@dataclass(frozen=True)
class SampleRateOptions:
    """Sample rate selection.

    Attributes:
        sample_rate: Sample rate in Hz. ``None`` means auto-detect from input.
    """

    sample_rate: int | None = field(default=None, kw_only=True)


@dataclass(frozen=True)
class DtxOptions:
    """Discontinuous Transmission / Comfort Noise Generation.

    Attributes:
        dtx: Enable DTX mode.
        dtx_sid_interval: SID (Silence Insertion Descriptor) update interval
            in frames. Only meaningful when ``dtx`` is ``True``.
            EVS valid range: 3–100.
    """

    dtx: bool = field(default=False, kw_only=True)
    dtx_sid_interval: int | None = field(default=None, kw_only=True)


@dataclass(frozen=True)
class BandwidthLimitOptions:
    """Audio bandwidth limiting.

    Attributes:
        max_bandwidth: Maximum audio bandwidth. ``None`` = codec default.
            EVS supports: ``"NB"``, ``"WB"``, ``"SWB"``, ``"FB"``.
    """

    max_bandwidth: str | None = field(default=None, kw_only=True)


@dataclass(frozen=True)
class VoipOptions:
    """VoIP / channel-aware mode.

    Attributes:
        voip_mode: Enable VoIP mode (channel-aware coding).
    """

    voip_mode: bool = field(default=False, kw_only=True)


@dataclass(frozen=True)
class BitstreamFormatOptions:
    """Bitstream format selection.

    Attributes:
        bitstream_format: Bitstream format identifier.
            Common values: ``"g192"``, ``"mime"``, ``"rfc4867"``.
    """

    bitstream_format: str = field(default="g192", kw_only=True)


@dataclass(frozen=True)
class DelayCompensationOptions:
    """Decoder delay compensation control.

    Attributes:
        delay_compensation: Enable decoder delay compensation.
    """

    delay_compensation: bool = field(default=True, kw_only=True)


@dataclass(frozen=True)
class FrameDurationOptions:
    """Frame duration selection.

    Attributes:
        frame_duration_ms: Frame duration in milliseconds.
            LC3plus supports: 10, 5, 2.5.
    """

    frame_duration_ms: float = field(default=10.0, kw_only=True)


# ── Per-codec composed encode options ────────────────────────────────────


@dataclass(frozen=True)
class AMREncodeOptions(BitrateOptions):
    """AMR encode options — bitrate only (sample rate fixed at 8 kHz)."""


@dataclass(frozen=True)
class AMRDecodeOptions:
    """AMR decode options — no configurable parameters."""


@dataclass(frozen=True)
class AMRWBEncodeOptions(BitrateOptions):
    """AMR-WB encode options — bitrate only (sample rate fixed at 16 kHz)."""


@dataclass(frozen=True)
class AMRWBDecodeOptions:
    """AMR-WB decode options — no configurable parameters."""


@dataclass(frozen=True)
class EVSEncodeOptions(
    BitrateOptions,
    SampleRateOptions,
    DtxOptions,
    BandwidthLimitOptions,
    VoipOptions,
):
    """EVS encode options — full-featured."""


@dataclass(frozen=True)
class EVSDecodeOptions(SampleRateOptions, BitstreamFormatOptions, DelayCompensationOptions):
    """EVS decode options."""


@dataclass(frozen=True)
class G722EncodeOptions(BitrateOptions):
    """G.722 encode options — bitrate maps to mode (48/56/64 kbps)."""


@dataclass(frozen=True)
class G722DecodeOptions:
    """G.722 decode options — no configurable parameters."""


@dataclass(frozen=True)
class LC3PlusEncodeOptions(BitrateOptions, SampleRateOptions, FrameDurationOptions):
    """LC3plus encode options."""


@dataclass(frozen=True)
class LC3PlusDecodeOptions(FrameDurationOptions):
    """LC3plus decode options."""
