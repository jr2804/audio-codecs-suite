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

import dataclasses
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from audio_codecs_suite.codecs.amr import AMRCodec
from audio_codecs_suite.codecs.amr_wb import AMRWBCodec
from audio_codecs_suite.codecs.codec2 import Codec2Codec
from audio_codecs_suite.codecs.evs import EVSCodec
from audio_codecs_suite.codecs.g718 import G718Codec
from audio_codecs_suite.codecs.g719 import G719Codec
from audio_codecs_suite.codecs.g722 import G722Codec
from audio_codecs_suite.codecs.g723 import G723Codec
from audio_codecs_suite.codecs.g726 import G726Codec
from audio_codecs_suite.codecs.g729 import G729Codec
from audio_codecs_suite.codecs.g729_1 import G729_1Codec
from audio_codecs_suite.codecs.g7221 import G7221Codec
from audio_codecs_suite.codecs.imbe import IMBECodec
from audio_codecs_suite.codecs.ivas import IVASCodec
from audio_codecs_suite.codecs.lc3 import LC3Codec
from audio_codecs_suite.codecs.lc3plus import LC3PlusCodec
from audio_codecs_suite.codecs.mp3 import MP3Codec
from audio_codecs_suite.codecs.opus import OpusCodec
from audio_codecs_suite.codecs.sbc import SBCCodec
from audio_codecs_suite.core.codec import ChannelRange, MetadataRequirement
from audio_codecs_suite.core.options import (
    AMREncodeOptions,
    AMRWBEncodeOptions,
    EVSEncodeOptions,
    G723EncodeOptions,
    G726EncodeOptions,
    G729_1EncodeOptions,
    G729EncodeOptions,
    G7221EncodeOptions,
    IVASDecodeOptions,
    IVASEncodeOptions,
    LC3EncodeOptions,
    LC3PlusEncodeOptions,
    MP3EncodeOptions,
    OpusEncodeOptions,
    SBCEncodeOptions,
)
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.exceptions import CodecError
from audio_codecs_suite.io.audio import read_audio_info

# ── Constants ─────────────────────────────────────────────────────────────

_SIGNAL_DURATION = 2.0  # seconds — short enough for fast tests
_SIGNAL_FREQ = 440.0  # Hz (A4)
_SIGNAL_AMPLITUDE = 0.5

# Decoded output duration must be within this of input
_DURATION_TOLERANCE_SEC = 0.2  # 200 ms

_DLL_NOT_FOUND_EXIT = -1073741515  # 0xC0000135 STATUS_DLL_NOT_FOUND


# ── Default bitrate roundtrip — all codecs ────────────────────────────────

_CODEC_NAMES = (
    "amr",
    "amr_wb",
    "codec2",
    "evs",
    "g722",
    "g718",
    "g719",
    "g7221",
    "g723",
    "g726",
    "g729",
    "g7291",
    "imbe",
    "ivas",
    "lc3",
    "lc3plus",
    "mp3",
    "opus",
    "sbc",
)


def _roundtrip_at_bitrate(
    tmp_dir: Path,
    codec_cls: type,
    bitrate: float,
    sample_rate: int | None = None,
) -> None:
    """Run encode → decode at the given bitrate and assert valid roundtrip."""
    codec = codec_cls()
    if not codec.is_installed:
        pytest.skip(f"{codec.name} reference codec not set up; run `audio-codecs setup` first")

    sr = sample_rate or codec.supported_sample_rates[0]
    input_file = _generate_test_signal(tmp_dir, sr)

    opts = codec.EncodeOptions(bitrate=bitrate)
    try:
        encoded = codec.encode(input_file, opts, tmp_dir / f"encoded_{bitrate}.bin")
    except CodecError as exc:
        if _is_dll_not_found(exc):
            pytest.xfail(f"{codec.name}: binary has DLL dependency — rebuild with static linking")
        raise
    assert encoded.is_file(), f"Encode produced no output at {bitrate} kbps"

    try:
        decoded = codec.decode(encoded, tmp_dir / f"decoded_{bitrate}.wav")
    except CodecError as exc:
        if _is_dll_not_found(exc):
            pytest.xfail(f"{codec.name}: binary has DLL dependency — rebuild with static linking")
        raise
    _assert_valid_roundtrip(input_file, decoded)


@pytest.mark.parametrize("codec_name", _CODEC_NAMES)
def test_default_bitrate_roundtrip(tmp_dir: Path, codec_name: str) -> None:
    """Each codec: encode → decode at default bitrate, verify output."""
    codec_cls = _get_codec(codec_name)
    codec = codec_cls()
    if not codec.is_installed:
        pytest.skip(f"{codec_name} reference codec not set up; run `audio-codecs setup` first")

    sr = codec.supported_sample_rates[0]
    input_file = _generate_test_signal(tmp_dir / "in", sr)

    opts = codec.EncodeOptions(bitrate=codec.default_bitrate)
    try:
        encoded = codec.encode(input_file, opts, tmp_dir / "encoded.bin")
    except CodecError as exc:
        if _is_dll_not_found(exc):
            pytest.xfail(f"{codec_name}: binary has DLL dependency — rebuild with static linking")
        raise
    assert encoded.is_file(), f"Encode produced no output for {codec_name}"

    try:
        decoded = codec.decode(encoded, tmp_dir / "decoded.wav")
    except CodecError as exc:
        if _is_dll_not_found(exc):
            pytest.xfail(f"{codec_name}: binary has DLL dependency — rebuild with static linking")
        raise
    _assert_valid_roundtrip(input_file, decoded)


def _is_dll_not_found(exc: CodecError) -> bool:
    """Check if a CodecError was caused by a missing DLL."""
    return f"exit {_DLL_NOT_FOUND_EXIT}" in str(exc)


# ── All-bitrates roundtrip — all codecs ───────────────────────────────────


