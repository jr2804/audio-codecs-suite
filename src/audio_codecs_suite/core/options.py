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


@dataclass(frozen=True)
class G7221BandwidthOptions:
    """G.722.1 audio bandwidth selection.

    Attributes:
        bandwidth: Audio bandwidth in Hz. 7000 (7 kHz, main body)
            or 14000 (14 kHz, Annex C). Default is 7000.
    """

    bandwidth: int = field(default=7000, kw_only=True)


@dataclass(frozen=True)
class G7221EncodeOptions(BitrateOptions, G7221BandwidthOptions):
    """G.722.1 encode options — bitrate and bandwidth.

    7 kHz mode: 24 or 32 kbps at 16 kHz sample rate.
    14 kHz mode (Annex C): 24, 32, or 48 kbps at 32 kHz sample rate.
    """


@dataclass(frozen=True)
class G7221DecodeOptions:
    """G.722.1 decode options — no configurable parameters."""


@dataclass(frozen=True)
class MP3QualityOptions:
    """MP3 quality/encoding mode options.

    Attributes:
        quality: Encoding quality (0=best/slowest, 9=worst/fastest).
            Default is 2 (high quality).
        mode: Channel mode: 's' (stereo), 'j' (joint stereo),
            'f' (forced stereo), 'm' (mono), 'a' (auto). Default 'j'.
    """

    quality: int = field(default=2, kw_only=True)
    mode: str = field(default="j", kw_only=True)


@dataclass(frozen=True)
class MP3EncodeOptions(BitrateOptions, SampleRateOptions, MP3QualityOptions):
    """MP3 encode options — bitrate, sample rate, and quality.

    Common bitrates: 64, 96, 128, 192, 256, 320 kbps.
    """


@dataclass(frozen=True)
class MP3DecodeOptions:
    """MP3 decode options — no configurable parameters."""


@dataclass(frozen=True)
class LC3EncodeOptions(BitrateOptions, SampleRateOptions):
    """LC3 encode options — bitrate and optional sample rate."""


@dataclass(frozen=True)
class LC3DecodeOptions:
    """LC3 decode options — no configurable parameters."""


@dataclass(frozen=True)
class OpusEncodeOptions(BitrateOptions, SampleRateOptions):
    """Opus encode options — bitrate and optional sample rate."""


@dataclass(frozen=True)
class OpusDecodeOptions:
    """Opus decode options — no configurable parameters."""


@dataclass(frozen=True)
class G726EncodeOptions(BitrateOptions):
    """G.726 encode options — bitrate maps to ADPCM mode (16/24/32/40 kbps)."""


@dataclass(frozen=True)
class G726DecodeOptions:
    """G.726 decode options — no configurable parameters."""


@dataclass(frozen=True)
class G723EncodeOptions(BitrateOptions):
    """G.723.1 encode options — bitrate 5.3 or 6.3 kbps (fixed at 8 kHz)."""


@dataclass(frozen=True)
class G723DecodeOptions:
    """G.723.1 decode options — no configurable parameters."""


@dataclass(frozen=True)
class G729EncodeOptions(BitrateOptions):
    """G.729 encode options — bitrate fixed at 8 kbps (fixed at 8 kHz)."""


@dataclass(frozen=True)
class G729DecodeOptions:
    """G.729 decode options — no configurable parameters."""


@dataclass(frozen=True)
class G729_1EncodeOptions(BitrateOptions):
    """G.729.1 encode options — bitrate 8-32 kbps."""


@dataclass(frozen=True)
class G729_1DecodeOptions:
    """G.729.1 decode options — no configurable parameters."""


@dataclass(frozen=True)
class Codec2EncodeOptions(BitrateOptions):
    """Codec 2 encode options — bitrate selects the codec mode."""


@dataclass(frozen=True)
class Codec2DecodeOptions(BitrateOptions):
    """Codec 2 decode options — mode (bitrate) must match encoded stream."""

    bitrate: float = 1.3  # default to 1300 bps mode


