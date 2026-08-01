"""LC3plus codec wrapper using the ETSI TS 103 634 reference implementation.

The LC3plus reference implementation provides a single ``LC3plus`` executable
with encode (``-E``) and decode (``-D``) modes.  Unlike other codecs in the
suite, LC3plus reads and writes WAV files directly — no raw PCM conversion
needed.  Encode/decode are therefore fully overridden.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.codec import ChannelRange, CodecProtocol
from audio_codecs_suite.core.options import LC3PlusDecodeOptions, LC3PlusEncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.runners import run_codec_command
from audio_codecs_suite.exceptions import (
    AudioFormatError,
    CodecError,
    CodecNotInstalledError,
)
from audio_codecs_suite.setup.platform import exe_name


@registry.register
class LC3PlusCodec(CodecProtocol):
    """LC3plus codec wrapper using ETSI TS 103 634 reference implementation.

    Supports bitrates from 16 to 128 kbps at multiple sample rates.
    Handles WAV I/O natively — overrides encode/decode from CodecProtocol.
    """

    name: ClassVar[str] = "lc3plus"
    default_bitrate: ClassVar[float] = 64.0
    supported_bitrates: ClassVar[tuple[float, ...]] = (
        16.0,
        24.0,
        32.0,
        48.0,
        64.0,
        96.0,
        128.0,
    )
    supported_sample_rates: ClassVar[tuple[int, ...]] = (
        8000,
        16000,
        24000,
        32000,
        44100,
        48000,
    )
    EncodeOptions = LC3PlusEncodeOptions
    DecodeOptions = LC3PlusDecodeOptions

    channels: ClassVar[ChannelRange] = ChannelRange(1, 2)

    # LC3plus maximum bitrate per sample rate (ETSI TS 103 634).
    # At 8 kHz the frame size envelope limits bitrate to 64 kbps.
    _MAX_BITRATE_BY_SR: ClassVar[dict[int, float]] = {
        8000: 64.0,
        16000: 96.0,
        24000: 128.0,
        32000: 128.0,
        44100: 128.0,
        48000: 128.0,
    }

    def __init__(self, config: CodecConfig | None = None) -> None:
        super().__init__(config)
        self._bin_dir = self._config.cache_dir / self.name / "bin"

    @override
    def encode(
        self,
        input_file: Path,
        opts: LC3PlusEncodeOptions,
        output_file: Path | None = None,
    ) -> Path:
        """Encode a WAV file to LC3plus bitstream (WAV in, bitstream out)."""
        if not self._encoder_file().is_file():
            raise CodecNotInstalledError(self.name)

        self.validate_bitrate(opts.bitrate)

        # Validate bitrate against sample rate (LC3plus frame size envelope).
        sr = opts.sample_rate or self.supported_sample_rates[0]
        max_br = self._MAX_BITRATE_BY_SR.get(sr)
        if max_br is not None and opts.bitrate > max_br:
            msg = f"LC3plus bitrate {opts.bitrate} kbps exceeds maximum {max_br} kbps for sample rate {sr} Hz"
            raise CodecError(msg)

        if not input_file.is_file():
            raise AudioFormatError(str(input_file), "Input file not found")

        if output_file is None:
            output_file = self._config.temp_dir / f"{input_file.stem}_{self.name}_{opts.bitrate}.lc3"
        output_file.parent.mkdir(parents=True, exist_ok=True)

        bps = int(opts.bitrate * 1000)
        cmd = [
            str(self._encoder_file()),
            "-E",
            "-frame_ms",
            str(opts.frame_duration_ms),
            str(input_file),
            str(output_file),
            str(bps),
        ]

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
        opts: LC3PlusDecodeOptions | None = None,
    ) -> Path:
        """Decode an LC3plus bitstream back to WAV (bitstream in, WAV out)."""
        if not self._decoder_file().is_file():
            raise CodecNotInstalledError(self.name)

        if not encoded_file.is_file():
            raise AudioFormatError(str(encoded_file), "Encoded file not found")

        opts = opts or LC3PlusDecodeOptions()

        if output_file is None:
            output_file = self._config.temp_dir / f"{encoded_file.stem}_decoded.wav"
        output_file.parent.mkdir(parents=True, exist_ok=True)

        cmd = [
            str(self._decoder_file()),
            "-D",
            str(encoded_file),
            str(output_file),
        ]

        run_codec_command(cmd, operation="decoding", codec_name=self.name)

        if not output_file.is_file():
            msg = f"{self.name} decoding produced no output"
            raise CodecError(msg)

        return output_file

    @override
    def _encoder_file(self) -> Path:
        return self._bin_dir / exe_name("LC3plus")

    @override
    def _decoder_file(self) -> Path:
        return self._bin_dir / exe_name("LC3plus")