@pytest.mark.parametrize("codec_name", _CODEC_NAMES)
def test_all_bitrates_roundtrip(tmp_dir: Path, codec_name: str) -> None:
    """Each codec: roundtrip at every valid (bitrate, mode) combination.

    For codecs with ``format_modes`` that declare per-mode ``bitrates``,
    iterate each mode with a representative sample rate and channel count.
    For codecs with sample-rate-dependent bitrate limits but no format_modes
    (LC3plus), iterate each sample rate.
    For others, iterate the flat ``supported_bitrates`` list.
    """
    codec_cls = _get_codec(codec_name)
    codec = codec_cls()
    if not codec.is_installed:
        pytest.skip(f"{codec_name} reference codec not set up; run `audio-codecs setup` first")

    combos = _build_test_combos(codec, codec_name)
    assert combos, f"{codec_name}: no valid (mode, bitrate) combinations to test"

    for mode_name, bitrate, sr, channels in combos:
        opts = _build_roundtrip_opts(codec, codec_name, (mode_name, bitrate, sr, channels))
        bitrate_dir = tmp_dir / f"{mode_name or 'default'}_{bitrate}_{sr}"
        bitrate_dir.mkdir(exist_ok=True)
        input_file = _generate_test_signal(bitrate_dir / "in", sr, channels=channels)

        encoded = codec.encode(input_file, opts, bitrate_dir / "encoded.bin")
        assert encoded.is_file(), f"{codec_name} encode failed at {bitrate} kbps"

        decode_opts = _build_decode_opts(codec, codec_name, (mode_name, bitrate, channels))
        decoded = codec.decode(encoded, bitrate_dir / "decoded.wav", opts=decode_opts)
        _assert_valid_roundtrip(input_file, decoded)


def _build_decode_opts(codec: object, codec_name: str, combo: tuple[str | None, float, int]) -> object | None:
    """Build decode options appropriate for the encode mode."""
    mode_name, bitrate, channels = combo
    if codec_name == "ivas" and mode_name is not None:
        output_conf = _get_output_config_for_format(mode_name, channels)
        return codec.DecodeOptions(output_config=output_conf)  # type: ignore[attr-defined]
    if hasattr(codec.DecodeOptions, "bitrate"):  # type: ignore[attr-defined]
        return codec.DecodeOptions(bitrate=bitrate)  # type: ignore[attr-defined]
    return None


def _build_test_combos(codec: object, codec_name: str) -> list[tuple[str | None, float, int, int]]:
    """Build the list of (mode, bitrate, sample_rate, channels) combos to test."""
    combos: list[tuple[str | None, float, int, int]] = []
    fmt_modes = getattr(codec, "format_modes", ())
    srs = codec.supported_sample_rates  # type: ignore[attr-defined]

    # Codecs with per-mode bitrates: iterate modes with a representative sr/ch.
    if fmt_modes:
        for mode in fmt_modes:
            if mode.bitrates is None:
                continue
            if getattr(mode.metadata, "name", "NONE") == "REQUIRED":
                continue  # metadata-requiring modes can't be auto-tested
            for bitrate in mode.bitrates:
                sr, channels = _representative_sr_ch(codec_name, mode.name, bitrate, srs)
                combos.append((mode.name, bitrate, sr, channels))
        if combos:
            return combos

    # Codecs without format_modes: iterate sample rates for sample-rate-sensitive
    # codecs, else use the first sample rate.
    if codec_name == "lc3plus":
        for sr in srs:
            max_br = codec._MAX_BITRATE_BY_SR.get(sr, 128.0)  # type: ignore[attr-defined]
            for bitrate in codec.supported_bitrates:  # type: ignore[attr-defined]
                if bitrate <= max_br:
                    combos.append((None, bitrate, sr, 1))
        return combos

    # Default: flat bitrate list at first sample rate.
    for bitrate in codec.supported_bitrates:  # type: ignore[attr-defined]
        combos.append((None, bitrate, srs[0], 1))
    return combos


def _representative_sr_ch(codec_name: str, mode_name: str, bitrate: float, srs: tuple[int, ...]) -> tuple[int, int]:
    """Return (sample_rate, channels) for a mode/bitrate combo."""
    # EVS bandwidth ↔ sample rate is fixed: NB=8, WB=16, SWB=32, FB=48.
    evs_sr = {"nb": 8000, "wb": 16000, "swb": 32000, "fb": 48000}.get(mode_name, srs[0])
    # IVAS always uses 48 kHz; channels depend on mode.
    ivas_ch = {"mono": 1, "stereo": 2, "sba": 4, "masa": 2, "mc": 6}.get(mode_name, 1)

    configs: dict[str, tuple[int, int]] = {
        "evs": (evs_sr, 1),
        "g7221": (32000 if mode_name == "14khz" else 16000, 1),
        "ivas": (48000, ivas_ch),
        "sbc": _sbc_sr_ch(mode_name, bitrate, srs),
    }
    return configs.get(codec_name, (srs[0], 1))


def _sbc_sr_ch(mode_name: str, bitrate: float, srs: tuple[int, ...]) -> tuple[int, int]:
    """Return (sample_rate, channels) for an SBC mode/bitrate combo."""
    if mode_name == "msbc":
        return 16000, 1
    if bitrate == 345.0:
        return 48000, 2
    return srs[0], 1


def _build_roundtrip_opts(
    codec: object,
    codec_name: str,
    combo: tuple[str | None, float, int, int],
) -> object:
    """Build encode options for a (mode, bitrate, sr, channels) combo."""
    mode_name, bitrate, sr, channels = combo
    opts_kwargs: dict[str, object] = {"bitrate": bitrate}
    # Only include sample_rate if the option type accepts it.
    if _opts_accepts_field(codec, "sample_rate"):  # type: ignore[arg-type]
        opts_kwargs["sample_rate"] = sr

    if codec_name == "evs":
        bw_map = {"nb": "NB", "wb": "WB", "swb": "SWB", "fb": "FB"}
        if mode_name in bw_map:
            opts_kwargs["max_bandwidth"] = bw_map[mode_name]
        if bitrate == 5.9:
            opts_kwargs["dtx"] = True
    elif codec_name == "ivas":
        if mode_name:
            opts_kwargs["audio_format"] = mode_name
        if bitrate == 5.9:
            opts_kwargs["dtx"] = True
        # SBA needs an explicit HOA order matching channel count.
        if mode_name == "sba":
            opts_kwargs["sba_order"] = {4: 1, 9: 2, 16: 3}.get(channels, 1)
        # MC needs an explicit layout matching channel count.
        if mode_name == "mc":
            opts_kwargs["mc_config"] = {6: "5_1", 8: "7_1", 10: "5_1_4", 12: "7_1_4"}.get(channels, "5_1")
    elif codec_name == "g7221":
        opts_kwargs["bandwidth"] = 14000 if mode_name == "14khz" else 7000
    elif codec_name == "sbc" and mode_name == "msbc":
        opts_kwargs["msbc"] = True

    return codec.EncodeOptions(**opts_kwargs)  # type: ignore[attr-defined]


