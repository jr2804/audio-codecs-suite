"""Smoke tests for all codecs — encode/decode roundtrip verification.

These tests require the codec reference binaries to be built and installed.
They verify that:
1. The encoder and decoder executables exist and are operational
2. Encode → decode roundtrip produces valid output
3. Output duration matches input within tolerance (~200 ms)
4. All supported bitrates work for each codec

Tests are skipped automatically when binaries are not installed.
Run ``audio-codecs setup --all`` first to build all codecs.

To run only smoke tests:
    pytest tests/test_smoke.py -v

To run with a specific codec:
    pytest tests/test_smoke.py -v -k "amr"
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from audio_codecs_suite.io.audio import read_audio_info

# ── Constants ─────────────────────────────────────────────────────────────

_SIGNAL_DURATION = 2.0  # seconds — short enough for fast tests
_SIGNAL_FREQ = 440.0  # Hz (A4)
_SIGNAL_AMPLITUDE = 0.5

# Decoded output duration must be within this of input
_DURATION_TOLERANCE_SEC = 0.2  # 200 ms


# ── Helpers ───────────────────────────────────────────────────────────────


def _generate_test_signal(
    tmp_path: Path,
    sample_rate: int,
    channels: int = 1,
    duration: float = _SIGNAL_DURATION,
) -> Path:
    """Generate a sine-wave WAV file for testing."""
    path = tmp_path / f"input_{sample_rate}hz_{channels}ch.wav"
    n_samples = int(sample_rate * duration)
    t = np.linspace(0, duration, n_samples, endpoint=False)
    mono = (_SIGNAL_AMPLITUDE * np.sin(2 * np.pi * _SIGNAL_FREQ * t)).astype(np.float64)

    data = mono if channels == 1 else np.column_stack([mono] * channels)

    sf.write(str(path), data, sample_rate)
    return path


def _assert_valid_roundtrip(
    input_path: Path,
    decoded_path: Path,
    tolerance: float = _DURATION_TOLERANCE_SEC,
) -> None:
    """Verify decoded output exists, is valid audio, duration is within tolerance."""
    assert decoded_path.is_file(), f"Decoded output not found: {decoded_path}"

    info_in = read_audio_info(input_path)
    info_out = read_audio_info(decoded_path)

    duration_diff = abs(info_out.duration - info_in.duration)
    assert duration_diff <= tolerance, (
        f"Duration mismatch: input={info_in.duration:.3f}s, "
        f"output={info_out.duration:.3f}s, diff={duration_diff:.3f}s > {tolerance}s"
    )


def _roundtrip_at_bitrate(
    tmp_path: Path,
    codec_cls: type,
    bitrate: float,
    sample_rate: int | None = None,
) -> None:
    """Run encode → decode at the given bitrate and assert valid roundtrip."""
    codec = codec_cls()
    if not codec.is_installed:
        pytest.skip(f"{codec.name} not installed")

    sr = sample_rate or codec.supported_sample_rates[0]
    input_path = _generate_test_signal(tmp_path, sr)

    opts = codec.EncodeOptions(bitrate=bitrate)
    encoded = codec.encode(input_path, opts, tmp_path / f"encoded_{bitrate}.bin")
    assert encoded.is_file(), f"Encode produced no output at {bitrate} kbps"

    decoded = codec.decode(encoded, tmp_path / f"decoded_{bitrate}.wav")
    _assert_valid_roundtrip(input_path, decoded)


# ── Codec imports (lazy to avoid import errors with missing binaries) ─────


def _get_codec(name: str) -> type:
    """Import and return a codec class by name."""
    import_map = {
        "amr": ("audio_codecs_suite.codecs.amr", "AMRCodec"),
        "amr_wb": ("audio_codecs_suite.codecs.amr_wb", "AMRWBCodec"),
        "codec2": ("audio_codecs_suite.codecs.codec2", "Codec2Codec"),
        "evs": ("audio_codecs_suite.codecs.evs", "EVSCodec"),
        "g722": ("audio_codecs_suite.codecs.g722", "G722Codec"),
        "g723": ("audio_codecs_suite.codecs.g723", "G723Codec"),
        "g726": ("audio_codecs_suite.codecs.g726", "G726Codec"),
        "g729": ("audio_codecs_suite.codecs.g729", "G729Codec"),
        "g7291": ("audio_codecs_suite.codecs.g729_1", "G729_1Codec"),
        "lc3": ("audio_codecs_suite.codecs.lc3", "LC3Codec"),
        "lc3plus": ("audio_codecs_suite.codecs.lc3plus", "LC3PlusCodec"),
        "opus": ("audio_codecs_suite.codecs.opus", "OpusCodec"),
        "sbc": ("audio_codecs_suite.codecs.sbc", "SBCCodec"),
    }
    module_path, cls_name = import_map[name]
    import importlib

    module = importlib.import_module(module_path)
    return getattr(module, cls_name)


# ── Default bitrate roundtrip — all codecs ────────────────────────────────

_CODEC_NAMES = [
    "amr",
    "amr_wb",
    "codec2",
    "evs",
    "g722",
    "g723",
    "g726",
    "g729",
    "g7291",
    "lc3",
    "lc3plus",
    "opus",
    "sbc",
]


@pytest.mark.parametrize("codec_name", _CODEC_NAMES)
def test_default_bitrate_roundtrip(tmp_path: Path, codec_name: str) -> None:
    """Each codec: encode → decode at default bitrate, verify output."""
    codec_cls = _get_codec(codec_name)
    codec = codec_cls()
    if not codec.is_installed:
        pytest.skip(f"{codec_name} not installed")

    sr = codec.supported_sample_rates[0]
    input_path = _generate_test_signal(tmp_path / "in", sr)

    opts = codec.EncodeOptions(bitrate=codec.default_bitrate)
    encoded = codec.encode(input_path, opts, tmp_path / "encoded.bin")
    assert encoded.is_file(), f"Encode produced no output for {codec_name}"

    decoded = codec.decode(encoded, tmp_path / "decoded.wav")
    _assert_valid_roundtrip(input_path, decoded)


# ── All-bitrates roundtrip — all codecs ───────────────────────────────────


@pytest.mark.parametrize("codec_name", _CODEC_NAMES)
def test_all_bitrates_roundtrip(tmp_path: Path, codec_name: str) -> None:
    """Each codec: roundtrip at every supported bitrate."""
    codec_cls = _get_codec(codec_name)
    codec = codec_cls()
    if not codec.is_installed:
        pytest.skip(f"{codec_name} not installed")

    sr = codec.supported_sample_rates[0]
    input_path = _generate_test_signal(tmp_path / "in", sr)

    for bitrate in codec.supported_bitrates:
        bitrate_dir = tmp_path / f"br_{bitrate}"
        bitrate_dir.mkdir(exist_ok=True)

        opts = codec.EncodeOptions(bitrate=bitrate)
        encoded = codec.encode(input_path, opts, bitrate_dir / "encoded.bin")
        assert encoded.is_file(), f"{codec_name} encode failed at {bitrate} kbps"

        decoded = codec.decode(encoded, bitrate_dir / "decoded.wav")
        _assert_valid_roundtrip(input_path, decoded)


# ── Multi sample rate roundtrip ───────────────────────────────────────────


@pytest.mark.parametrize("codec_name", _CODEC_NAMES)
def test_multi_sample_rate_roundtrip(tmp_path: Path, codec_name: str) -> None:
    """Codecs with >1 sample rate: roundtrip at each rate."""
    codec_cls = _get_codec(codec_name)
    codec = codec_cls()
    if not codec.is_installed:
        pytest.skip(f"{codec_name} not installed")
    if len(codec.supported_sample_rates) < 2:
        pytest.skip(f"{codec_name} has only one sample rate")

    for sr in codec.supported_sample_rates:
        sr_dir = tmp_path / f"sr_{sr}"
        sr_dir.mkdir(exist_ok=True)

        input_path = _generate_test_signal(sr_dir / "in", sr)
        opts = codec.EncodeOptions(bitrate=codec.default_bitrate)
        encoded = codec.encode(input_path, opts, sr_dir / "encoded.bin")
        decoded = codec.decode(encoded, sr_dir / "decoded.wav")
        _assert_valid_roundtrip(input_path, decoded)


# ── Multi-channel roundtrip (Opus, SBC) ───────────────────────────────────


@pytest.mark.parametrize("channels", [1, 2])
def test_opus_multichannel_roundtrip(tmp_path: Path, channels: int) -> None:
    """Opus multi-channel: roundtrip with 1 and 2 channels."""
    from audio_codecs_suite.codecs.opus import OpusCodec

    codec = OpusCodec()
    if not codec.is_installed:
        pytest.skip("opus not installed")

    sr = 48000
    input_path = _generate_test_signal(tmp_path / "in", sr, channels=channels)
    opts = codec.EncodeOptions(bitrate=64.0)
    encoded = codec.encode(input_path, opts, tmp_path / "encoded.opus")
    decoded = codec.decode(encoded, tmp_path / "decoded.wav")
    _assert_valid_roundtrip(input_path, decoded)


@pytest.mark.parametrize("channels", [1, 2])
def test_sbc_multichannel_roundtrip(tmp_path: Path, channels: int) -> None:
    """SBC multi-channel: roundtrip with 1 and 2 channels."""
    from audio_codecs_suite.codecs.sbc import SBCCodec

    codec = SBCCodec()
    if not codec.is_installed:
        pytest.skip("sbc not installed")

    sr = 44100
    input_path = _generate_test_signal(tmp_path / "in", sr, channels=channels)
    opts = codec.EncodeOptions(bitrate=256.0)
    encoded = codec.encode(input_path, opts, tmp_path / "encoded.sbc")
    decoded = codec.decode(encoded, tmp_path / "decoded.wav")
    _assert_valid_roundtrip(input_path, decoded)


# ── Codec-specific option tests ───────────────────────────────────────────


def test_evs_dtx_roundtrip(tmp_path: Path) -> None:
    """EVS with DTX enabled: roundtrip should still produce valid output."""
    from audio_codecs_suite.codecs.evs import EVSCodec
    from audio_codecs_suite.core.options import EVSEncodeOptions

    codec = EVSCodec()
    if not codec.is_installed:
        pytest.skip("evs not installed")

    sr = 16000
    input_path = _generate_test_signal(tmp_path / "in", sr)
    opts = EVSEncodeOptions(bitrate=24.4, dtx=True)
    encoded = codec.encode(input_path, opts, tmp_path / "encoded.bin")
    decoded = codec.decode(encoded, tmp_path / "decoded.wav")
    _assert_valid_roundtrip(input_path, decoded)


def test_sbc_msbc_roundtrip(tmp_path: Path) -> None:
    """SBC in mSBC mode (Bluetooth HFP speech): roundtrip."""
    from audio_codecs_suite.codecs.sbc import SBCCodec
    from audio_codecs_suite.core.options import SBCEncodeOptions

    codec = SBCCodec()
    if not codec.is_installed:
        pytest.skip("sbc not installed")

    sr = 16000
    input_path = _generate_test_signal(tmp_path / "in", sr, channels=1)
    opts = SBCEncodeOptions(bitrate=128.0, msbc=True)
    encoded = codec.encode(input_path, opts, tmp_path / "encoded.sbc")
    decoded = codec.decode(encoded, tmp_path / "decoded.wav")
    _assert_valid_roundtrip(input_path, decoded)
