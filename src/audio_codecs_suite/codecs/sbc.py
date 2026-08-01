"""SBC codec wrapper using Google's libsbc reference implementation.

SBC (Bluetooth Sub-band Codec) is defined by the Bluetooth SIG. The reference
implementation from google/libsbc provides the encoder (esbc) and decoder (dsbc).

Two variants are supported:
- **SBC**: standard Bluetooth audio codec, stereo/mono, 8–48 kHz
- **mSBC**: modified SBC for Hands-Free Profile (HFP) speech, 16 kHz mono, fixed ~16 kbps

The encoder reads WAV and outputs .sbc files. The decoder reads .sbc and outputs WAV.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.codec import ChannelRange, CodecProtocol, FormatMode
from audio_codecs_suite.core.options import SBCDecodeOptions, SBCEncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.runners import run_codec_command
from audio_codecs_suite.exceptions import AudioFormatError, CodecError, CodecNotInstalledError
from audio_codecs_suite.setup.platform import exe_name


@registry.register
class SBCCodec(CodecProtocol):
    """SBC / mSBC codec wrapper using google/libsbc reference implementation.

    SBC is the standard Bluetooth audio codec. mSBC is a speech variant used
    in Bluetooth HFP (Hands-Free Profile). Both share the same encoder/decoder
    binaries with different parameters.

    Standard SBC: stereo, 44.1/48 kHz, ~64-345 kbps
    mSBC: mono, 16 kHz, ~16 kbps (fixed parameters per HFP spec)

    The encoder reads WAV and outputs .sbc files.
    The decoder reads .sbc files and outputs WAV.
    """

    name: ClassVar[str] = "sbc"
    default_extension: ClassVar[str] = ".sbc"
    # Standard SBC bitrates (approximate, depends on sample rate and channels)
    # These map to bitpool values. Common BT default bitpools give ~128-256 kbps.
    default_bitrate: ClassVar[float] = 128.0
    supported_bitrates: ClassVar[tuple[float, ...]] = (
        64.0,  # low quality mono
        128.0,  # typical mono
        229.0,  # typical stereo (A2DP SBC MP2)
        256.0,  # typical stereo (A2DP SBC HQ)
        328.0,  # high quality stereo (A2DP SBC)
        345.0,  # maximum SBC
    )
    # Standard SBC: 8/16/32/44.1/48 kHz. mSBC: 16 kHz.
    supported_sample_rates: ClassVar[tuple[int, ...]] = (16000, 32000, 44100, 48000)
    EncodeOptions = SBCEncodeOptions
    DecodeOptions = SBCDecodeOptions

    channels: ClassVar[ChannelRange] = ChannelRange(1, 2)
    format_modes: ClassVar[tuple[FormatMode, ...]] = (
        FormatMode("sbc", "SBC (Standard)", channels=ChannelRange(1, 2), bitrates=supported_bitrates),
        FormatMode("msbc", "mSBC (HFP Speech)", channels=ChannelRange(1, 1)),
    )

    def __init__(self, config: CodecConfig | None = None) -> None:
        super().__init__(config)
        self._bin_dir = self._config.cache_dir / self.name / "bin"

    def validate_options(self, opts: SBCEncodeOptions) -> None:
        """Validate SBC encode options for consistency.

        SBC bitrate validity depends on sample rate and channel count because
        bitrate is realized through a bitpool value (range 2–250 per A2DP).
        The ``_bitrate_to_bitpool`` map encodes tuned (bitrate, sr, ch) triples;
        using a bitrate at a different (sr, ch) may produce invalid output.
        """
        if opts.msbc:
            return  # mSBC has fixed parameters

        sr = opts.sample_rate or self.supported_sample_rates[0]
        # 345 kbps maps to bitpool 128, which is only valid at 48 kHz / 2 ch.
        # At lower sample rates the encoder produces empty output.
        if opts.bitrate == 345.0 and sr < 48000:
            msg = f"SBC bitrate {opts.bitrate} kbps (bitpool 128) requires sample rate 48000 Hz (got {sr} Hz)"
            raise CodecError(msg)

    @override
    def encode(
        self,
        input_file: Path,
        opts: SBCEncodeOptions,
        output_file: Path | None = None,
    ) -> Path:
        """Encode a WAV file to SBC bitstream (WAV in, .sbc out).

        Use ``opts.msbc=True`` for mSBC (HFP speech) mode.
        Without that flag, standard SBC parameters are used.
        """
        if not self._encoder_file().is_file():
            raise CodecNotInstalledError(self.name)

        if not input_file.is_file():
            raise AudioFormatError(str(input_file), "Input file not found")

        self.validate_options(opts)

        if output_file is None:
            output_file = self._config.temp_dir / f"{input_file.stem}.sbc"
        output_file.parent.mkdir(parents=True, exist_ok=True)

        cmd = [str(self._encoder_file()), str(input_file), str(output_file)]

        if opts.msbc:
            # mSBC HFP mode: patched esbc -m flag sets all fixed parameters
            # automatically (16 kHz mono, 15 blocks, 8 subbands, bitpool 26).
            # Bitrate option is ignored in mSBC mode; the HFP spec fixes ~16 kbps.
            cmd.append("-m")
        else:
            self.validate_bitrate(opts.bitrate)
            bitpool = _bitrate_to_bitpool(opts.bitrate)
            cmd.extend(["-b", str(bitpool)])

        run_codec_command(cmd, operation="encoding", codec_name=self.name)

        if not output_file.is_file():
            msg = f"{self.name} encoding produced no output"
            raise CodecError(msg)

        return output_file

    @override
    def decode(
        self,
        encoded_file: Path,
        output_file: Path | None = None,
        *,
        opts: SBCDecodeOptions | None = None,
    ) -> Path:
        """Decode an SBC bitstream back to WAV (bitstream in, WAV out)."""
        if not self._decoder_file().is_file():
            raise CodecNotInstalledError(self.name)

        if not encoded_file.is_file():
            raise AudioFormatError(str(encoded_file), "Encoded file not found")

        opts = opts or SBCDecodeOptions()

        if output_file is None:
            output_file = self._config.temp_dir / f"{encoded_file.stem}_decoded.wav"
        output_file.parent.mkdir(parents=True, exist_ok=True)

        cmd = [str(self._decoder_file()), str(encoded_file), str(output_file)]

        run_codec_command(cmd, operation="decoding", codec_name=self.name)

        if not output_file.is_file():
            msg = f"{self.name} decoding produced no output"
            raise CodecError(msg)

        return output_file

    @override
    def _encoder_file(self) -> Path:
        return self._bin_dir / exe_name("esbc")

    @override
    def _decoder_file(self) -> Path:
        return self._bin_dir / exe_name("dsbc")


def _bitrate_to_bitpool(bitrate_kbps: float) -> int:
    """Approximate bitrate → SBC bitpool value.

    SBC bitrate ≈ sample_rate × channels × bitpool / subbands + frame_overhead
    For typical standard SBC (44.1 kHz, 2 ch, 8 subbands, 16 blocks):
      bitrate = 44100 * 2 * bitpool / 8 + overhead
      → bitpool ≈ (bitrate - overhead) * 8 / (sample_rate * channels)
    """
    # These are tuned approximations for common BT sample rates
    BITPOOL_MAP: dict[float, tuple[int, int, int]] = {
        # (bitpool, sample_rate, channels)
        64.0: (26, 16000, 1),
        128.0: (50, 32000, 1),
        229.0: (53, 44100, 2),
        256.0: (53, 44100, 2),
        328.0: (119, 44100, 2),
        345.0: (128, 48000, 2),
    }
    if bitrate_kbps not in BITPOOL_MAP:
        return int(bitrate_kbps * 0.4)  # rough fallback
    return BITPOOL_MAP[bitrate_kbps][0]