def _opts_accepts_field(codec: object, field_name: str) -> bool:
    """Check if the codec's EncodeOptions dataclass has a field."""
    fields = dataclasses.fields(codec.EncodeOptions)  # type: ignore[arg-type]
    return any(f.name == field_name for f in fields)


# ── Multi sample rate roundtrip ───────────────────────────────────────────


@pytest.mark.parametrize("codec_name", _CODEC_NAMES)
def test_multi_sample_rate_roundtrip(tmp_dir: Path, codec_name: str) -> None:
    """Codecs with >1 sample rate: roundtrip at each rate."""
    codec_cls = _get_codec(codec_name)
    codec = codec_cls()
    if not codec.is_installed:
        pytest.skip(f"{codec_name} reference codec not set up; run `audio-codecs setup` first")
    if len(codec.supported_sample_rates) < 2:
        pytest.skip(f"{codec_name} has only one sample rate")

    # Some sample rates may not work with the default bitrate
    skip_rates: set[int] = set()
    if codec_name == "g7221":
        # 32kHz only valid with bandwidth=14000 (Annex C); default encode uses bandwidth=7000
        skip_rates = {32000}

    for sr in codec.supported_sample_rates:
        if sr in skip_rates:
            continue

        sr_dir = tmp_dir / f"sr_{sr}"
        sr_dir.mkdir(exist_ok=True)

        input_file = _generate_test_signal(sr_dir / "in", sr)
        opts = codec.EncodeOptions(bitrate=codec.default_bitrate)
        encoded = codec.encode(input_file, opts, sr_dir / "encoded.bin")
        decoded = codec.decode(encoded, sr_dir / "decoded.wav")
        _assert_valid_roundtrip(input_file, decoded)


# ── Codec imports (lazy to avoid import errors with missing binaries) ─────


def _get_codec(name: str) -> type:
    """Import and return a codec class by name."""
    import_map = {
        "amr": AMRCodec,
        "amr_wb": AMRWBCodec,
        "codec2": Codec2Codec,
        "evs": EVSCodec,
        "g722": G722Codec,
        "g718": G718Codec,
        "g719": G719Codec,
        "g7221": G7221Codec,
        "g723": G723Codec,
        "g726": G726Codec,
        "g729": G729Codec,
        "g7291": G729_1Codec,
        "imbe": IMBECodec,
        "ivas": IVASCodec,
        "lc3": LC3Codec,
        "lc3plus": LC3PlusCodec,
        "mp3": MP3Codec,
        "opus": OpusCodec,
        "sbc": SBCCodec,
    }
    return import_map[name]


# ── Multi-channel roundtrip (Opus, SBC) ───────────────────────────────────


@pytest.mark.parametrize("channels", [1, 2])
def test_opus_multichannel_roundtrip(tmp_dir: Path, channels: int) -> None:
    """Opus multi-channel: roundtrip with 1 and 2 channels."""
    codec = OpusCodec()
    if not codec.is_installed:
        pytest.skip("opus reference codec not set up; run `audio-codecs setup` first")

    sr = 48000
    input_file = _generate_test_signal(tmp_dir / "in", sr, channels=channels)
    opts = codec.EncodeOptions(bitrate=64.0)
    encoded = codec.encode(input_file, opts, tmp_dir / "encoded.opus")
    decoded = codec.decode(encoded, tmp_dir / "decoded.wav")
    _assert_valid_roundtrip(input_file, decoded)


@pytest.mark.parametrize("channels", [1, 2])
def test_sbc_multichannel_roundtrip(tmp_dir: Path, channels: int) -> None:
    """SBC multi-channel: roundtrip with 1 and 2 channels."""
    codec = SBCCodec()
    if not codec.is_installed:
        pytest.skip("sbc reference codec not set up; run `audio-codecs setup` first")

    sr = 44100
    input_file = _generate_test_signal(tmp_dir / "in", sr, channels=channels)
    opts = codec.EncodeOptions(bitrate=256.0)
    encoded = codec.encode(input_file, opts, tmp_dir / "encoded.sbc")
    decoded = codec.decode(encoded, tmp_dir / "decoded.wav")
    _assert_valid_roundtrip(input_file, decoded)


# ── Codec-specific option tests ───────────────────────────────────────────


def test_evs_dtx_roundtrip(tmp_dir: Path) -> None:
    """EVS with DTX enabled: roundtrip should still produce valid output."""
    codec = EVSCodec()
    if not codec.is_installed:
        pytest.skip("evs reference codec not set up; run `audio-codecs setup` first")

    sr = 16000
    input_file = _generate_test_signal(tmp_dir / "in", sr)
    opts = EVSEncodeOptions(bitrate=24.4, dtx=True)
    encoded = codec.encode(input_file, opts, tmp_dir / "encoded.bin")
    decoded = codec.decode(encoded, tmp_dir / "decoded.wav")
    _assert_valid_roundtrip(input_file, decoded)


