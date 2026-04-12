"""LC3 codec wrapper using the google/liblc3 reference implementation.

The LC3 encoder (elc3) and decoder (dlc3) are subprocess-wrapped.
Both read WAV files directly. LC3 is the Bluetooth SIG royalty-free codec
specified for LE Audio.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.codec import ChannelRange, CodecProtocol
from audio_codecs_suite.core.options import LC3DecodeOptions, LC3EncodeOptions
from audio_codecs_suite.core.registry import registry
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

    channels: ClassVar[ChannelRange] = ChannelRange(1, 2)  # LC3: 1-2ch per Bluetooth spec

    def __init__(self, config: CodecConfig | None = None) -> None:
        super().__init__(config)
        platform_info = detect_platform()
        codec_dir = self._config.cache_dir / self.name / platform_info.dir_name
        self._bin_dir = codec_dir / "bin"
        # LC3 binaries need liblc3.so from the build tree
        self._lib_dir = codec_dir / "src" / "bin"

    @override
    def encode(
        self,
        input_file: Path,
        opts: LC3EncodeOptions,
        output_file: Path | None = None,
    ) -> Path:
        """Encode a WAV file to LC3 bitstream (WAV in, .lc3 out)."""
        if not self._encoder_file().is_file():
            raise CodecNotInstalledError(self.name)

        self.validate_bitrate(opts.bitrate)

        if not input_file.is_file():
            raise AudioFormatError(str(input_file), "Input file not found")

        if output_file is None:
            output_file = self._config.temp_dir / f"{input_file.stem}.lc3"
        output_file.parent.mkdir(parents=True, exist_ok=True)

        bps = int(opts.bitrate * 1000)
        cmd = [
            str(self._encoder_file()),
            str(input_file),
            str(output_file),
            "-b",
            str(bps),
        ]

        env = self._subprocess_env()
        try:
            result = subprocess.run(  # noqa: S603
                cmd,
                capture_output=True,
                text=True,
                timeout=300,
                check=False,
                env=env,
            )
        except subprocess.TimeoutExpired:
            msg = f"{self.name} encoding timed out"
            raise CodecError(msg) from None

        if result.returncode != 0:
            msg = f"{self.name} encoding failed (exit {result.returncode}): {result.stderr}"
            raise CodecError(msg)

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
        opts: LC3DecodeOptions | None = None,
    ) -> Path:
        """Decode an LC3 bitstream back to WAV (bitstream in, WAV out)."""
        if not self._decoder_file().is_file():
            raise CodecNotInstalledError(self.name)

        if not encoded_file.is_file():
            raise AudioFormatError(str(encoded_file), "Encoded file not found")

        opts = opts or LC3DecodeOptions()

        if output_file is None:
            output_file = self._config.temp_dir / f"{encoded_file.stem}_decoded.wav"
        output_file.parent.mkdir(parents=True, exist_ok=True)

        cmd = [
            str(self._decoder_file()),
            str(encoded_file),
            str(output_file),
        ]

        env = self._subprocess_env()
        try:
            result = subprocess.run(  # noqa: S603
                cmd,
                capture_output=True,
                text=True,
                timeout=300,
                check=False,
                env=env,
            )
        except subprocess.TimeoutExpired:
            msg = f"{self.name} decoding timed out"
            raise CodecError(msg) from None

        if result.returncode != 0:
            msg = f"{self.name} decoding failed (exit {result.returncode}): {result.stderr}"
            raise CodecError(msg)

        if not output_file.is_file():
            msg = f"{self.name} decoding produced no output"
            raise CodecError(msg)

        return output_file

    def _subprocess_env(self) -> dict[str, str] | None:
        """Return env with LD_LIBRARY_PATH set if the shared lib exists."""
        if self._lib_dir.is_dir():
            existing = os.environ.get("LD_LIBRARY_PATH", "")
            ld_path = f"{self._lib_dir}:{existing}" if existing else str(self._lib_dir)
            return {**os.environ, "LD_LIBRARY_PATH": ld_path}
        return None

    @override
    def _encoder_file(self) -> Path:
        return self._bin_dir / "elc3"

    @override
    def _decoder_file(self) -> Path:
        return self._bin_dir / "dlc3"
