"""Opus codec wrapper using Xiph's libopus / opus-tools.

Opus is an IETF-standardized general-purpose audio codec (RFC 6716) that
supports multi-channel audio — the first multi-channel codec in this suite.
opusenc reads WAV and outputs .opus files; opusdec reads .opus and outputs WAV.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.codec import ChannelRange, CodecProtocol, FormatMode
from audio_codecs_suite.core.options import OpusDecodeOptions, OpusEncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.exceptions import AudioFormatError, CodecError, CodecNotInstalledError
from audio_codecs_suite.setup.platform import detect_platform


@registry.register
class OpusCodec(CodecProtocol):
    """Opus codec wrapper using Xiph libopus / opus-tools.

    Opus is not a speech-specific codec — it is a general-purpose audio codec
    specified in RFC 6716. It supports multi-channel audio (up to 255 channels)
    and variable bitrate. This is the first multi-channel codec in the suite.

    opusenc reads WAV and outputs .opus files.
    opusdec reads .opus files and outputs WAV.
    """

    name: ClassVar[str] = "opus"
    default_extension: ClassVar[str] = ".opus"
    default_bitrate: ClassVar[float] = 64.0
    supported_bitrates: ClassVar[tuple[float, ...]] = (
        6.0,
        8.0,
        12.0,
        16.0,
        20.0,
        24.0,
        32.0,
        48.0,
        64.0,
        96.0,
        128.0,
        160.0,
        192.0,
        256.0,
        320.0,
    )
    supported_sample_rates: ClassVar[tuple[int, ...]] = (8000, 12000, 16000, 24000, 48000)
    EncodeOptions = OpusEncodeOptions
    DecodeOptions = OpusDecodeOptions

    channels: ClassVar[ChannelRange] = ChannelRange(1, 255)
    format_modes: ClassVar[tuple[FormatMode, ...]] = (
        FormatMode("mono", "Mono", channels=ChannelRange(1, 1)),
        FormatMode("stereo", "Stereo", channels=ChannelRange(2, 2)),
        FormatMode("multi", "Multi-channel", channels=ChannelRange(3, 255)),
    )

    def __init__(self, config: CodecConfig | None = None) -> None:
        super().__init__(config)
        platform_info = detect_platform()
        self._bin_dir = self._config.cache_dir / self.name / platform_info.dir_name / "bin"
        self._lib_dir = self._config.cache_dir / self.name / platform_info.dir_name / "lib"

    @override
    def encode(
        self,
        input_path: Path,
        opts: OpusEncodeOptions,
        output_path: Path | None = None,
    ) -> Path:
        """Encode a WAV file to Opus bitstream (WAV in, .opus out)."""
        if not self._encoder_path().is_file():
            raise CodecNotInstalledError(self.name)

        self.validate_bitrate(opts.bitrate)

        if not input_path.is_file():
            raise AudioFormatError(str(input_path), "Input file not found")

        if output_path is None:
            output_path = self._config.temp_dir / f"{input_path.stem}.opus"
        output_path.parent.mkdir(parents=True, exist_ok=True)

        cmd = [
            str(self._encoder_path()),
            "--bitrate",
            str(opts.bitrate),  # opusenc expects kbps
            str(input_path),
            str(output_path),
        ]

        self._run(cmd, "encoding")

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
        opts: OpusDecodeOptions | None = None,
    ) -> Path:
        """Decode an Opus bitstream back to WAV (bitstream in, WAV out)."""
        if not self._decoder_path().is_file():
            raise CodecNotInstalledError(self.name)

        if not encoded_path.is_file():
            raise AudioFormatError(str(encoded_path), "Encoded file not found")

        opts = opts or OpusDecodeOptions()

        if output_path is None:
            output_path = self._config.temp_dir / f"{encoded_path.stem}_decoded.wav"
        output_path.parent.mkdir(parents=True, exist_ok=True)

        cmd = [
            str(self._decoder_path()),
            str(encoded_path),
            str(output_path),
        ]

        self._run(cmd, "decoding")

        if not output_path.is_file():
            msg = f"{self.name} decoding produced no output"
            raise CodecError(msg)

        return output_path

    def _subprocess_env(self) -> dict[str, str] | None:
        """Return env with LD_LIBRARY_PATH set if shared libs exist."""
        if self._lib_dir.is_dir():
            existing = os.environ.get("LD_LIBRARY_PATH", "")
            ld_path = f"{self._lib_dir}:{existing}" if existing else str(self._lib_dir)
            return {**os.environ, "LD_LIBRARY_PATH": ld_path}
        return None

    def _run(self, cmd: list[str], operation: str) -> None:
        """Run a subprocess with LD_LIBRARY_PATH if needed."""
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
            msg = f"{self.name} {operation} timed out"
            raise CodecError(msg) from None

        if result.returncode != 0:
            msg = f"{self.name} {operation} failed (exit {result.returncode}): {result.stderr}"
            raise CodecError(msg)

    @override
    def _encoder_path(self) -> Path:
        return self._bin_dir / "opusenc"

    @override
    def _decoder_path(self) -> Path:
        return self._bin_dir / "opusdec"
