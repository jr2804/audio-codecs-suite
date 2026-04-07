"""Integration tests for AMR end-to-end encode/decode.

These tests require the AMR reference codec to be built.
They are marked with @pytest.mark.integration so they can be
skipped in environments without network or build tools.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from audio_codecs_suite.codecs.amr import AMRCodec
from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.options import AMREncodeOptions
from audio_codecs_suite.core.pipeline import Pipeline
from audio_codecs_suite.io.audio import generate_test_wav, read_audio_info


@pytest.fixture
def amr_nb_installed() -> bool:
    """Check if AMR reference codec is built."""
    return AMRCodec().is_installed


@pytest.fixture
def wav_8k_1s(tmp_path: Path) -> Path:
    """Generate a 1-second 8 kHz test WAV."""
    path = tmp_path / "test_8k_1s.wav"
    generate_test_wav(path, frequency=440, duration=1.0, sample_rate=8000)
    return path


@pytest.fixture
def wav_8k_short(tmp_path: Path) -> Path:
    """Generate a short 0.2s 8 kHz test WAV."""
    path = tmp_path / "test_8k_short.wav"
    generate_test_wav(path, frequency=1000, duration=0.2, sample_rate=8000)
    return path


@pytest.mark.skipif(
    not AMRCodec().is_installed,
    reason="AMR reference codec not built",
)
class TestAMRNBIntegration:
    """Integration tests for AMR encode/decode with real reference codec."""

    def test_encode_produces_output(self, wav_8k_1s: Path, tmp_path: Path) -> None:
        codec = AMRCodec(config=CodecConfig(temp_dir=tmp_path / "tmp"))
        encoded = codec.encode(wav_8k_1s, AMREncodeOptions(bitrate=12.2), tmp_path / "test.amr")
        assert encoded.is_file()
        assert encoded.stat().st_size > 0

    def test_decode_produces_wav(self, wav_8k_1s: Path, tmp_path: Path) -> None:
        codec = AMRCodec(config=CodecConfig(temp_dir=tmp_path / "tmp"))
        encoded = codec.encode(wav_8k_1s, AMREncodeOptions(bitrate=12.2), tmp_path / "test.amr")
        decoded = codec.decode(encoded, tmp_path / "decoded.wav")
        assert decoded.is_file()
        info = read_audio_info(decoded)
        assert info.sample_rate == 8000
        assert info.channels == 1

    def test_roundtrip_preserves_duration(self, wav_8k_1s: Path, tmp_path: Path) -> None:
        codec = AMRCodec(config=CodecConfig(temp_dir=tmp_path / "tmp"))
        encoded = codec.encode(wav_8k_1s, AMREncodeOptions(bitrate=12.2), tmp_path / "test.amr")
        decoded = codec.decode(encoded, tmp_path / "decoded.wav")
        info_in = read_audio_info(wav_8k_1s)
        info_out = read_audio_info(decoded)
        # Duration should be approximately preserved (within 25ms = 1 frame)
        assert info_out.duration == pytest.approx(info_in.duration, abs=0.025)

    def test_encode_all_bitrates(self, wav_8k_short: Path, tmp_path: Path) -> None:
        codec = AMRCodec(config=CodecConfig(temp_dir=tmp_path / "tmp"))
        for bitrate in AMRCodec.supported_bitrates:
            encoded = codec.encode(
                wav_8k_short, bitrate, tmp_path / f"test_{bitrate}.amr"
            )
            assert encoded.is_file(), f"Encoding at {bitrate} kbps produced no output"

    def test_pipeline_with_amr_nb(self, wav_8k_1s: Path, tmp_path: Path) -> None:
        config = CodecConfig(temp_dir=tmp_path / "tmp")
        pipeline = Pipeline(config=config)
        result = pipeline.run(
            wav_8k_1s,
            codec_name="amr",
            bitrate=12.2,
            output_dir=tmp_path / "output",
        )
        assert result.encoded_path.is_file()
        assert result.decoded_path.is_file()
        assert result.codec_name == "amr"
        assert result.bitrate == 12.2
        assert result.sample_rate == 8000

    def test_different_bitrates_produce_different_decoded_output(self, wav_8k_1s: Path, tmp_path: Path) -> None:
        codec = AMRCodec(config=CodecConfig(temp_dir=tmp_path / "tmp"))
        encoded_low = codec.encode(wav_8k_1s, AMREncodeOptions(bitrate=4.75), tmp_path / "low.amr")
        encoded_high = codec.encode(wav_8k_1s, AMREncodeOptions(bitrate=12.2), tmp_path / "high.amr")
        decoded_low = codec.decode(encoded_low, tmp_path / "decoded_low.wav")
        decoded_high = codec.decode(encoded_high, tmp_path / "decoded_high.wav")

        import soundfile as sf
        samples_low, _ = sf.read(str(decoded_low))
        samples_high, _ = sf.read(str(decoded_high))

        # Different bitrates should produce different decoded signals
        assert not np.allclose(samples_low, samples_high, atol=1e-6)
