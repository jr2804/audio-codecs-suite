"""LC3 codec wrapper using the google/liblc3 reference implementation.

The LC3 encoder (elc3) and decoder (dlc3) are subprocess-wrapped.
Both read WAV files directly. LC3 is the Bluetooth SIG royalty-free codec
specified for LE Audio.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.codec import CodecProtocol
from audio_codecs_suite.core.options import LC3DecodeOptions, LC3EncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.runners import run_codec_command
from audio_codecs_suite.exceptions import AudioFormatError, CodecError, CodecNotInstalledError
from audio_codecs_suite.setup.platform import detect_platform


@registry.register
class LC3Codec(CodecProtocol):
    """LC3 codec wrapper using google/liblc3 reference implementation.

    LC3 is specified by the Bluetooth SIG for LE Audio. It is royalty-free
    for conforming implementations. Supports multi-channel audio.

    The encoder reads WAV at 8/16/32/48 kHz and outputs .lc3 bitstream files.
    The decoder reads .lc3 bitstream files and outputs WAV.
    """

    name: ClassVar[str] = "lc3"
    default_extension: ClassVar[str] = ".lc3"
    default_bitrate: ClassVar[float] = 64.0
    supported_bitrates: ClassVar[tuple[float, ...]] = (
        16.0,
        32.0,
        64.0,
        96.0,
        128.0,
        192.0,
        256.0,
        320.0,
    )
    supported_sample_rates: ClassVar[tuple[int, ...]] = (8000, 16000, 32000, 48000)
    EncodeOptions = LC3EncodeOptions
    DecodeOptions = LC3DecodeOptions

    def __init__(self, config: CodecConfig | None = None) -> None:
        super().__init__(config)
        platform_info = detect_platform()
        self._bin_dir = self._config.cache_dir / self.name / platform_info.dir_name / "bin"

    @override
    def _encoder_path(self) -> Path:
        return self._bin_dir / "elc3"

    @override
    def _decoder_path(self) -> Path:
        return self._bin_dir / "dlc3"

    @override
    def encode(
        self,
        input_path: Path,
        opts: LC3EncodeOptions,
        output_path: Path | None = None,
    ) -> Path:
        """Encode a WAV file to LC3 bitstream (WAV in, .lc3 out)."""
        if not self._encoder_path().is_file():
            raise CodecNotInstalledError(self.name)

        self.validate_bitrate(opts.bitrate)

        if not input_path.is_file():
            raise AudioFormatError(str(input_path), "Input file not found")

        if output_path is None:
            output_path = self._config.temp_dir / f"{input_path.stem}.lc3"
        output_path.parent.mkdir(parents=True, exist_ok=True)

        bps = int(opts.bitrate * 1000)
        cmd = [
            str(self._encoder_path()),
            str(input_path),
            str(output_path),
            "-b",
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
        opts: LC3DecodeOptions | None = None,
    ) -> Path:
        """Decode an LC3 bitstream back to WAV (bitstream in, WAV out)."""
        if not self._decoder_path().is_file():
            raise CodecNotInstalledError(self.name)

        if not encoded_path.is_file():
            raise AudioFormatError(str(encoded_path), "Encoded file not found")

        opts = opts or LC3DecodeOptions()

        if output_path is None:
            output_path = self._config.temp_dir / f"{encoded_path.stem}_decoded.wav"
        output_path.parent.mkdir(parents=True, exist_ok=True)

        cmd = [
            str(self._decoder_path()),
            str(encoded_path),
            str(output_path),
        ]

        run_codec_command(cmd, operation="decoding", codec_name=self.name)

        if not output_path.is_file():
            msg = f"{self.name} decoding produced no output"
            raise CodecError(msg)

        return output_path
