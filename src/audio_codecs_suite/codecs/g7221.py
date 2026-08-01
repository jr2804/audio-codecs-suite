"""G.722.1 codec wrapper using the ITU-T fixed-point reference implementation.

Wraps the G.722.1 encoder/decoder CLI executables from the ITU-T
software package (05/2005 Release 2.1, fixed-point, including Annex C).

G.722.1 is a low-complexity transform codec (MDCT/MLT) operating at
16 kHz (7 kHz mode) or 32 kHz (14 kHz Annex C mode).

CLI usage:
    encoder: g7221_encoder 0 <input.pcm> <output.pak> <bitrate> <bandwidth>
    decoder: g7221_decoder 0 <input.pak> <output.pcm> <bitrate> <bandwidth>

Bitrate is in bps (24000, 32000, 48000), bandwidth in Hz (7000, 14000).
Format 0 = packed bitstream.

Because the G.722.1 bitstream does not contain codec parameters,
a sidecar JSON file (.g7221.json) is written during encoding to
preserve bitrate and bandwidth for the decode step.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import ClassVar, override

import soundfile as sf

from audio_codecs_suite.core.codec import ChannelRange, FormatMode
from audio_codecs_suite.core.options import G7221DecodeOptions, G7221EncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.subprocess_codec import SubprocessCodec
from audio_codecs_suite.exceptions import CodecError


@registry.register
class G7221Codec(SubprocessCodec):
    """G.722.1 codec wrapper — 7 kHz and 14 kHz (Annex C) modes.

    The 7 kHz mode (main body) operates at 16 kHz sample rate
    with 24 and 32 kbps bitrates. The 14 kHz mode (Annex C)
    operates at 32 kHz sample rate with 24, 32, and 48 kbps bitrates.
    """

    name: ClassVar[str] = "g7221"
    supported_bitrates: ClassVar[tuple[float, ...]] = (24.0, 32.0, 48.0)
    supported_sample_rates: ClassVar[tuple[int, ...]] = (16000, 32000)
    default_bitrate: ClassVar[float | None] = 32.0
    EncodeOptions = G7221EncodeOptions
    DecodeOptions = G7221DecodeOptions

    encoder_bin: ClassVar[str] = "g7221_encoder"
    decoder_bin: ClassVar[str] = "g7221_decoder"
    default_extension: ClassVar[str] = ".g7221"

    channels: ClassVar[ChannelRange] = ChannelRange(1, 1)
    format_modes: ClassVar[tuple[FormatMode, ...]] = (
        FormatMode(
            "7khz",
            "7 kHz Wideband (main body)",
            channels=ChannelRange(1, 1),
            bitrates=(24.0, 32.0),
        ),
        FormatMode(
            "14khz",
            "14 kHz Super-Wideband (Annex C)",
            channels=ChannelRange(1, 1),
            bitrates=(24.0, 32.0, 48.0),
        ),
    )

    @override
    def validate_options(self, opts: G7221EncodeOptions) -> None:
        """Validate bitrate against the selected bandwidth mode.

        G.722.1 7 kHz mode (bandwidth=7000) supports 24 and 32 kbps.
        G.722.1 14 kHz Annex C mode (bandwidth=14000) supports 24, 32, and 48 kbps.
        """
        bw_mode = "14khz" if opts.bandwidth == 14000 else "7khz"
        mode = next((m for m in self.format_modes if m.name == bw_mode), None)
        if mode is not None and mode.bitrates is not None and opts.bitrate not in mode.bitrates:
            msg = f"Bitrate {opts.bitrate} kbps not valid for G.722.1 {bw_mode} mode (bandwidth={opts.bandwidth} Hz). Valid: {mode.bitrates}"
            raise CodecError(msg)

    @override
    def encode_args(
        self,
        opts: G7221EncodeOptions,
        raw_input: Path,
        output: Path,
    ) -> list[str]:
        """Build G.722.1 encode command."""
        self.validate_options(opts)
        bitrate_bps = int(opts.bitrate * 1000)
        return [
            str(self._encoder_file()),
            "0",  # packed format
            str(raw_input),
            str(output),
            str(bitrate_bps),
            str(opts.bandwidth),
        ]

    @override
    def decode_args(
        self,
        encoded: Path,
        raw_output: Path,
        *,
        opts: G7221DecodeOptions | None = None,
    ) -> list[str]:
        """Build G.722.1 decode command.

        Reads bitrate and bandwidth from sidecar metadata written
        during encoding, since the G.722.1 bitstream format does
        not embed these parameters.
        """
        meta = _read_sidecar(encoded)
        bitrate_kbps = meta.get("bitrate_kbps", 32.0)
        bandwidth = meta.get("bandwidth", 7000)

        # Override from explicit decode opts if provided
        if opts is not None:
            if hasattr(opts, "bitrate") and opts.bitrate != 32.0:
                bitrate_kbps = opts.bitrate
            if hasattr(opts, "bandwidth") and opts.bandwidth != 7000:
                bandwidth = opts.bandwidth

        return [
            str(self._decoder_file()),
            "0",  # packed format
            str(encoded),
            str(raw_output),
            str(int(float(bitrate_kbps) * 1000)),
            str(bandwidth),
        ]

    @override
    def decode(
        self,
        encoded_file: Path,
        output_file: Path | None = None,
        *,
        opts: G7221DecodeOptions | None = None,
    ) -> Path:
        """Decode with sample rate determined from sidecar metadata."""
        meta = _read_sidecar(encoded_file)
        bandwidth = meta.get("bandwidth", 7000)

        result = super().decode(encoded_file, output_file, opts=opts)  # type: ignore[arg-type]

        # Rewrite the WAV with correct sample rate if Annex C
        if bandwidth == 14000 and result.is_file():
            samples, _ = sf.read(str(result), dtype="int16")
            sf.write(str(result), samples, 32000, subtype="PCM_16")

        return result

    @override
    def encode(
        self,
        input_file: Path,
        opts: G7221EncodeOptions,
        output_file: Path | None = None,
    ) -> Path:
        """Encode and write sidecar metadata.

        Input is automatically resampled to the target sample rate
        (16 kHz for 7 kHz mode, 32 kHz for Annex C) by the base class.
        A warning is logged if resampling is applied.
        """
        result = super().encode(input_file, opts, output_file)  # type: ignore[arg-type]
        _write_sidecar(result, opts.bitrate, opts.bandwidth)
        return result

    @staticmethod
    def sample_rate_for_opts(opts: G7221EncodeOptions) -> int:
        """Return sample rate based on bandwidth mode."""
        if opts.bandwidth == 14000:
            return 32000
        return 16000

    @override
    def _get_target_sr(self, opts: G7221EncodeOptions) -> int:  # type: ignore[override]
        """Return target sample rate based on bandwidth mode.

        G.722.1 has two modes with different native sample rates:
        - bandwidth=7000 (7 kHz WB) → 16 kHz
        - bandwidth=14000 (14 kHz Annex C) → 32 kHz
        """
        if opts.bandwidth == 14000:
            return 32000
        return 16000

    @override
    def _decode_sample_rate(self, opts: G7221DecodeOptions) -> int:  # type: ignore[override]
        """Return decode sample rate — always 16kHz (overridden per-call in decode via sidecar)."""
        return 16000


def _write_sidecar(encoded: Path, bitrate_kbps: float, bandwidth: int) -> None:
    """Write encode metadata sidecar for decode-time recovery."""
    data = {"bitrate_kbps": bitrate_kbps, "bandwidth": bandwidth}
    _sidecar_file(encoded).write_text(json.dumps(data))


def _read_sidecar(encoded: Path) -> dict:
    """Read encode metadata sidecar."""
    sc = _sidecar_file(encoded)
    if sc.is_file():
        return json.loads(sc.read_text())
    return {}


def _sidecar_file(encoded: Path) -> Path:
    """Return the sidecar metadata path for an encoded file."""
    return encoded.with_suffix(encoded.suffix + ".json")