@dataclass(frozen=True)
class SbcOptions:
    """SBC / mSBC specific options.

    Attributes:
        msbc: Use mSBC mode (Bluetooth HFP speech variant). When ``True``,
            forces 16 kHz mono with fixed parameters per the HFP spec.
            Use this for speech-oriented evaluation of Bluetooth HFP codings.
    """

    msbc: bool = field(default=False, kw_only=True)


@dataclass(frozen=True)
class SBCEncodeOptions(BitrateOptions, SampleRateOptions, SbcOptions):
    """SBC encode options — bitrate, optional sample rate, mSBC mode."""


@dataclass(frozen=True)
class SBCDecodeOptions:
    """SBC decode options — no configurable parameters."""


# ── IVAS options ──────────────────────────────────────────────────────────


@dataclass(frozen=True)
class IvasAudioFormatOptions:
    """IVAS audio format selection.

    Attributes:
        audio_format: Input audio format.
            MONO: EVS-compatible mono (default).
            STEREO: Stereo / binaural.
            ISM: Individual Source Metadata (object-based, 1–4 objects).
            SBA: Scene-Based Audio (Ambisonics ACN/SN3D).
            MASA: Metadata-Assisted Spatial Audio.
            MC: Multi-channel loudspeaker layout.
            ISM_SBA: Combined object + scene.
            ISM_MASA: Combined object + MASA.
    """

    audio_format: str = field(default="mono", kw_only=True)


@dataclass(frozen=True)
class IvasIsmOptions:
    """IVAS ISM (Individual Source Metadata) options.

    Attributes:
        ism_count: Number of ISM objects (1–4).
        ism_extended: Use extended metadata (radius, yaw, pitch).
            Only available at 64 kbps and above.
        ism_metadata_files: List of metadata CSV file paths, one per object.
            Use ``None`` entries for objects without metadata.
    """

    ism_count: int = field(default=1, kw_only=True)
    ism_extended: bool = field(default=False, kw_only=True)
    ism_metadata_files: list[str | None] | None = field(default=None, kw_only=True)


@dataclass(frozen=True)
class IvasSbaOptions:
    """IVAS SBA (Scene-Based Audio / Ambisonics) options.

    Attributes:
        sba_order: Ambisonics order (1=FOA, 2=HOA2, 3=HOA3).
        sba_3d: Use full 3D components (True) or 2D/planar only (False).
    """

    sba_order: int = field(default=1, kw_only=True)
    sba_3d: bool = field(default=True, kw_only=True)


@dataclass(frozen=True)
class IvasMasaOptions:
    """IVAS MASA (Metadata-Assisted Spatial Audio) options.

    Attributes:
        masa_channels: Number of MASA transport channels (1 or 2).
        masa_metadata_file: Path to MASA metadata file (.met).
    """

    masa_channels: int = field(default=1, kw_only=True)
    masa_metadata_file: str | None = field(default=None, kw_only=True)


@dataclass(frozen=True)
class IvasMcOptions:
    """IVAS MC (Multi-Channel) options.

    Attributes:
        mc_config: Loudspeaker configuration name.
            Supported: "5_1", "7_1", "5_1_2", "5_1_4", "7_1_4".
    """

    mc_config: str = field(default="5_1", kw_only=True)


@dataclass(frozen=True)
class IvasDecodeOutputOptions:
    """IVAS decoder output configuration.

    Attributes:
        output_config: Output audio format from decoder.
            Supported: MONO, STEREO, 5_1, 7_1, 5_1_2, 5_1_4, 7_1_4,
            FOA, HOA2, HOA3, BINAURAL, BINAURAL_ROOM_IR, BINAURAL_ROOM_REVERB,
            BINAURAL_SPLIT_CODED, BINAURAL_SPLIT_PCM, EXT.
            Can also be a path to a custom loudspeaker layout file.
    """

    output_config: str = field(default="MONO", kw_only=True)


