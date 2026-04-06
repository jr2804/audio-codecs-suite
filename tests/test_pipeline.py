"""Tests for the encode/decode pipeline."""

from __future__ import annotations

from pathlib import Path

import pytest

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.pipeline import Pipeline
from audio_codecs_suite.exceptions import CodecError


class TestPipeline:
    """Tests for Pipeline."""

    def test_run_passthrough(self, wav_16k: Path, tmp_path: Path) -> None:
        config = CodecConfig(cache_dir=tmp_path / "cache")
        pipeline = Pipeline(config=config)
        result = pipeline.run(wav_16k, codec_name="passthrough", bitrate=0.0, output_dir=tmp_path / "out")

        assert result.input_path == wav_16k
        assert result.encoded_path.exists()
        assert result.decoded_path.exists()
        assert result.codec_name == "passthrough"
        assert result.bitrate == 0.0
        assert result.sample_rate == 16000

    def test_run_input_not_found(self, tmp_path: Path) -> None:
        pipeline = Pipeline()
        with pytest.raises(CodecError, match="Input file not found"):
            pipeline.run(tmp_path / "nonexistent.wav", codec_name="passthrough", bitrate=0.0)

    def test_run_unknown_codec(self, wav_16k: Path) -> None:
        pipeline = Pipeline()
        with pytest.raises(CodecError, match="Unknown codec"):
            pipeline.run(wav_16k, codec_name="nonexistent", bitrate=0.0)

    def test_run_batch(self, data_dir: Path, tmp_path: Path) -> None:
        # Generate two WAV files for batch testing
        from audio_codecs_suite.io.audio import generate_test_wav

        f1 = data_dir / "batch_1.wav"
        f2 = data_dir / "batch_2.wav"
        generate_test_wav(f1, sample_rate=8000, duration=0.1)
        generate_test_wav(f2, sample_rate=8000, duration=0.1)

        config = CodecConfig(cache_dir=tmp_path / "cache")
        pipeline = Pipeline(config=config)
        results = pipeline.run_batch(
            input_dir=data_dir,
            codec_name="passthrough",
            bitrate=0.0,
            output_dir=tmp_path / "out",
            pattern="batch_*.wav",
        )

        assert len(results) == 2
        for r in results:
            assert r.decoded_path.exists()

    def test_run_batch_empty_dir(self, tmp_path: Path) -> None:
        empty = tmp_path / "empty"
        empty.mkdir()
        pipeline = Pipeline()
        with pytest.raises(CodecError, match="No WAV files"):
            pipeline.run_batch(empty, codec_name="passthrough", bitrate=0.0)

    def test_run_batch_not_dir(self, tmp_path: Path) -> None:
        not_dir = tmp_path / "file.txt"
        not_dir.write_text("not a dir")
        pipeline = Pipeline()
        with pytest.raises(CodecError, match="Input directory not found"):
            pipeline.run_batch(not_dir, codec_name="passthrough", bitrate=0.0)
