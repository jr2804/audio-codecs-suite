"""G.718 codec wrapper using the ITU-T fixed-point reference implementation.

Wraps the G.718 encoder/decoder CLI executables from the ITU-T
software package (V1.6 Part 3 — SWB Annex B, which is a superset
supporting NB 8 kHz, WB 16 kHz, and SWB 32 kHz modes).

G.718 is a variable bitrate codec for narrowband, wideband,
and super-wideband speech and audio.

CLI usage::

    encoder: vbr_enc -quiet [-maxBR <rate>] <sr_khz> <input.raw> <output.bs>
    decoder: vbr_dec -quiet <sr_khz> <input.bs> <output.raw>

sr_khz is sample rate in kHz (8, 16, or 32).
Input/output is raw PCM 16-bit LE, G.192 bitstream format.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.codec import ChannelRange, FormatMode
from audio_codecs_suite.core.options import G718DecodeOptions, G718EncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.subprocess_codec import SubprocessCodec


@registry.register
class G718Codec(SubprocessCodec):
    """G.718 codec wrapper — NB/WB/SWB variable bitrate.

    Mono, supports 8/16/32 kHz sample rates.
    Bitrates: 8, 12, 16, 24, 32, 36, 40, 48 kbps.
    Uses raw PCM 16-bit LE for CLI I/O.
    """

    name: ClassVar[str] = "g718"
    supported_bitrates: ClassVar[tuple[float, ...]] = (
        8.0,
        12.0,
        16.0,
        24.0,
        32.0,
        36.0,
        40.0,
        48.0,
    )
    supported_sample_rates: ClassVar[tuple[int, ...]] = (8000, 16000, 32000)
    default_bitrate: ClassVar[float | None] = 32.0
    EncodeOptions = G718EncodeOptions
    DecodeOptions = G718DecodeOptions

    encoder_bin: ClassVar[str] = "vbr_enc"
    decoder_bin: ClassVar[str] = "vbr_dec"
    default_extension: ClassVar[str] = ".g718"

    channels: ClassVar[ChannelRange] = ChannelRange(1, 1)
    format_modes: ClassVar[tuple[FormatMode, ...]] = (
        FormatMode(
            "nb",
            "Narrowband (8 kHz)",
            channels=ChannelRange(1, 1),
            bitrates=(8.0, 12.0, 16.0, 24.0, 32.0),
        ),
        FormatMode(
            "wb",
            "Wideband (16 kHz)",
            channels=ChannelRange(1, 1),
            bitrates=(8.0, 12.0, 16.0, 24.0, 32.0),
        ),
        FormatMode(
            "swb",
            "Super-Wideband (32 kHz, Annex B)",
            channels=ChannelRange(1, 1),
            bitrates=(8.0, 12.0, 16.0, 24.0, 32.0, 36.0, 40.0, 48.0),
        ),
    )

    @override
    def encode_args(
        self,
        opts: G718EncodeOptions,
        raw_input: Path,
        output: Path,
    ) -> list[str]:
        """Build G.718 encode command."""
        target_sr = self._get_target_sr(opts)
        sr_khz = target_sr // 1000
        cmd = [
            str(self._encoder_file()),
            "-quiet",
            "-maxBR",
            str(int(opts.bitrate * 1000)),
            str(sr_khz),
            str(raw_input),
            str(output),
        ]
        return cmd

    @override
    def decode_args(
        self,
        encoded: Path,
        raw_output: Path,
        *,
        opts: G718DecodeOptions | None = None,
    ) -> list[str]:
        """Build G.718 decode command."""
        sr_khz = self.sample_rate // 1000
        if opts is not None and opts.sample_rate is not None:
            sr_khz = opts.sample_rate // 1000
        return [
            str(self._decoder_file()),
            "-quiet",
            str(sr_khz),
            str(encoded),
            str(raw_output),
        ]

    @override
    def _decode_sample_rate(self, opts: G718DecodeOptions) -> int:  # type: ignore[override]
        """Return decode sample rate from opts or default."""
        if opts.sample_rate is not None:
            return opts.sample_rate
        return self.sample_rate