@dataclass(frozen=True)
class IvasRenderingOptions:
    """IVAS binaural rendering options.

    Attributes:
        hrtf_file: Path to HRTF filter file (.bin).
        head_tracking_file: Path to head rotation trajectory file (.csv).
        tracking_type: Head orientation tracking type.
            One of: "none", "ref", "avg", "ref_vec", "ref_vec_lev".
        render_config_file: Path to renderer configuration file.
        room_size: Room size for reverb rendering: "S", "M", or "L".
    """

    hrtf_file: str | None = field(default=None, kw_only=True)
    head_tracking_file: str | None = field(default=None, kw_only=True)
    tracking_type: str | None = field(default=None, kw_only=True)
    render_config_file: str | None = field(default=None, kw_only=True)
    room_size: str | None = field(default=None, kw_only=True)


@dataclass(frozen=True)
class IVASEncodeOptions(
    BitrateOptions,
    SampleRateOptions,
    IvasAudioFormatOptions,
    IvasIsmOptions,
    IvasSbaOptions,
    IvasMasaOptions,
    IvasMcOptions,
    DtxOptions,
    BitstreamFormatOptions,
):
    """IVAS encode options — all audio formats supported.

    The ``audio_format`` field selects the encoding mode.
    Only the options relevant to the selected format are used;
    others are ignored.
    """


@dataclass(frozen=True)
class IVASDecodeOptions(
    SampleRateOptions,
    IvasDecodeOutputOptions,
    IvasRenderingOptions,
    BitstreamFormatOptions,
    DelayCompensationOptions,
):
    """IVAS decode options — output format, rendering, and bitstream config."""


# ── IVAS utility options ─────────────────────────────────────────────────


@dataclass(frozen=True)
class IvasRenderOptions:
    """Options for IVAS_rend (standalone renderer).

    The renderer converts between IVAS audio formats without
    encoding/decoding. For example, rendering 5.1 to binaural,
    or Ambisonics to stereo.

    Attributes:
        input_format: Input audio format (e.g. "5_1", "HOA3", "STEREO").
            Use "META" for scene description files.
        output_format: Output audio format. Can also be a path to a
            custom loudspeaker layout file.
        metadata_files: Metadata files for ISM/MASA/OMASA/OSBA/
            BINAURAL_SPLIT_PCM inputs (one per object).
        sample_rate_khz: Input sample rate in kHz. Required only for
            raw PCM inputs. One of 16, 32, 48.
        frame_size_ms: Render frame size in ms (5, 10, or 20). Default 20.
        hrtf_file: Custom HRTF file for binaural rendering.
        head_tracking_file: Head rotation trajectory file.
        tracking_type: Head orientation tracking type.
        render_config_file: Binaural renderer configuration file.
        room_size: Room size for reverb: "S", "M", or "L".
        non_diegetic_pan: Panning mono non-diegetic sound to stereo
            (-90 to 90, or "left"/"right"/"center").
        external_orientation_file: External orientation trajectory file.
        directivity_pattern_ids: Directivity pattern IDs (up to 4).
        acoustic_env_id: Acoustic environment ID or file.
        lfe_position: Output LFE position as [gain, azimuth, elevation].
        lfe_panning_matrix_file: LFE panning matrix CSV file.
        metadata_sync_delay_ms: Metadata sync delay in ms.
        input_gain: Linear input gain (not dB).
        no_delay_compensation: Turn off delay compensation.
        complexity_level: Complexity level (1, 2, or 3).
    """

    input_format: str = field(default="5_1", kw_only=True)
    output_format: str = field(default="BINAURAL", kw_only=True)
    metadata_files: list[str] | None = field(default=None, kw_only=True)
    sample_rate_khz: int | None = field(default=None, kw_only=True)
    frame_size_ms: int = field(default=20, kw_only=True)
    hrtf_file: str | None = field(default=None, kw_only=True)
    head_tracking_file: str | None = field(default=None, kw_only=True)
    tracking_type: str | None = field(default=None, kw_only=True)
    render_config_file: str | None = field(default=None, kw_only=True)
    room_size: str | None = field(default=None, kw_only=True)
    non_diegetic_pan: str | float | None = field(default=None, kw_only=True)
    external_orientation_file: str | None = field(default=None, kw_only=True)
    directivity_pattern_ids: list[int] | None = field(default=None, kw_only=True)
    acoustic_env_id: str | int | None = field(default=None, kw_only=True)
    lfe_position: str | None = field(default=None, kw_only=True)
    lfe_panning_matrix_file: str | None = field(default=None, kw_only=True)
    metadata_sync_delay_ms: float = field(default=0.0, kw_only=True)
    input_gain: float | None = field(default=None, kw_only=True)
    no_delay_compensation: bool = field(default=False, kw_only=True)
    complexity_level: int = field(default=3, kw_only=True)