def test_sbc_msbc_roundtrip(tmp_dir: Path) -> None:
    """SBC in mSBC mode (Bluetooth HFP speech): roundtrip."""
    codec = SBCCodec()
    if not codec.is_installed:
        pytest.skip("sbc reference codec not set up; run `audio-codecs setup` first")

    sr = 16000
    input_file = _generate_test_signal(tmp_dir / "in", sr, channels=1)
    opts = SBCEncodeOptions(bitrate=128.0, msbc=True)
    encoded = codec.encode(input_file, opts, tmp_dir / "encoded.sbc")
    decoded = codec.decode(encoded, tmp_dir / "decoded.wav")
    _assert_valid_roundtrip(input_file, decoded)


# ── LC3plus-specific: frame duration variants ─────────────────────────────


@pytest.mark.parametrize("frame_ms", [2.5, 5.0, 7.5, 10.0])
def test_lc3plus_frame_durations(tmp_dir: Path, frame_ms: float) -> None:
    """LC3plus: roundtrip at each supported frame duration."""
    codec = LC3PlusCodec()
    if not codec.is_installed:
        pytest.skip("lc3plus reference codec not set up; run `audio-codecs setup` first")

    sr = 48000
    input_file = _generate_test_signal(tmp_dir / "in", sr)
    opts = LC3PlusEncodeOptions(bitrate=64.0, frame_duration_ms=frame_ms, sample_rate=sr)
    encoded = codec.encode(input_file, opts, tmp_dir / f"encoded_{frame_ms}ms.lc3")
    decoded = codec.decode(encoded, tmp_dir / f"decoded_{frame_ms}ms.wav")
    _assert_valid_roundtrip(input_file, decoded)


@pytest.mark.parametrize("frame_ms", [1.25])
def test_lc3plus_short_frame_durations(tmp_dir: Path, frame_ms: float) -> None:
    """LC3plus: roundtrip at 1.25ms frame (high bitrate only)."""
    codec = LC3PlusCodec()
    if not codec.is_installed:
        pytest.skip("lc3plus reference codec not set up; run `audio-codecs setup` first")

    sr = 48000
    input_file = _generate_test_signal(tmp_dir / "in", sr)
    # 1.25ms frame — use max supported bitrate
    opts = LC3PlusEncodeOptions(bitrate=128.0, frame_duration_ms=frame_ms, sample_rate=sr)
    encoded = codec.encode(input_file, opts, tmp_dir / f"encoded_{frame_ms}ms.lc3")
    decoded = codec.decode(encoded, tmp_dir / f"decoded_{frame_ms}ms.wav")
    _assert_valid_roundtrip(input_file, decoded)


@pytest.mark.parametrize(
    ("bitrate", "sr"),
    [
        (16.0, 8000),
        (24.0, 8000),
        (32.0, 16000),
        (48.0, 16000),
        (64.0, 48000),
        (96.0, 48000),
        (128.0, 48000),
    ],
)
def test_lc3plus_bitrate_sample_rate_combos(
    tmp_dir: Path,
    bitrate: float,
    sr: int,
) -> None:
    """LC3plus: roundtrip at representative bitrate × sample-rate combos."""
    codec = LC3PlusCodec()
    if not codec.is_installed:
        pytest.skip("lc3plus reference codec not set up; run `audio-codecs setup` first")

    input_file = _generate_test_signal(tmp_dir / "in", sr)
    opts = LC3PlusEncodeOptions(bitrate=bitrate, sample_rate=sr)
    encoded = codec.encode(input_file, opts, tmp_dir / "encoded.lc3")
    decoded = codec.decode(encoded, tmp_dir / "decoded.wav")
    _assert_valid_roundtrip(input_file, decoded, tolerance=0.3)


# ── LC3-specific: sample rate × bitrate combos ────────────────────────────


@pytest.mark.parametrize(
    ("bitrate", "sr"),
    [
        (16.0, 8000),
        (32.0, 16000),
        (64.0, 24000),
        (96.0, 32000),
        (128.0, 48000),
        (256.0, 48000),
    ],
)
def test_lc3_bitrate_sample_rate_combos(
    tmp_dir: Path,
    bitrate: float,
    sr: int,
) -> None:
    """LC3: roundtrip at representative bitrate × sample-rate combos."""
    codec = LC3Codec()
    if not codec.is_installed:
        pytest.skip("lc3 reference codec not set up; run `audio-codecs setup` first")

    input_file = _generate_test_signal(tmp_dir / "in", sr)
    opts = LC3EncodeOptions(bitrate=bitrate)
    encoded = codec.encode(input_file, opts, tmp_dir / "encoded.bin")
    decoded = codec.decode(encoded, tmp_dir / "decoded.wav")
    _assert_valid_roundtrip(input_file, decoded)


# ── EVS-specific: bandwidth modes ─────────────────────────────────────────


@pytest.mark.parametrize(
    ("bandwidth", "bitrate"),
    [
        ("NB", 13.2),
        ("WB", 24.4),
        ("SWB", 48.0),
        ("FB", 96.0),
    ],
)
def test_evs_bandwidth_modes(tmp_dir: Path, bandwidth: str, bitrate: float) -> None:
    """EVS: roundtrip with each audio bandwidth mode at a compatible bitrate."""
    codec = EVSCodec()
    if not codec.is_installed:
        pytest.skip("evs reference codec not set up; run `audio-codecs setup` first")

    sr = 48000
    input_file = _generate_test_signal(tmp_dir / "in", sr)
    opts = EVSEncodeOptions(bitrate=bitrate, max_bandwidth=bandwidth, sample_rate=sr)
    encoded = codec.encode(input_file, opts, tmp_dir / f"encoded_{bandwidth}.bin")
    decoded = codec.decode(encoded, tmp_dir / f"decoded_{bandwidth}.wav")
    _assert_valid_roundtrip(input_file, decoded, tolerance=0.3)


# ── AMR/AMR-WB: all modes ────────────────────────────────────────────────


