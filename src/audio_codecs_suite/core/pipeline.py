"""Encode/decode pipeline."""

from __future__ import annotations

from pathlib import Path

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.codec import EncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.result import CodecResult
from audio_codecs_suite.exceptions import CodecError, CodecNotInstalledError
from audio_codecs_suite.io.audio import read_audio_info


class Pipeline:
    """Orchestrates the encode → decode pipeline for a given codec.

    Usage::

        pipeline = Pipeline()
        result = pipeline.run("input.wav", codec_name="amr", bitrate=12.2)
        print(result.decoded_file)
    """

    def __init__(self, config: CodecConfig | None = None) -> None:
        self._config = config or CodecConfig()

    def run(
        self,
        input_file: str | Path,
        codec_name: str,
        bitrate: float,
        output_dir: str | Path | None = None,
    ) -> CodecResult:
        """Run the encode → decode pipeline.

        Args:
            input_file: Path to the input audio file.
            codec_name: Name of the codec to use (must be registered).
            bitrate: Target bitrate in kbps.
            output_dir: Optional directory for output files.

        Returns:
            A ``CodecResult`` with paths to the encoded and decoded files.

        Raises:
            CodecNotInstalledError: If the codec is not installed.
            CodecError: If encoding or decoding fails.
        """
        input_file = Path(input_file)
        if not input_file.is_file():
            msg = f"Input file not found: {input_file}"
            raise CodecError(msg)

        codec = registry.get(codec_name, config=self._config)

        if not codec.is_installed:
            raise CodecNotInstalledError(codec_name)

        opts = _build_encode_opts(codec_name, bitrate)
        self._config.ensure_dirs()

        # Get sample rate from input for the result metadata
        info = read_audio_info(input_file)

        # Determine output paths
        out_dir = Path(output_dir) if output_dir else self._config.temp_dir
        out_dir.mkdir(parents=True, exist_ok=True)

        stem = input_file.stem
        ext = codec.default_extension
        encoded_file = out_dir / f"{stem}_{codec_name}_{bitrate}{ext}"
        decoded_file = out_dir / f"{stem}_{codec_name}_{bitrate}_decoded.wav"

        # Encode
        actual_encoded = codec.encode(input_file, opts, encoded_file)

        # Decode
        actual_decoded = codec.decode(actual_encoded, decoded_file)

        return CodecResult(
            input_file=input_file,
            encoded_file=actual_encoded,
            decoded_file=actual_decoded,
            codec_name=codec_name,
            bitrate=bitrate,
            sample_rate=info.sample_rate,
        )

    def run_batch(
        self,
        input_dir: str | Path,
        codec_name: str,
        bitrate: float,
        output_dir: str | Path | None = None,
        pattern: str = "*.wav",
    ) -> list[CodecResult]:
        """Run the pipeline on all WAV files in a directory.

        Args:
            input_dir: Directory containing WAV files.
            codec_name: Name of the codec to use.
            bitrate: Target bitrate in kbps.
            output_dir: Optional output directory.
            pattern: Glob pattern for finding input files.

        Returns:
            List of ``CodecResult`` objects, one per input file.
        """
        input_dir = Path(input_dir)
        if not input_dir.is_dir():
            msg = f"Input directory not found: {input_dir}"
            raise CodecError(msg)

        wav_files = sorted(input_dir.glob(pattern))
        if not wav_files:
            msg = f"No WAV files matching '{pattern}' found in {input_dir}"
            raise CodecError(msg)

        results: list[CodecResult] = []
        for wav_file in wav_files:
            result = self.run(wav_file, codec_name, bitrate, output_dir)
            results.append(result)

        return results


def _build_encode_opts(codec_name: str, bitrate: float) -> EncodeOptions:
    """Construct the correct encode options type for the given codec.

    Args:
        codec_name: Registered codec name.
        bitrate: Target bitrate in kbps.

    Returns:
        A frozen dataclass instance with the codec's EncodeOptions type.
    """
    codec = registry.get(codec_name)
    opts_cls = codec.EncodeOptions
    # All EncodeOptions types have bitrate as first field via BitrateOptions
    return opts_cls(bitrate=bitrate)