@dataclass(frozen=True)
class IvasIsarRenderOptions:
    """Options for ISAR_post_rend (ISAR post renderer).

    Converts split binaural (coded or PCM) to full binaural output.

    Attributes:
        input_format: Input format — BINAURAL_SPLIT_CODED or BINAURAL_SPLIT_PCM.
        metadata_file: Coded metadata file (required for BINAURAL_SPLIT_PCM).
        sample_rate_khz: Input sample rate in kHz (48).
        bfi_file: BFI (Bad Frame Indicator) file.
    """

    input_format: str = field(default="BINAURAL_SPLIT_PCM", kw_only=True)
    metadata_file: str | None = field(default=None, kw_only=True)
    sample_rate_khz: int = field(default=48, kw_only=True)
    bfi_file: str | None = field(default=None, kw_only=True)


@dataclass(frozen=True)
class IvasAmbiConvertOptions:
    """Options for ambi_converter (Ambisonics format conversion).

    Converts between Ambisonics conventions:
    0=ACN-SN3D, 1=ACN-N3D, 2=FuMa-MaxN, 3=FuMa-FuMa,
    4=SID-SN3D, 5=SID-N3D.

    Either input or output must be ACN-SN3D (convention 0).

    Attributes:
        input_convention: Input Ambisonics convention (0–5).
        output_convention: Output Ambisonics convention (0–5).
    """

    input_convention: int = field(default=0, kw_only=True)
    output_convention: int = field(default=1, kw_only=True)


@dataclass(frozen=True)
class IMBEFecOptions:
    """IMBE FEC (forward error correction) option.

    Attributes:
        fec: Enable FEC encoding/decoding. When True (default), frames are
            18 bytes with Hamming (16,11) protection. When False, raw 11-byte
            frames without error correction.
    """

    fec: bool = field(default=True, kw_only=True)


@dataclass(frozen=True)
class G719EncodeOptions(BitrateOptions, SampleRateOptions):
    """G.719 encode options — bitrate and optional sample rate.

    Bitrates: 32, 48, 64 kbps. Sample rates: 16, 32, 48 kHz.
    """


@dataclass(frozen=True)
class G719DecodeOptions(SampleRateOptions):
    """G.719 decode options — optional sample rate."""


@dataclass(frozen=True)
class G718EncodeOptions(BitrateOptions, SampleRateOptions):
    """G.718 encode options — bitrate and sample rate.

    Bitrates: 8, 12, 16, 24, 32, 36, 40, 48 kbps.
    Sample rates: 8000, 16000, 32000 Hz.
    """


@dataclass(frozen=True)
class G718DecodeOptions(SampleRateOptions):
    """G.718 decode options — optional sample rate."""


@dataclass(frozen=True)
class IMBEEncodeOptions(IMBEFecOptions):
    """IMBE encode options — FEC toggle.

    IMBE operates at a fixed 7.2 kbps with 8 kHz mono input.
    The only configurable parameter is FEC on/off.

    Attributes:
        bitrate: Accepted for API compatibility but ignored (always 7.2 kbps).
    """

    bitrate: float | None = field(default=None, kw_only=True)


@dataclass(frozen=True)
class IMBEDecodeOptions(IMBEFecOptions):
    """IMBE decode options — FEC toggle.

    Attributes:
        bitrate: Accepted for API compatibility but ignored (always 7.2 kbps).
    """

    bitrate: float | None = field(default=None, kw_only=True)
