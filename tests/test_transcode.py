"""Tests for transcoding pipeline."""

from pathlib import Path

import pytest
import soundfile as sf

from audio_codecs_suite.pipeline.transcode import TranscodePipeline


def test_transcode_pipeline(tmp_path: Path) -> None:
    """Test basic transcoding pipeline with two codecs."""
    # Create test input
    input_path = tmp_path / "input.wav"
    samples = [0.5, -0.5, 0.3, -0.3] * 1000
    sf.write(str(input_path), samples, 16000)
    
    # Create pipeline: G.722.1 → G.719
    pipeline = TranscodePipeline()
    pipeline.add_step("g7221", {"bitrate": 24.0, "bandwidth": 7000})
    pipeline.add_step("g719", {"bitrate": 64.0})
    
    # Run pipeline
    output_path = tmp_path / "output.wav"
    result = pipeline.transcode(input_path, output_path)
    
    assert result == output_path
    assert output_path.exists()
    
    # Verify output is valid audio
    out_samples, sr = sf.read(str(output_path))
    assert len(out_samples) > 0
    assert sr == 16000


def test_empty_pipeline(tmp_path: Path) -> None:
    """Pipeline with no steps should raise error."""
    pipeline = TranscodePipeline()
    input_path = tmp_path / "input.wav"
    input_path.touch()
    
    with pytest.raises(ValueError, match="No codecs added"):
        pipeline.transcode(input_path)


def test_invalid_codec() -> None:
    """Adding invalid codec should raise error."""
    pipeline = TranscodePipeline()
    
    with pytest.raises(ValueError, match="Unknown codec"):
        pipeline.add_step("invalid_codec")


def test_transcode_options(tmp_path: Path) -> None:
    """Test pipeline with custom encode/decode options."""
    input_path = tmp_path / "input.wav"
    samples = [0.5, -0.5] * 1000
    sf.write(str(input_path), samples, 8000)
    
    # Use codec with required options (G.722.1 needs bandwidth)
    pipeline = TranscodePipeline()
    pipeline.add_step(
        "g7221", 
        encode_opts={"bitrate": 32.0, "bandwidth": 7000},
        decode_opts={"sample_rate": 16000}  # Test decode option
    )
    
    output_path = tmp_path / "output.wav"
    result = pipeline.transcode(input_path, output_path)
    
    assert result.exists()
    out_samples, sr = sf.read(str(result))
    assert sr == 16000  # From decode options