"""Transcoding pipeline for sequential codec processing."""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

from audio_codecs_suite.core.codec import CodecProtocol
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.io.audio import read_audio, write_audio


@dataclass
class TranscodeStep:
    """Single step in a transcoding pipeline.
    
    Attributes:
        codec_name: Name of the codec to use
        encode_opts: Encode options for this step
        decode_opts: Decode options for this step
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
        >>> # Transcode WAV → G.719 → G.722.1 → WAV
        >>> output = pipeline.transcode(input.wav, output.wav)
    """
    
    def __init__(self):
        self.steps: list[TranscodeStep] = []
    
    def add_step(
        self, 
        codec_name: str, 
        encode_opts: dict[str, Any] | None = None,
        decode_opts: dict[str, Any] | None = None
    ) -> None:
        """Add a codec step to the pipeline.
        
        Args:
            codec_name: Name of the codec to add
            encode_opts: Options to pass to the codec's encode method
            decode_opts: Options to pass to the codec's decode method
        """
        if codec_name not in registry.list_names():
            raise ValueError(f"Unknown codec: {codec_name}")
            
        self.steps.append(TranscodeStep(
            codec_name=codec_name,
            encode_opts=encode_opts or {},
            decode_opts=decode_opts or {}
        ))
    
    def transcode(self, input_path: Path, output_path: Path | None = None) -> Path:
        """Run the entire transcoding pipeline.
        
        Args:
            input_path: Path to input audio file
            output_path: Path to save final output (optional)
            
        Returns:
            Path to the output file
        """
        if not self.steps:
            raise ValueError("No codecs added to pipeline")
            
        # Read input to get sample rate/channels for intermediate steps
        samples, sample_rate = read_audio(input_path)
        
        # Create temporary directory for intermediate files
        with NamedTemporaryFile(suffix=".wav") as temp_file:
            current_path = Path(temp_file.name)
            write_audio(current_path, samples, sample_rate)
            
            # Apply each codec in sequence
            for i, step in enumerate(self.steps):
                codec = registry.get(step.codec_name)
                if codec is None:
                    raise ValueError(f"Codec not found: {step.codec_name}")
                
                # Create temp file for this step's output
                with NamedTemporaryFile(suffix=f"_step{i}.tmp") as step_temp:
                    step_path = Path(step_temp.name)
                    
                    # Encode with current codec
                    encoded = codec.encode(
                        current_path, 
                        codec.EncodeOptions(**(step.encode_opts or {})),
                        step_path
                    )
                    
                    # Decode back to WAV for next step
                    decoded_path = step_path.with_suffix(".wav")
                    codec.decode(
                        encoded, 
                        decoded_path,
                        opts=codec.DecodeOptions(**(step.decode_opts or {}))
                    )
                    
                    # Update current_path for next iteration
                    current_path = decoded_path
            
            # Final output
            if output_path is None:
                output_path = input_path.with_stem(f"{input_path.stem}_transcoded")
                
            shutil.copy2(current_path, output_path)
            
        return output_path