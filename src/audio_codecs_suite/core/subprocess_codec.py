"""Base class for subprocess-based codec wrappers.

Handles the full encode/decode pipeline:
- Read any format via soundfile (or raw PCM with explicit params)
- Resample to codec's required sample rate using soxr
- Convert to 16-bit integer for the codec subprocess
- Run the codec CLI executable
- Write decoded output as WAV in the decoder's native bit depth
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar, override

import numpy as np
import soundfile as sf

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.codec import CodecProtocol, DecodeOptions, EncodeOptions
from audio_codecs_suite.core.options import (
    AMRDecodeOptions,
    AMRWBDecodeOptions,
    G722DecodeOptions,
    SampleRateOptions,
)
from audio_codecs_suite.core.runners import run_codec_command
from audio_codecs_suite.exceptions import (
    AudioFormatError,
    CodecError,
    CodecNotInstalledError,
)
from audio_codecs_suite.io.audio import resample, to_int16
from audio_codecs_suite.setup.platform import detect_platform

# Map codec name → default decode options for codecs with no configurable decode params
_DEFAULT_DECODE_OPTS: dict[str, DecodeOptions] = {
    "amr": AMRDecodeOptions(),
    "amr-wb": AMRWBDecodeOptions(),
    "g722": G722DecodeOptions(),
}


class SubprocessCodec(CodecProtocol):
    """Base class for codecs that wrap CLI executables via subprocess.

    Subclasses declare ClassVar configuration and implement
    ``encode_args`` and ``decode_args``.  The base class handles:
    - Reading any format via soundfile
    - Resampling to the codec's required sample rate
    - Converting to int16 for the codec subprocess
    - Subprocess execution with timeout and error handling
    - Writing decoded output as WAV

    Attributes:
        encoder_bin: Executable filename for the encoder.
        decoder_bin: Executable filename for the decoder.
        default_extension: File extension for encoded output files.
    """

    encoder_bin: ClassVar[str]
    decoder_bin: ClassVar[str]
    default_extension: ClassVar[str]

    def __init__(self, config: CodecConfig | None = None) -> None:
        super().__init__(config)
        platform_info = detect_platform()
        self._bin_dir = (
            self._config.cache_dir / self.name / platform_info.dir_name / "bin"
        )

    @property
    def sample_rate(self) -> int:
        """Default sample rate (first supported rate)."""
        return self.supported_sample_rates[0]

    @override
    def _encoder_path(self) -> Path:
        return self._bin_dir / self.encoder_bin

    @override
    def _decoder_path(self) -> Path:
        return self._bin_dir / self.decoder_bin

    def encode_args(
        self,
        opts: EncodeOptions,
        raw_input: Path,
        output: Path,
    ) -> list[str]:
        """Build the CLI command for encoding.

        Override in subclasses.

        Args:
            opts: Composed encode options for this codec.
            raw_input: Path to raw PCM input file (16-bit signed int).
            output: Path for the encoded output file.

        Returns:
            Command arguments list including the encoder binary.
        """
        msg = "Subclasses must implement encode_args"
        raise NotImplementedError(msg)

    def decode_args(
        self,
        encoded: Path,
        raw_output: Path,
        *,
        opts: DecodeOptions | None = None,
    ) -> list[str]:
        """Build the CLI command for decoding.

        Override in subclasses.

        Args:
            encoded: Path to the encoded input file.
            raw_output: Path for the raw PCM output file.
            opts: Composed decode options for this codec.

        Returns:
            Command arguments list including the decoder binary.
        """
        msg = "Subclasses must implement decode_args"
        raise NotImplementedError(msg)

    def _run_codec(self, cmd: list[str], operation: str) -> None:
        """Run a codec subprocess command."""
        run_codec_command(cmd, operation=operation, codec_name=self.name)

    def _resolve_sample_rate(self, input_sr: int) -> int:
        """Find the best matching supported sample rate."""
        if input_sr in self.supported_sample_rates:
            return input_sr
        return min(self.supported_sample_rates, key=lambda sr: abs(sr - input_sr))

    def _get_target_sr(self, opts: EncodeOptions) -> int:
        """Extract target sample rate from encode options or fall back."""
        if isinstance(opts, SampleRateOptions) and opts.sample_rate is not None:
            return opts.sample_rate
        return self.sample_rate

    @override
    def encode(
        self,
        input_path: Path,
        opts: EncodeOptions,
        output_path: Path | None = None,
    ) -> Path:
        """Encode an audio file.

        Pipeline: read → resample → int16 → raw PCM → subprocess encode.
        """
        if not self._encoder_path().is_file():
            raise CodecNotInstalledError(self.name)

        bitrate = getattr(opts, "bitrate", None)
        if bitrate is not None:
            self.validate_bitrate(bitrate)

        if output_path is None:
            ext = self.default_extension
            br = bitrate if bitrate else 0.0
            output_path = (
                self._config.temp_dir / f"{input_path.stem}_{self.name}_{br}{ext}"
            )

        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Read audio (preserves channels)
        samples, sr = sf.read(str(input_path), always_2d=False, dtype="float64")

        # Determine target sample rate
        target_sr = self._get_target_sr(opts)
        target_sr = self._resolve_sample_rate(target_sr)

        samples_2d = samples.reshape(-1, 1) if samples.ndim == 1 else samples

        if target_sr != int(sr):
            samples_2d = resample(samples_2d, int(sr), target_sr)

        pcm_int16 = to_int16(samples_2d)
        pcm_flat = pcm_int16.flatten()

        raw_pcm = output_path.with_suffix(".raw")
        pcm_flat.tofile(str(raw_pcm))

        try:
            cmd = self.encode_args(opts, raw_pcm, output_path)
            self._run_codec(cmd, "encoding")
        finally:
            raw_pcm.unlink(missing_ok=True)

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
        opts: DecodeOptions | None = None,
    ) -> Path:
        """Decode an encoded file back to WAV.

        Pipeline: subprocess decode → read raw PCM → write WAV.
        """
        if not self._decoder_path().is_file():
            raise CodecNotInstalledError(self.name)

        if not encoded_path.is_file():
            raise AudioFormatError(str(encoded_path), "Encoded file not found")

        if opts is None:
            opts = self._default_decode_opts()

        if output_path is None:
            output_path = self._config.temp_dir / f"{encoded_path.stem}_decoded.wav"

        output_path.parent.mkdir(parents=True, exist_ok=True)

        raw_pcm = output_path.with_suffix(".raw")

        try:
            cmd = self.decode_args(encoded_path, raw_pcm, opts=opts)
            self._run_codec(cmd, "decoding")
        except BaseException:
            raw_pcm.unlink(missing_ok=True)
            raise

        if not raw_pcm.is_file():
            msg = f"{self.name} decoding produced no output"
            raise CodecError(msg)

        try:
            out_sr = self._decode_sample_rate(opts)
            samples = np.fromfile(str(raw_pcm), dtype=np.int16)
            sf.write(str(output_path), samples, out_sr, subtype="PCM_16")
        finally:
            raw_pcm.unlink(missing_ok=True)

        return output_path

    def _default_decode_opts(self) -> DecodeOptions:
        """Return default decode options for this codec."""
        default = _DEFAULT_DECODE_OPTS.get(self.name)
        if default is not None:
            return default
        # For codecs not in the map, try constructing the default
        try:
            return self.DecodeOptions()  # type: ignore[call-arg]
        except TypeError:
            msg = f"No default decode options for codec '{self.name}'"
            raise CodecError(msg) from None

    def _decode_sample_rate(self, opts: DecodeOptions) -> int:
        """Extract sample rate from decode options."""
        if isinstance(opts, SampleRateOptions) and opts.sample_rate is not None:
            return opts.sample_rate
        return self.sample_rate
