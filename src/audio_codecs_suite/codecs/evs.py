"""EVS codec wrapper using the 3GPP TS 26.443 reference implementation.

The 3GPP EVS floating-point encoder (EVS_cod) and decoder (EVS_dec) are
subprocess-wrapped.  EVS is the most feature-rich codec in the suite,
supporting DTX, bandwidth limiting, VoIP mode, and multiple bitstream
formats.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.codec import ChannelRange, FormatMode
from audio_codecs_suite.core.options import EVSDecodeOptions, EVSEncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.subprocess_codec import SubprocessCodec
from audio_codecs_suite.exceptions import CodecError

# Sample rate → kHz flag for EVS CLI
_SR_TO_KHZ: dict[int, int] = {
    8000: 8,
    16000: 16,
    32000: 32,
    48000: 48,
}

# Bitrate in kbps → bps for EVS encoder CLI
_KBPS_TO_BPS: dict[float, int] = {
    # Native EVS bitrates
    5.9: 5900,
    7.2: 7200,
    8.0: 8000,
    9.6: 9600,
    13.2: 13200,
    16.4: 16400,
    24.4: 24400,
    32.0: 32000,
    48.0: 48000,
    64.0: 64000,
    96.0: 96000,
    128.0: 128000,
    # AMR-WB IO bitrates
    6.6: 6600,
    8.85: 8850,
    12.65: 12650,
    14.25: 14250,
    15.85: 15850,
    18.25: 18250,
    19.85: 19850,
    23.05: 23050,
    23.85: 23850,
}

_VALID_MAX_BANDWIDTHS = frozenset({"NB", "WB", "SWB", "FB"})

# Bandwidth implied by sample rate (3GPP TS 26.442 Table 5.1).
# EVS auto-selects the widest bandwidth the sample rate can carry.
_SR_TO_BANDWIDTH: dict[int, str] = {
    8000: "NB",
    16000: "WB",
    32000: "SWB",
    48000: "FB",
}

# Bandwidth ranking — higher index = wider band.
_BW_ORDER: dict[str, int] = {"NB": 0, "WB": 1, "SWB": 2, "FB": 3}


@registry.register
class EVSCodec(SubprocessCodec):
    """EVS codec wrapper using 3GPP TS 26.443 reference implementation.

    Supports native EVS bitrates (5.9–128 kbps) and AMR-WB IO mode bitrates
    at 8, 16, 32, or 48 kHz.  Encode options include DTX, bandwidth limiting,
    and VoIP mode.
    """

    name: ClassVar[str] = "evs"
    default_bitrate: ClassVar[float] = 24.4
    supported_bitrates: ClassVar[tuple[float, ...]] = (
        # Native EVS
        5.9,
        7.2,
        8.0,
        9.6,
        13.2,
        16.4,
        24.4,
        32.0,
        48.0,
        64.0,
        96.0,
        128.0,
        # AMR-WB IO
        6.6,
        8.85,
        12.65,
        14.25,
        15.85,
        18.25,
        19.85,
        23.05,
        23.85,
    )
    supported_sample_rates: ClassVar[tuple[int, ...]] = (8000, 16000, 32000, 48000)
    EncodeOptions = EVSEncodeOptions
    DecodeOptions = EVSDecodeOptions

    channels: ClassVar[ChannelRange] = ChannelRange(1, 1)
    # EVS bandwidth → sample rate is fixed by the spec:
    #   NB=8kHz, WB=16kHz, SWB=32kHz, FB=48kHz.
    # Bitrate availability expands with bandwidth.  AMR-WB IO rates
    # (6.6–23.85) are valid in NB and WB only (source: 3GPP TS 26.443).
    _AMR_WB_IO_BITRATES: ClassVar[tuple[float, ...]] = (
        6.6,
        8.85,
        12.65,
        14.25,
        15.85,
        18.25,
        19.85,
        23.05,
        23.85,
    )
    format_modes: ClassVar[tuple[FormatMode, ...]] = (
        FormatMode(
            "nb",
            "Narrowband (NB)",
            bitrates=(5.9, 7.2, 8.0, 9.6, 13.2, 16.4, 24.4, *_AMR_WB_IO_BITRATES),
        ),
        FormatMode(
            "wb",
            "Wideband (WB)",
            bitrates=(5.9, 7.2, 8.0, 9.6, 13.2, 16.4, 24.4, *_AMR_WB_IO_BITRATES),
        ),
        FormatMode(
            "swb",
            "Super Wideband (SWB)",
            bitrates=(5.9, 7.2, 8.0, 9.6, 13.2, 16.4, 24.4, 32.0, 48.0),
        ),
        FormatMode(
            "fb",
            "Fullband (FB)",
            bitrates=(5.9, 7.2, 8.0, 9.6, 13.2, 16.4, 24.4, 32.0, 48.0, 64.0, 96.0, 128.0),
        ),
        FormatMode(
            "amr_wb_io",
            "AMR-WB IO",
            bitrates=_AMR_WB_IO_BITRATES,
        ),
    )

    encoder_bin: ClassVar[str] = "EVS_cod"
    decoder_bin: ClassVar[str] = "EVS_dec"
    default_extension: ClassVar[str] = ".evs"

    def validate_options(self, opts: EVSEncodeOptions) -> None:
        """Validate bitrate/bandwidth/sample-rate consistency for EVS.

        EVS bandwidth is bounded by sample rate (NB=8, WB=16, SWB=32, FB=48 kHz).
        The effective bandwidth is ``min(max_bandwidth, sample_rate_bandwidth)``.
        The bitrate must be valid for that effective bandwidth.
        Bitrate 5.9 kbps requires DTX mode.
        """
        sr = opts.sample_rate or self.sample_rate
        sr_bw = _SR_TO_BANDWIDTH.get(sr)
        if sr_bw is None:
            return  # let validate_sample_rate handle unknown rates

        if opts.max_bandwidth is not None:
            req_bw = opts.max_bandwidth.upper()
            if req_bw not in _VALID_MAX_BANDWIDTHS:
                msg = f"Invalid max_bandwidth '{req_bw}'. Must be one of {sorted(_VALID_MAX_BANDWIDTHS)}"
                raise ValueError(msg)
            # max_bandwidth cannot exceed what the sample rate can carry.
            if _BW_ORDER[req_bw] > _BW_ORDER[sr_bw]:
                msg = f"max_bandwidth {req_bw} exceeds bandwidth {sr_bw} implied by sample rate {sr} Hz"
                raise CodecError(msg)
            effective_bw = req_bw
        else:
            effective_bw = sr_bw

        # Find the FormatMode for the effective bandwidth and check bitrate.
        mode = next((m for m in self.format_modes if m.name == effective_bw.lower()), None)
        if mode is not None and mode.bitrates is not None and opts.bitrate not in mode.bitrates:
            msg = f"Bitrate {opts.bitrate} kbps not valid for {effective_bw} bandwidth ({sr} Hz). Valid: {mode.bitrates}"
            raise CodecError(msg)

        # 5.9 kbps is a DTX-only source-coding rate.
        if opts.bitrate == 5.9 and not opts.dtx:
            msg = "EVS 5.9 kbps requires DTX mode (set opts.dtx=True)"
            raise CodecError(msg)

    @override
    def encode_args(
        self,
        opts: EVSEncodeOptions,
        raw_input: Path,
        output: Path,
    ) -> list[str]:
        """Build EVS encode command with DTX/bandwidth/VoIP options."""
        self.validate_options(opts)
        bps = _KBPS_TO_BPS[opts.bitrate]
        khz = _SR_TO_KHZ.get(opts.sample_rate or self.sample_rate, 16)

        cmd = [str(self._encoder_file())]

        # Options (must come before positional args)
        if opts.dtx:
            cmd.append("-dtx")
            if opts.dtx_sid_interval is not None:
                cmd.append(str(opts.dtx_sid_interval))

        if opts.max_bandwidth is not None:
            bw = opts.max_bandwidth.upper()
            cmd.extend(["-max_band", bw])

        if opts.voip_mode:
            cmd.append("-VOIP")

        # Positional args: R Fs input_file bitstream_file
        cmd.extend(
            [
                str(bps),
                str(khz),
                str(raw_input),
                str(output),
            ]
        )

        return cmd

    @override
    def decode_args(
        self,
        encoded: Path,
        raw_output: Path,
        *,
        opts: EVSDecodeOptions | None = None,
    ) -> list[str]:
        """Build EVS decode command with bitstream format options."""
        opts = opts or EVSDecodeOptions()
        khz = _SR_TO_KHZ.get(opts.sample_rate or self.sample_rate, 16)

        cmd = [str(self._decoder_file())]

        # Options (must come before positional args)
        if opts.bitstream_format == "mime":
            cmd.append("-mime")

        if not opts.delay_compensation:
            cmd.append("-no_delay_cmp")

        # Positional args: Fs bitstream_file output_file
        cmd.extend(
            [
                str(khz),
                str(encoded),
                str(raw_output),
            ]
        )

        return cmd