@pytest.mark.parametrize(
    "bitrate",
    [4.75, 5.15, 5.90, 6.70, 7.40, 7.95, 10.2, 12.2],
)
def test_amr_all_modes(tmp_dir: Path, bitrate: float) -> None:
    """AMR: roundtrip at every AMR mode."""
    codec = AMRCodec()
    if not codec.is_installed:
        pytest.skip("amr reference codec not set up; run `audio-codecs setup` first")

    sr = 8000
    input_file = _generate_test_signal(tmp_dir / "in", sr)
    opts = AMREncodeOptions(bitrate=bitrate)
    encoded = codec.encode(input_file, opts, tmp_dir / "encoded.amr")
    decoded = codec.decode(encoded, tmp_dir / "decoded.wav")
    _assert_valid_roundtrip(input_file, decoded)


@pytest.mark.parametrize(
    "bitrate",
    [6.6, 8.85, 12.65, 14.25, 15.85, 18.25, 19.85, 23.05, 23.85],
)
def test_amr_wb_all_modes(tmp_dir: Path, bitrate: float) -> None:
    """AMR-WB: roundtrip at every AMR-WB mode."""
    codec = AMRWBCodec()
    if not codec.is_installed:
        pytest.skip("amr-wb reference codec not set up; run `audio-codecs setup` first")

    sr = 16000
    input_file = _generate_test_signal(tmp_dir / "in", sr)
    opts = AMRWBEncodeOptions(bitrate=bitrate)
    encoded = codec.encode(input_file, opts, tmp_dir / "encoded.amr")
    decoded = codec.decode(encoded, tmp_dir / "decoded.wav")
    _assert_valid_roundtrip(input_file, decoded)


# ── G.726: all ADPCM rates ────────────────────────────────────────────────


@pytest.mark.parametrize("bitrate", [16.0, 24.0, 32.0, 40.0])
def test_g726_all_rates(tmp_dir: Path, bitrate: float) -> None:
    """G.726: roundtrip at each ADPCM rate."""
    codec = G726Codec()
    if not codec.is_installed:
        pytest.skip("g726 reference codec not set up; run `audio-codecs setup` first")

    sr = 8000
    input_file = _generate_test_signal(tmp_dir / "in", sr)
    opts = G726EncodeOptions(bitrate=bitrate)
    encoded = codec.encode(input_file, opts, tmp_dir / "encoded.bin")
    decoded = codec.decode(encoded, tmp_dir / "decoded.wav")
    _assert_valid_roundtrip(input_file, decoded)


# ── G.723.1: both modes ──────────────────────────────────────────────────


@pytest.mark.parametrize("bitrate", [5.3, 6.3])
def test_g723_all_modes(tmp_dir: Path, bitrate: float) -> None:
    """G.723.1: roundtrip at ACELP (5.3) and MP-MLQ (6.3) modes."""
    codec = G723Codec()
    if not codec.is_installed:
        pytest.skip("g723 reference codec not set up; run `audio-codecs setup` first")

    sr = 8000
    input_file = _generate_test_signal(tmp_dir / "in", sr)
    opts = G723EncodeOptions(bitrate=bitrate)
    encoded = codec.encode(input_file, opts, tmp_dir / "encoded.g723")
    decoded = codec.decode(encoded, tmp_dir / "decoded.wav")
    _assert_valid_roundtrip(input_file, decoded)


# ─── Smoke tests for codec capability metadata ────────────────────────────
# These tests verify that the new ChannelRange, FormatMode, and MetadataRequirement
# metadata is correctly annotated and functional.


def test_all_codecs_have_channel_metadata() -> None:
    """Verify all codecs declare channel constraints."""
    for name in registry.list_names():
        codec = registry.get(name)
        assert hasattr(codec, "channels"), f"{name} missing channels attribute"
        assert isinstance(codec.channels, ChannelRange), f"{name}.channels is not ChannelRange"


def test_all_codecs_have_format_modes() -> None:
    """Verify all codecs declare format_modes (may be empty)."""
    for name in registry.list_names():
        codec = registry.get(name)
        assert hasattr(codec, "format_modes"), f"{name} missing format_modes attribute"
        assert isinstance(codec.format_modes, tuple), f"{name}.format_modes is not tuple"


@pytest.mark.parametrize(
    ("codec_name", "expected_modes"),
    [
        ("evs", ["nb", "wb", "swb", "fb", "amr_wb_io"]),
        ("opus", ["mono", "stereo", "multi"]),
        ("sbc", ["sbc", "msbc"]),
        ("ivas", ["mono", "stereo", "ism", "sba", "masa", "mc", "ism_sba", "ism_masa"]),
    ],
)
def test_codec_format_mode_names(codec_name: str, expected_modes: list[str]) -> None:
    """Verify codecs have expected format mode names."""
    codec = registry.get(codec_name)
    actual_modes = [fm.name for fm in codec.format_modes]
    for mode in expected_modes:
        assert mode in actual_modes, f"{codec_name} missing mode '{mode}'"


@pytest.mark.parametrize(
    ("codec_name", "mode_name", "expected_channels"),
    [
        ("opus", "mono", ChannelRange(1, 1)),
        ("opus", "stereo", ChannelRange(2, 2)),
        ("opus", "multi", ChannelRange(3, 255)),
        ("sbc", "msbc", ChannelRange(1, 1)),
        ("ivas", "mono", ChannelRange(1, 1)),
        ("ivas", "stereo", ChannelRange(2, 2)),
        ("ivas", "ism", ChannelRange(1, 4)),
        ("ivas", "sba", ChannelRange(4, 16)),
        ("ivas", "mc", ChannelRange(6, 12)),
    ],
)
def test_format_mode_channel_constraints(codec_name: str, mode_name: str, expected_channels: ChannelRange) -> None:
    """Verify format modes declare correct channel constraints."""
    codec = registry.get(codec_name)
    mode = codec.get_format_mode(mode_name)
    assert mode is not None, f"{codec_name} missing mode '{mode_name}'"
    assert mode.channels == expected_channels, f"{codec_name}.{mode_name} channels {mode.channels} != {expected_channels}"


