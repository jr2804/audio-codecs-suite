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
    format_modes: ClassVar[tuple[FormatMode, ...]] = (
        FormatMode("nb", "Narrowband (NB)"),
        FormatMode("wb", "Wideband (WB)"),
        FormatMode("swb", "Super Wideband (SWB)"),
        FormatMode("fb", "Fullband (FB)"),
        FormatMode("amr_wb_io", "AMR-WB IO"),
    )

    encoder_bin: ClassVar[str] = "EVS_cod"
    decoder_bin: ClassVar[str] = "EVS_dec"
    default_extension: ClassVar[str] = ".evs"

    @override
    def encode_args(
        self,
        opts: EVSEncodeOptions,
        raw_input: Path,
        output: Path,
    ) -> list[str]:
        """Build EVS encode command with DTX/bandwidth/VoIP options."""
        bps = _KBPS_TO_BPS[opts.bitrate]
        khz = _SR_TO_KHZ.get(opts.sample_rate or self.sample_rate, 16)

        cmd = [str(self._encoder_path())]

        # Options (must come before positional args)
        if opts.dtx:
            cmd.append("-dtx")
            if opts.dtx_sid_interval is not None:
                cmd.append(str(opts.dtx_sid_interval))

        if opts.max_bandwidth is not None:
            bw = opts.max_bandwidth.upper()
            if bw not in _VALID_MAX_BANDWIDTHS:
                msg = f"Invalid max_bandwidth '{bw}'. Must be one of {sorted(_VALID_MAX_BANDWIDTHS)}"
                raise ValueError(msg)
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

        cmd = [str(self._decoder_path())]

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
