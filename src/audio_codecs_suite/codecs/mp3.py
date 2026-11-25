"""MP3 codec wrapper using LAME (encoder) + mpg123 (decoder).

LAME is the standard high-quality MP3 encoder.
mpg123 is the standard fast MP3 decoder.

MP3 (MPEG-1/2 Audio Layer III) is the most widely supported lossy
audio codec, operating at 8–48 kHz sample rates and 32–320 kbps.

CLI usage:
    encoder: lame -b <bitrate> -q <quality> - <output.mp3> < input.raw
    decoder: mpg123 -w <output.wav> <input.mp3>

LAME reads raw PCM from stdin when input is '-'.
mpg123 can write WAV directly.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar, override

import soundfile as sf

from audio_codecs_suite.core.codec import ChannelRange, FormatMode
from audio_codecs_suite.core.options import MP3DecodeOptions, MP3EncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.subprocess_codec import SubprocessCodec
from audio_codecs_suite.exceptions import (
    AudioFormatError,
    CodecError,
    CodecNotInstalledError,
)


@registry.register
class MP3Codec(SubprocessCodec):
    """MP3 codec wrapper — LAME encoder + mpg123 decoder.

    Supports common MP3 bitrates (64–320 kbps) at sample rates 8–48 kHz.
    Joint stereo by default for best quality at given bitrate.
    """

    name: ClassVar[str] = "mp3"
    supported_bitrates: ClassVar[tuple[float, ...]] = (
        32.0,
        40.0,
        48.0,
        56.0,
        64.0,
        80.0,
        96.0,
        112.0,
        128.0,
        160.0,
        192.0,
        224.0,
        256.0,
        320.0,
    )
    supported_sample_rates: ClassVar[tuple[int, ...]] = (
        8000,
        11025,
        12000,
        16000,
        22050,
        24000,
        32000,
        44100,
        48000,
    )
    default_bitrate: ClassVar[float | None] = 128.0
    EncodeOptions = MP3EncodeOptions
    DecodeOptions = MP3DecodeOptions

    encoder_bin: ClassVar[str] = "lame"
    decoder_bin: ClassVar[str] = "mpg123"
    default_extension: ClassVar[str] = ".mp3"

    channels: ClassVar[ChannelRange] = ChannelRange(1, 2)
    format_modes: ClassVar[tuple[FormatMode, ...]] = (
        FormatMode(
            "mono",
            "Mono MP3",
            channels=ChannelRange(1, 1),
            bitrates=(32.0, 40.0, 48.0, 56.0, 64.0, 80.0, 96.0, 112.0, 128.0, 160.0),
        ),
        FormatMode(
            "stereo",
            "Stereo MP3",
            channels=ChannelRange(1, 2),
            bitrates=(64.0, 80.0, 96.0, 112.0, 128.0, 160.0, 192.0, 224.0, 256.0, 320.0),
        ),
    )

    @property
    def sample_rate(self) -> int:
        """Default sample rate — 44100 Hz for MP3."""
        return 44100

    @override
    def encode(
        self,
        input_file: Path,
        opts: MP3EncodeOptions,
        output_file: Path | None = None,
    ) -> Path:
        """Encode WAV to MP3 — override to track channel count for correct LAME mode."""
        # Read channel count from input to set correct LAME mode
        info = sf.info(str(input_file))
        self._encode_channels = info.channels  # type: ignore[assignment]

        return super().encode(input_file, opts, output_file)  # type: ignore[arg-type]

    @override
    def encode_args(
        self,
        opts: MP3EncodeOptions,
        raw_input: Path,
        output: Path,
    ) -> list[str]:
        """Build LAME encode command.

        LAME reads raw signed 16-bit little-endian PCM from stdin
        when input is '-'. The -r flag tells LAME to treat input as raw PCM.
        The mode is set based on actual channel count from the input.
        """
        # Determine LAME mode from actual channel count, not user-specified mode
        actual_channels = getattr(self, "_encode_channels", 1)
        lame_mode = "m" if actual_channels == 1 else opts.mode

        cmd = [
            str(self._encoder_file()),
            "--quiet",
            "-r",  # raw PCM input
            "-s",
            str(self._get_target_sr(opts)),  # type: ignore[arg-type]
            "--bitwidth",
            "16",
            "--signed",
            "--little-endian",
            "-b",
            str(int(opts.bitrate)),
            "-q",
            str(opts.quality),
            "-m",
            lame_mode,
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
        opts: MP3DecodeOptions | None = None,
    ) -> list[str]:
        """Build mpg123 decode command.

        mpg123 can decode to WAV (-w flag) directly.
        """
        cmd = [
            str(self._decoder_file()),
            "--quiet",
            "-w",
            str(raw_output),
            str(encoded),
        ]
        return cmd

    @override
    def decode(
        self,
        encoded_file: Path,
        output_file: Path | None = None,
        *,
        opts: MP3DecodeOptions | None = None,
    ) -> Path:
        """Decode MP3 — mpg123 writes WAV directly, no raw PCM step."""
        if not self._decoder_file().is_file():
            raise CodecNotInstalledError(self.name)

        if not encoded_file.is_file():
            raise AudioFormatError(str(encoded_file), "Encoded file not found")

        if opts is None:
            opts = self._default_decode_opts()  # type: ignore[assignment]

        if output_file is None:
            output_file = self._config.temp_dir / f"{encoded_file.stem}_decoded.wav"

        output_file.parent.mkdir(parents=True, exist_ok=True)

        # mpg123 writes WAV directly — use a temp wav path
        wav_output = output_file
        cmd = self.decode_args(encoded_file, wav_output, opts=opts)
        self._run_codec(cmd, "decoding")

        if not wav_output.is_file():
            msg = f"{self.name} decoding produced no output"
            raise CodecError(msg)

        return wav_output

    def _decode_sample_rate(self, opts: MP3DecodeOptions) -> int:  # type: ignore[override]
        """MP3 decode sample rate is determined by the stream."""
        return self.sample_rate