@pytest.mark.parametrize(
    ("codec_name", "mode_name", "expected_metadata"),
    [
        ("ivas", "ism", MetadataRequirement.REQUIRED),
        ("ivas", "masa", MetadataRequirement.REQUIRED),
        ("ivas", "ism_sba", MetadataRequirement.REQUIRED),
        ("ivas", "ism_masa", MetadataRequirement.REQUIRED),
        ("ivas", "mono", MetadataRequirement.NONE),
        ("ivas", "stereo", MetadataRequirement.NONE),
        ("ivas", "sba", MetadataRequirement.NONE),
        ("ivas", "mc", MetadataRequirement.NONE),
    ],
)
def test_format_mode_metadata_requirements(codec_name: str, mode_name: str, expected_metadata: MetadataRequirement) -> None:
    """Verify format modes declare correct metadata requirements."""
    codec = registry.get(codec_name)
    mode = codec.get_format_mode(mode_name)
    assert mode is not None, f"{codec_name} missing mode '{mode_name}'"
    assert mode.metadata == expected_metadata, f"{codec_name}.{mode_name} metadata {mode.metadata} != {expected_metadata}"


# ── G.729: fixed 8kbps ───────────────────────────────────────────────────


def test_g729_roundtrip(tmp_dir: Path) -> None:
    """G.729: roundtrip at fixed 8 kbps."""
    codec = G729Codec()
    if not codec.is_installed:
        pytest.skip("g729 reference codec not set up; run `audio-codecs setup` first")

    sr = 8000
    input_file = _generate_test_signal(tmp_dir / "in", sr)
    opts = G729EncodeOptions(bitrate=8.0)
    encoded = codec.encode(input_file, opts, tmp_dir / "encoded.g729")
    decoded = codec.decode(encoded, tmp_dir / "decoded.wav")
    _assert_valid_roundtrip(input_file, decoded)


# ── G.729.1: variable rates ──────────────────────────────────────────────


@pytest.mark.parametrize("bitrate", [8.0, 12.0, 14.0, 16.0, 20.0, 32.0])
def test_g7291_all_rates(tmp_dir: Path, bitrate: float) -> None:
    """G.729.1: roundtrip at representative bitrates."""
    codec = G729_1Codec()
    if not codec.is_installed:
        pytest.skip("g7291 reference codec not set up; run `audio-codecs setup` first")

    sr = 16000
    input_file = _generate_test_signal(tmp_dir / "in", sr)
    opts = G729_1EncodeOptions(bitrate=bitrate)
    encoded = codec.encode(input_file, opts, tmp_dir / "encoded.g7291")
    decoded = codec.decode(encoded, tmp_dir / "decoded.wav")
    _assert_valid_roundtrip(input_file, decoded)


# ── Opus: all bitrates ──────────────────────────────────────────────────


@pytest.mark.parametrize("bitrate", [6.0, 16.0, 32.0, 64.0, 128.0, 256.0])
def test_opus_all_bitrates(tmp_dir: Path, bitrate: float) -> None:
    """Opus: roundtrip at representative bitrates."""
    codec = OpusCodec()
    if not codec.is_installed:
        pytest.skip("opus reference codec not set up; run `audio-codecs setup` first")

    sr = 48000
    input_file = _generate_test_signal(tmp_dir / "in", sr, channels=1)
    opts = OpusEncodeOptions(bitrate=bitrate)
    encoded = codec.encode(input_file, opts, tmp_dir / "encoded.opus")
    decoded = codec.decode(encoded, tmp_dir / "decoded.wav")
    _assert_valid_roundtrip(input_file, decoded)


# ── Opus: channel sweep (same-format) ───────────────────────────────────
# Note: opusenc/opusdec support up to 255 channels, but opusdec defaults to
# stereo output unless channel mapping is explicitly configured. We test 1-2
# channels which is the guaranteed common case.


@pytest.mark.parametrize("channels", [1, 2])
def test_opus_channel_sweep_same_format(tmp_dir: Path, channels: int) -> None:
    """Opus: roundtrip with various channel counts, all bitrates."""
    codec = OpusCodec()
    if not codec.is_installed:
        pytest.skip("opus reference codec not set up; run `audio-codecs setup` first")

    sr = 48000
    input_file = _generate_test_signal(tmp_dir / "in", sr, channels=channels)

    for bitrate in codec.supported_bitrates[:3]:  # Sample: first 3 bitrates
        opts = OpusEncodeOptions(bitrate=bitrate)
        encoded = codec.encode(input_file, opts, tmp_dir / f"enc_{bitrate}.opus")
        decoded = codec.decode(encoded, tmp_dir / f"dec_{bitrate}.wav")
        _assert_valid_roundtrip(input_file, decoded)
        _assert_channel_count(decoded, channels)


# ── SBC: channel sweep (same-format) ────────────────────────────────────


@pytest.mark.parametrize("channels", [1, 2])
def test_sbc_channel_sweep_same_format(tmp_dir: Path, channels: int) -> None:
    """SBC: roundtrip with 1-2 channels, all bitrates."""
    codec = SBCCodec()
    if not codec.is_installed:
        pytest.skip("sbc reference codec not set up; run `audio-codecs setup` first")

    sr = 44100
    input_file = _generate_test_signal(tmp_dir / "in", sr, channels=channels)

    for bitrate in [128.0, 256.0]:  # Representative bitrates
        opts = SBCEncodeOptions(bitrate=bitrate)
        encoded = codec.encode(input_file, opts, tmp_dir / f"enc_{bitrate}.sbc")
        decoded = codec.decode(encoded, tmp_dir / f"dec_{bitrate}.wav")
        _assert_valid_roundtrip(input_file, decoded)
        _assert_channel_count(decoded, channels)


# ── IVAS: same-format roundtrips (no metadata required) ───────────────
# Note: ISM, MASA, ISM-SBA, ISM-MASA require metadata files - tested separately.
# Mono, Stereo, SBA, MC do not require metadata and are tested here.


