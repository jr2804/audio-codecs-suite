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
from audio_codecs_suite.setup.platform import detect_platform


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
        96000,
    )
    EncodeOptions = LC3PlusEncodeOptions
    DecodeOptions = LC3PlusDecodeOptions

    channels: ClassVar[ChannelRange] = ChannelRange(1, 2)

    def __init__(self, config: CodecConfig | None = None) -> None:
        super().__init__(config)
        platform_info = detect_platform()
        self._bin_dir = self._config.cache_dir / self.name / platform_info.dir_name / "bin"

    @override
    def encode(
        self,
        input_path: Path,
        opts: LC3PlusEncodeOptions,
        output_path: Path | None = None,
    ) -> Path:
        """Encode a WAV file to LC3plus bitstream (WAV in, bitstream out)."""
        if not self._encoder_path().is_file():
            raise CodecNotInstalledError(self.name)

        self.validate_bitrate(opts.bitrate)

        if not input_path.is_file():
            raise AudioFormatError(str(input_path), "Input file not found")

        if output_path is None:
            output_path = self._config.temp_dir / f"{input_path.stem}_{self.name}_{opts.bitrate}.lc3"
        output_path.parent.mkdir(parents=True, exist_ok=True)

        bps = int(opts.bitrate * 1000)
        cmd = [
            str(self._encoder_path()),
            "-E",
            "-frame_ms",
            str(opts.frame_duration_ms),
            str(input_path),
            str(output_path),
            str(bps),
        ]

        run_codec_command(cmd, operation="encoding", codec_name=self.name)

        if not output_path.is_file():
            msg = f"{self.name} encoding produced no output"
            raise CodecError(msg)

        return output_path

    @override
    def decode(
        self,
        encoded_path: Path,
        output_path: Path | None = None,
        *,
        opts: LC3PlusDecodeOptions | None = None,
    ) -> Path:
        """Decode an LC3plus bitstream back to WAV (bitstream in, WAV out)."""
        if not self._decoder_path().is_file():
            raise CodecNotInstalledError(self.name)

        if not encoded_path.is_file():
            raise AudioFormatError(str(encoded_path), "Encoded file not found")

        opts = opts or LC3PlusDecodeOptions()

        if output_path is None:
            output_path = self._config.temp_dir / f"{encoded_path.stem}_decoded.wav"
        output_path.parent.mkdir(parents=True, exist_ok=True)

        cmd = [
            str(self._decoder_path()),
            "-D",
            str(encoded_path),
            str(output_path),
        ]

        run_codec_command(cmd, operation="decoding", codec_name=self.name)

        if not output_path.is_file():
            msg = f"{self.name} decoding produced no output"
            raise CodecError(msg)

        return output_path

    @override
    def _encoder_path(self) -> Path:
        return self._bin_dir / "LC3plus"

    @override
    def _decoder_path(self) -> Path:
        return self._bin_dir / "LC3plus"
