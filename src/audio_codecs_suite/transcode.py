"""Transcoding pipeline for sequential codec processing."""

from __future__ import annotations

import os
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.io.audio import read_audio, write_audio


@dataclass
class TranscodeStep:
    """Single step in a transcoding pipeline.

    Attributes:
        codec_name: Name of the codec to use.
        encode_opts: Encode options for this step.
        decode_opts: Decode options for this step.
    """

    codec_name: str
    encode_opts: dict[str, Any] | None = None
    decode_opts: dict[str, Any] | None = None


class TranscodePipeline:
    """Pipeline for transcoding audio through multiple codecs sequentially.

    Example:
        >>> pipeline = TranscodePipeline()
        >>> pipeline.add_step("g719", encode_opts={"bitrate": 64.0})
        >>> pipeline.add_step("g7221", encode_opts={"bitrate": 48.0, "bandwidth": 14000})
        >>> output = pipeline.transcode(Path("input.wav"), Path("output.wav"))
    """

    def __init__(self) -> None:
        self.steps: list[TranscodeStep] = []

    def add_step(
        self,
        codec_name: str,
        encode_opts: dict[str, Any] | None = None,
        decode_opts: dict[str, Any] | None = None,
    ) -> None:
        """Add a codec step to the pipeline.

        Args:
            codec_name: Name of the codec to add.
            encode_opts: Options to pass to the codec's encode method.
            decode_opts: Options to pass to the codec's decode method.

        Raises:
            ValueError: If the codec name is not registered.
        """
        if codec_name not in registry.list_names():
            raise ValueError(f"Unknown codec: {codec_name}")

        self.steps.append(
            TranscodeStep(
                codec_name=codec_name,
                encode_opts=encode_opts or {},
                decode_opts=decode_opts or {},
            )
        )

    def transcode(self, input_path: Path, output_path: Path | None = None) -> Path:
        """Run the entire transcoding pipeline.

        Args:
            input_path: Path to input audio file.
            output_path: Path to save final output. If ``None``, writes
                ``<stem>_transcoded.wav`` next to the input.

        Returns:
            Path to the output file.

        Raises:
            ValueError: If no steps have been added.
        """
        if not self.steps:
            raise ValueError("No codecs added to pipeline")

        audio = read_audio(input_path)

        tmp_wav_fd, tmp_wav_name = tempfile.mkstemp(suffix=".wav")
        os.close(tmp_wav_fd)
        current_path = Path(tmp_wav_name)
        write_audio(current_path, audio.samples, audio.sample_rate)

        temp_files = [current_path]
        try:
            for i, step in enumerate(self.steps):
                codec = registry.get(step.codec_name)
                if codec is None:
                    raise ValueError(f"Codec not found: {step.codec_name}")

                step_fd, step_name = tempfile.mkstemp(suffix=f"_step{i}.bin")
                os.close(step_fd)
                step_path = Path(step_name)
                temp_files.append(step_path)

                encoded = codec.encode(
                    current_path,
                    codec.EncodeOptions(**(step.encode_opts or {})),
                    step_path,
                )

                decoded_path = step_path.with_suffix(".wav")
                temp_files.append(decoded_path)
                codec.decode(
                    encoded,
                    decoded_path,
                    opts=codec.DecodeOptions(**(step.decode_opts or {})),
                )
                current_path = decoded_path

            if output_path is None:
                output_path = input_path.with_stem(f"{input_path.stem}_transcoded")

            shutil.copy2(current_path, output_path)
        finally:
            for f in temp_files:
                if f.is_file():
                    f.unlink()

        return output_path