@pytest.mark.parametrize(
    ("format_mode", "channels", "bitrate"),
    [
        # Mono: valid EVS bitrates in kbps
        ("mono", 1, 13.2),
        ("mono", 1, 24.4),
        # Stereo: valid stereo bitrates in kbps
        ("stereo", 2, 24.4),
        ("stereo", 2, 64.0),
        # SBA: valid immersive bitrates in kbps
        ("sba", 4, 64.0),
        ("sba", 9, 128.0),
        ("sba", 16, 256.0),
        # MC: valid immersive bitrates in kbps
        ("mc", 6, 64.0),
        ("mc", 8, 128.0),
        ("mc", 10, 256.0),
        ("mc", 12, 256.0),
    ],
)
def test_ivas_same_format_roundtrip(tmp_dir: Path, format_mode: str, channels: int, bitrate: float) -> None:
    """IVAS: mono/stereo/sba/mc same-format roundtrip."""
    codec = IVASCodec()
    if not codec.is_installed:
        pytest.skip("ivas reference codec not set up; run `audio-codecs setup` first")

    sr = 48000
    input_file = _generate_test_signal(tmp_dir / "in", sr, channels=channels)

    # Build encode options with format-specific channel configuration
    if format_mode == "sba":
        # Map channels to HOA order: 4->1, 9->2, 16->3
        order_map = {4: 1, 9: 2, 16: 3}
        opts = IVASEncodeOptions(bitrate=bitrate, audio_format=format_mode, sba_order=order_map[channels])
    elif format_mode == "mc":
        # Map channels to MC config
        config_map = {6: "5_1", 8: "7_1", 10: "5_1_4", 12: "7_1_4"}
        opts = IVASEncodeOptions(bitrate=bitrate, audio_format=format_mode, mc_config=config_map[channels])
    else:
        opts = IVASEncodeOptions(bitrate=bitrate, audio_format=format_mode)

    encoded = codec.encode(input_file, opts, tmp_dir / f"enc_{format_mode}_{bitrate}.ivas")
    # Same-format decode: output config matches input format
    output_conf = _get_output_config_for_format(format_mode, channels)
    decode_opts = IVASDecodeOptions(output_config=output_conf)
    decoded = codec.decode(encoded, tmp_dir / f"dec_{format_mode}_{bitrate}.wav", opts=decode_opts)
    _assert_valid_roundtrip(input_file, decoded)
    _assert_channel_count(decoded, channels)


# ─── Multi-channel codec roundtrip tests ────────────────────────────────
# These verify that channel counts are correctly handled per format mode.
# Same-format roundtrips: all valid bitrates tested.
# Cross-format decoding: default bitrate only (separate test suites cover
# full cross-format matrix).


def _assert_channel_count(wav_file: Path, expected_channels: int) -> None:
    """Verify WAV file has expected channel count."""
    info = sf.info(str(wav_file))
    assert info.channels == expected_channels, f"Expected {expected_channels} channels, got {info.channels} in {wav_file}"


def _get_output_config_for_format(fmt: str, channels: int) -> str:
    """Map format mode to appropriate output config for same-format decode."""
    # Map SBA channel count to HOA order
    if fmt == "sba":
        mapping = {4: "FOA", 9: "HOA2", 16: "HOA3"}
        return mapping.get(channels, "HOA3")

    # Map MC channel count to layout
    if fmt == "mc":
        mapping = {
            6: "5_1",
            8: "7_1",
            10: "5_1_4",
            12: "7_1_4",
        }
        return mapping.get(channels, "STEREO")

    # Direct mappings
    direct_map = {
        "mono": "MONO",
        "stereo": "STEREO",
    }
    return direct_map.get(fmt, "STEREO")


# ── IVAS: cross-format decoding (default bitrate only) ────────────────────
# These test decoding to different output configs than the source format.
# Full cross-format matrix tested in separate IVAS test suite.


@pytest.mark.parametrize(
    ("enc_format", "enc_channels", "output_config"),
    [
        # Stereo source -> various outputs
        ("stereo", 2, "STEREO"),
        ("stereo", 2, "BINAURAL"),
        # SBA source -> various outputs
        ("sba", 4, "FOA"),
        ("sba", 4, "BINAURAL"),
        # MC source -> various outputs
        ("mc", 6, "5_1"),
        ("mc", 6, "BINAURAL"),
    ],
)
def test_ivas_cross_format_decode(tmp_dir: Path, enc_format: str, enc_channels: int, output_config: str) -> None:
    """IVAS: cross-format decoding at default bitrate."""
    codec = IVASCodec()
    if not codec.is_installed:
        pytest.skip("ivas reference codec not set up; run `audio-codecs setup` first")

    sr = 48000
    input_file = _generate_test_signal(tmp_dir / "in", sr, channels=enc_channels)

    # Build encode options with format-specific channel configuration
    if enc_format == "sba":
        # Map channels to HOA order: 4->1
        opts = IVASEncodeOptions(bitrate=64.0, audio_format=enc_format, sba_order=1)
    elif enc_format == "mc":
        # Map channels to MC config
        opts = IVASEncodeOptions(bitrate=64.0, audio_format=enc_format, mc_config="5_1")
    else:
        # Use default bitrate for cross-format tests (in kbps)
        opts = IVASEncodeOptions(bitrate=64.0, audio_format=enc_format)

    encoded = codec.encode(input_file, opts, tmp_dir / f"enc_{enc_format}.ivas")
    # Decode to different output format
    decode_opts = IVASDecodeOptions(output_config=output_config)
    decoded = codec.decode(
        encoded,
        tmp_dir / f"dec_{enc_format}_to_{output_config}.wav",
        opts=decode_opts,
    )
    # Verify output exists and has valid WAV format
    assert decoded.is_file()
    info = sf.info(str(decoded))
    assert info.duration > 0


# ── Channel validation: invalid counts should fail gracefully ─────────────


def test_opus_rejects_invalid_channels(tmp_dir: Path) -> None:
    """Opus should fail gracefully with 0 or >255 channels."""
    # Note: This tests the validation layer, not necessarily the codec binary
    codec = OpusCodec()
    assert not codec.supports_channel_count(0)
    assert not codec.supports_channel_count(256)
    assert codec.supports_channel_count(255)


