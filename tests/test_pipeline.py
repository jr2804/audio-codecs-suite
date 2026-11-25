"""Tests for the encode/decode pipeline."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.pipeline import Pipeline
from audio_codecs_suite.exceptions import CodecError, CodecNotInstalledError


class TestPipeline:
    """Tests for the Pipeline orchestrator."""

    def test_missing_input_file(self, tmp_dir: Path) -> None:
        pipeline = Pipeline()
        with pytest.raises(CodecError, match="Input file not found"):
            pipeline.run(tmp_dir / "nonexistent.wav", codec_name="passthrough", bitrate=0.0)

    def test_missing_input_dir(self, tmp_dir: Path) -> None:
        pipeline = Pipeline()
        with pytest.raises(CodecError, match="Input directory not found"):
            pipeline.run_batch(tmp_dir / "nonexistent_dir", codec_name="passthrough", bitrate=0.0)

    def test_unknown_codec(self, wav_16k: Path) -> None:
        pipeline = Pipeline()
        with pytest.raises(CodecError, match="Unknown codec"):
            pipeline.run(wav_16k, codec_name="nonexistent", bitrate=0.0)

    def test_passthrough_pipeline(self, wav_16k: Path, tmp_dir: Path) -> None:
        config = CodecConfig(temp_dir=tmp_dir / "tmp")
        pipeline = Pipeline(config=config)
        result = pipeline.run(wav_16k, codec_name="passthrough", bitrate=0.0)
        assert result.encoded_file.exists()
        assert result.decoded_file.exists()
        assert result.codec_name == "passthrough"
        assert result.bitrate == 0.0

    def test_passthrough_batch(self, wav_16k: Path, wav_8k: Path, tmp_dir: Path) -> None:
        input_dir = tmp_dir / "inputs"
        input_dir.mkdir()
        shutil.copy(wav_16k, input_dir / "file1.wav")
        shutil.copy(wav_8k, input_dir / "file2.wav")

        output_dir = tmp_dir / "outputs"
        config = CodecConfig(temp_dir=tmp_dir / "tmp")
        pipeline = Pipeline(config=config)
        results = pipeline.run_batch(input_dir, codec_name="passthrough", bitrate=0.0, output_dir=output_dir)

        assert len(results) == 2
        for result in results:
            assert result.decoded_file.exists()

    def test_empty_input_dir(self, tmp_dir: Path) -> None:
        input_dir = tmp_dir / "empty"
        input_dir.mkdir()
        pipeline = Pipeline()
        with pytest.raises(CodecError, match="No WAV files"):
            pipeline.run_batch(input_dir, codec_name="passthrough", bitrate=0.0)

    def test_uninstalled_codec_raises(self, wav_16k: Path, tmp_dir: Path) -> None:
        """Using a real codec that isn't built should raise."""
        config = CodecConfig(cache_dir=tmp_dir / "empty-cache")
        pipeline = Pipeline(config=config)
        with pytest.raises(CodecNotInstalledError):
            pipeline.run(wav_16k, codec_name="amr", bitrate=12.2)