# ── G.722.1: 7 kHz and 14 kHz Annex C modes ───────────────────────────────


@pytest.mark.parametrize(
    ("bandwidth", "bitrate"),
    [
        (7000, 24.0),
        (7000, 32.0),
        (14000, 24.0),
        (14000, 32.0),
        (14000, 48.0),
    ],
)
def test_g7221_all_modes(tmp_dir: Path, bandwidth: int, bitrate: float) -> None:
    """G.722.1: roundtrip at each bandwidth × bitrate combo."""
    codec = G7221Codec()
    if not codec.is_installed:
        pytest.skip("g7221 reference codec not set up; run `audio-codecs setup` first")

    sr = 16000 if bandwidth == 7000 else 32000
    input_file = _generate_test_signal(tmp_dir / "in", sr)
    opts = G7221EncodeOptions(bitrate=bitrate, bandwidth=bandwidth)
    encoded = codec.encode(input_file, opts, tmp_dir / f"encoded_{bandwidth}_{bitrate}.pak")
    assert encoded.is_file(), f"Encode failed at bandwidth={bandwidth}, bitrate={bitrate}"

    decoded = codec.decode(encoded, tmp_dir / "decoded.wav")
    _assert_valid_roundtrip(input_file, decoded)


# ── MP3: bitrate, mode, sample rate combos ─────────────────────────────────


@pytest.mark.parametrize("bitrate", [128.0, 192.0, 256.0, 320.0])
def test_mp3_all_common_bitrates(tmp_dir: Path, bitrate: float) -> None:
    """MP3: roundtrip at common encoding bitrates."""
    codec = MP3Codec()
    if not codec.is_installed:
        pytest.skip("mp3 reference codec not set up; run `audio-codecs setup` first")

    sr = 44100
    input_file = _generate_test_signal(tmp_dir / "in", sr)
    opts = MP3EncodeOptions(bitrate=bitrate)
    encoded = codec.encode(input_file, opts, tmp_dir / f"encoded_{bitrate}.mp3")
    assert encoded.is_file(), f"MP3 encode failed at {bitrate} kbps"

    decoded = codec.decode(encoded, tmp_dir / "decoded.wav")
    _assert_valid_roundtrip(input_file, decoded)


@pytest.mark.parametrize("mode", ["j", "s", "m"])
def test_mp3_channel_modes(tmp_dir: Path, mode: str) -> None:
    """MP3: roundtrip in joint-stereo, stereo, and mono modes."""
    codec = MP3Codec()
    if not codec.is_installed:
        pytest.skip("mp3 reference codec not set up; run `audio-codecs setup` first")

    sr = 44100
    input_file = _generate_test_signal(tmp_dir / "in", sr)
    opts = MP3EncodeOptions(bitrate=128.0, mode=mode)
    encoded = codec.encode(input_file, opts, tmp_dir / f"encoded_{mode}.mp3")
    decoded = codec.decode(encoded, tmp_dir / "decoded.wav")
    _assert_valid_roundtrip(input_file, decoded)


@pytest.mark.parametrize(
    "sr",
    [8000, 16000, 44100, 48000],
)
def test_mp3_sample_rate_roundtrip(tmp_dir: Path, sr: int) -> None:
    """MP3: roundtrip at representative sample rates."""
    codec = MP3Codec()
    if not codec.is_installed:
        pytest.skip("mp3 reference codec not set up; run `audio-codecs setup` first")

    input_file = _generate_test_signal(tmp_dir / "in", sr)
    opts = MP3EncodeOptions(bitrate=128.0, sample_rate=sr)
    encoded = codec.encode(input_file, opts, tmp_dir / f"encoded_{sr}.mp3")
    decoded = codec.decode(encoded, tmp_dir / "decoded.wav")
    _assert_valid_roundtrip(input_file, decoded)


@pytest.mark.parametrize("channels", [1, 2])
def test_mp3_multichannel_roundtrip(tmp_dir: Path, channels: int) -> None:
    """MP3: roundtrip with mono and stereo input."""
    codec = MP3Codec()
    if not codec.is_installed:
        pytest.skip("mp3 reference codec not set up; run `audio-codecs setup` first")

    sr = 44100
    input_file = _generate_test_signal(tmp_dir / "in", sr, channels=channels)
    opts = MP3EncodeOptions(bitrate=128.0)
    encoded = codec.encode(input_file, opts, tmp_dir / "encoded.mp3")
    decoded = codec.decode(encoded, tmp_dir / "decoded.wav")
    _assert_valid_roundtrip(input_file, decoded)


# ── Helpers ───────────────────────────────────────────────────────────────


def _generate_test_signal(
    tmp_dir: Path,
    sample_rate: int,
    channels: int = 1,
    duration: float = _SIGNAL_DURATION,
) -> Path:
    """Generate a sine-wave WAV file for testing."""
    path = tmp_dir / f"input_{sample_rate}hz_{channels}ch.wav"
    path.parent.mkdir(parents=True, exist_ok=True)
    n_samples = int(sample_rate * duration)
    t = np.linspace(0, duration, n_samples, endpoint=False)
    mono = (_SIGNAL_AMPLITUDE * np.sin(2 * np.pi * _SIGNAL_FREQ * t)).astype(np.float64)

    data = mono if channels == 1 else np.column_stack([mono] * channels)

    sf.write(str(path), data, sample_rate)
    return path


def _assert_valid_roundtrip(
    input_file: Path,
    decoded_file: Path,
    tolerance: float = _DURATION_TOLERANCE_SEC,
) -> None:
    """Verify decoded output exists, is valid audio, duration is within tolerance."""
    assert decoded_file.is_file(), f"Decoded output not found: {decoded_file}"

    info_in = read_audio_info(input_file)
    info_out = read_audio_info(decoded_file)

    duration_diff = abs(info_out.duration - info_in.duration)
    assert duration_diff <= tolerance, (
        f"Duration mismatch: input={info_in.duration:.3f}s, output={info_out.duration:.3f}s, diff={duration_diff:.3f}s > {tolerance}s"
    )
