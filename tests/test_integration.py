"""End-to-end integration tests for all codecs.

These tests run the actual reference encoder/decoder executables.
Each codec must have at least one test covering:
1. encode produces output
2. decode produces output
3. roundtrip preserves signal duration
4. all supported bitrates work

Skipped if the codec binaries are not installed.
"""

from __future__ import annotations

from pathlib import Path

import pytest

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
from audio_codecs_suite.codecs.lc3 import LC3Codec
from audio_codecs_suite.codecs.lc3plus import LC3PlusCodec
from audio_codecs_suite.codecs.mp3 import MP3Codec
from audio_codecs_suite.codecs.opus import OpusCodec
from audio_codecs_suite.codecs.passthrough import PassthroughCodec
from audio_codecs_suite.codecs.sbc import SBCCodec
from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.options import (
    AMREncodeOptions,
    AMRWBEncodeOptions,
    Codec2EncodeOptions,
    EVSEncodeOptions,
    G718EncodeOptions,
    G719EncodeOptions,
    G722EncodeOptions,
    G723EncodeOptions,
    G726EncodeOptions,
    G729_1EncodeOptions,
    G729EncodeOptions,
    G7221EncodeOptions,
    LC3EncodeOptions,
    LC3PlusEncodeOptions,
    MP3EncodeOptions,
    OpusEncodeOptions,
    SBCEncodeOptions,
)
from audio_codecs_suite.io.audio import generate_test_wav, read_audio_info

# ── All registered codecs with config ─────────────────────────────────────

_CODEC_TABLE: list[dict] = [
    {"cls": AMRCodec, "opts_cls": AMREncodeOptions, "bitrate": 12.2, "sr": 8000},
    {"cls": AMRWBCodec, "opts_cls": AMRWBEncodeOptions, "bitrate": 15.85, "sr": 16000},
    {"cls": EVSCodec, "opts_cls": EVSEncodeOptions, "bitrate": 13.2, "sr": 16000, "kwargs": {"sample_rate": 16000}},
    {"cls": G722Codec, "opts_cls": G722EncodeOptions, "bitrate": 64.0, "sr": 16000},
    {"cls": G7221Codec, "opts_cls": G7221EncodeOptions, "bitrate": 32.0, "sr": 16000, "kwargs": {"bandwidth": 7000}},
    {"cls": G723Codec, "opts_cls": G723EncodeOptions, "bitrate": 6.3, "sr": 8000},
    {"cls": G726Codec, "opts_cls": G726EncodeOptions, "bitrate": 32.0, "sr": 8000},
    {"cls": G729Codec, "opts_cls": G729EncodeOptions, "bitrate": 8.0, "sr": 8000},
    {"cls": G729_1Codec, "opts_cls": G729_1EncodeOptions, "bitrate": 32.0, "sr": 16000},
    {"cls": G718Codec, "opts_cls": G718EncodeOptions, "bitrate": 32.0, "sr": 16000},
    {"cls": G719Codec, "opts_cls": G719EncodeOptions, "bitrate": 48.0, "sr": 48000},
    {"cls": LC3Codec, "opts_cls": LC3EncodeOptions, "bitrate": 96.0, "sr": 48000},
    {"cls": LC3PlusCodec, "opts_cls": LC3PlusEncodeOptions, "bitrate": 64.0, "sr": 48000},
    {"cls": MP3Codec, "opts_cls": MP3EncodeOptions, "bitrate": 128.0, "sr": 44100},
    {"cls": OpusCodec, "opts_cls": OpusEncodeOptions, "bitrate": 64.0, "sr": 48000},
    {"cls": SBCCodec, "opts_cls": SBCEncodeOptions, "bitrate": 64.0, "sr": 48000},
    {"cls": Codec2Codec, "opts_cls": Codec2EncodeOptions, "bitrate": 2.4, "sr": 8000},
    {"cls": PassthroughCodec, "opts_cls": None, "bitrate": 0.0, "sr": 16000},
]

# IMBE/IVAS require special handling — skip for now in batch tests
_SKIP_CODECS = {"imbe", "ivas"}


@pytest.mark.slow
class TestEncodeDecodeRoundtrip:
    """End-to-end encode/decode roundtrip for each codec."""

    def test_encode_produces_output(self, wav_file: Path, tmp_path: Path) -> None:
        cfg = CodecConfig(temp_dir=tmp_path / "tmp")
        self.codec._config = cfg
        opts = self.codec.EncodeOptions(bitrate=self.codec.default_bitrate or 64.0)
        if hasattr(opts, "sample_rate"):
            opts = type(opts)(bitrate=opts.bitrate, sample_rate=getattr(opts, "sample_rate", None))
        ext = self.codec.default_extension or ".bin"
        encoded = self.codec.encode(wav_file, opts, tmp_path / f"out{ext}")
        assert encoded.is_file()
        assert encoded.stat().st_size > 0

    def test_roundtrip_preserves_duration(self, wav_file: Path, tmp_path: Path) -> None:
        cfg = CodecConfig(temp_dir=tmp_path / "tmp")
        self.codec._config = cfg
        opts = self.codec.EncodeOptions(bitrate=self.codec.default_bitrate or 64.0)
        if hasattr(opts, "sample_rate"):
            opts = type(opts)(bitrate=opts.bitrate, sample_rate=getattr(opts, "sample_rate", None))
        ext = self.codec.default_extension or ".bin"
        encoded = self.codec.encode(wav_file, opts, tmp_path / f"out{ext}")
        decoded = self.codec.decode(encoded, tmp_path / "decoded.wav")
        info_in = read_audio_info(wav_file)
        info_out = read_audio_info(decoded)
        tol = 0.05  # up to 50ms tolerance
        assert info_out.duration == pytest.approx(info_in.duration, abs=tol)

    @pytest.fixture(autouse=True)
    def _setup(self, request: pytest.FixtureRequest) -> None:
        codec_cfg = request.getfixturevalue("codec_fixture")
        codec_cls = codec_cfg["cls"]
        instance = codec_cls()
        if not instance.is_installed:
            pytest.skip(f"{codec_cls.name} reference codec not set up; run `audio-codecs setup` first")
        self.codec = instance


class TestCodecSpecificRoundtrips:
    """Integration tests for codecs needing special handling."""

    def test_evs_all_bitrates(self, tmp_path: Path) -> None:
        evs = EVSCodec()
        if not evs.is_installed:
            pytest.skip("EVS reference codec not set up; run `audio-codecs setup` first")
        wav = tmp_path / "test_evs.wav"
        generate_test_wav(wav, duration=0.3, sample_rate=16000)
        for bitrate in EVSCodec.supported_bitrates:
            dtx = bitrate == 5.9  # SC-VBR at 5.9 kbps requires DTX
            # Higher bitrates need higher sample rates (SWB=32kHz, FB=48kHz).
            if bitrate <= 24.4:
                sr = 16000
            elif bitrate <= 48.0:
                sr = 32000
            else:
                sr = 48000
            encoded = evs.encode(
                wav,
                EVSEncodeOptions(bitrate=bitrate, sample_rate=sr, dtx=dtx),
                tmp_path / f"evs_{bitrate}.evs",
            )
            assert encoded.is_file()

    def test_opus_bitrates_and_decode(self, tmp_path: Path) -> None:
        opus = OpusCodec()
        if not opus.is_installed:
            pytest.skip("Opus reference codec not set up; run `audio-codecs setup` first")
        wav = tmp_path / "test_opus.wav"
        generate_test_wav(wav, duration=0.3, sample_rate=48000)
        encoded = opus.encode(wav, OpusEncodeOptions(bitrate=64.0, sample_rate=48000), tmp_path / "test.opus")
        assert encoded.is_file()
        decoded = opus.decode(encoded, tmp_path / "decoded.wav")
        assert decoded.is_file()

    def test_passthrough_roundtrip(self, tmp_path: Path) -> None:
        pts = PassthroughCodec()
        wav = tmp_path / "test_pts.wav"
        generate_test_wav(wav, duration=0.3, sample_rate=16000)
        encoded = pts.encode(wav, pts.EncodeOptions(bitrate=0.0), tmp_path / "out.pts")
        assert encoded.is_file()
        decoded = pts.decode(encoded, tmp_path / "decoded.wav")
        assert decoded.is_file()

    def test_g722_three_bitrates(self, tmp_path: Path) -> None:
        g722 = G722Codec()
        if not g722.is_installed:
            pytest.skip("G.722 reference codec not set up; run `audio-codecs setup` first")
        wav = tmp_path / "test_g722.wav"
        generate_test_wav(wav, duration=0.3, sample_rate=16000)
        for br in (48.0, 56.0, 64.0):
            encoded = g722.encode(wav, G722EncodeOptions(bitrate=br), tmp_path / f"g722_{br}.g722")
            assert encoded.is_file()

    def test_g7221_two_bandwidths(self, tmp_path: Path) -> None:
        g7221 = G7221Codec()
        if not g7221.is_installed:
            pytest.skip("G.722.1 reference codec not set up; run `audio-codecs setup` first")
        # 7 kHz mode at 16 kHz
        wav_16k = tmp_path / "test_g7221_7k.wav"
        generate_test_wav(wav_16k, duration=0.3, sample_rate=16000)
        encoded = g7221.encode(wav_16k, G7221EncodeOptions(bitrate=24.0, bandwidth=7000), tmp_path / "g7221_7k.g7221")
        assert encoded.is_file()
        decoded = g7221.decode(encoded, tmp_path / "decoded_7k.wav")
        assert decoded.is_file()
        # 14 kHz mode at 32 kHz
        wav_32k = tmp_path / "test_g7221_14k.wav"
        generate_test_wav(wav_32k, duration=0.3, sample_rate=32000)
        encoded2 = g7221.encode(wav_32k, G7221EncodeOptions(bitrate=48.0, bandwidth=14000), tmp_path / "g7221_14k.g7221")
        assert encoded2.is_file()

    def test_sbc_with_msbc(self, tmp_path: Path) -> None:
        sbc = SBCCodec()
        if not sbc.is_installed:
            pytest.skip("SBC reference codec not set up; run `audio-codecs setup` first")
        wav = tmp_path / "test_sbc.wav"
        generate_test_wav(wav, duration=0.3, sample_rate=16000)
        encoded = sbc.encode(wav, SBCEncodeOptions(bitrate=64.0, msbc=True), tmp_path / "test.sbc")
        assert encoded.is_file()

    def test_codec2_multi_bitrate(self, tmp_path: Path) -> None:
        c2 = Codec2Codec()
        if not c2.is_installed:
            pytest.skip("Codec2 reference codec not set up; run `audio-codecs setup` first")
        wav = tmp_path / "test_c2.wav"
        generate_test_wav(wav, duration=0.3, sample_rate=8000)
        for br in (1.3, 2.4, 3.2):
            encoded = c2.encode(wav, Codec2EncodeOptions(bitrate=br), tmp_path / f"c2_{br}.c2")
            assert encoded.is_file()
            decoded = c2.decode(encoded, tmp_path / f"c2_{br}.wav", opts=c2.DecodeOptions(bitrate=br))
            assert decoded.is_file()

    def test_amr_all_bitrates(self, tmp_path: Path) -> None:
        amr = AMRCodec()
        if not amr.is_installed:
            pytest.skip("AMR reference codec not set up; run `audio-codecs setup` first")
        wav = tmp_path / "test_amr.wav"
        generate_test_wav(wav, duration=0.3, sample_rate=8000)
        for br in amr.supported_bitrates:
            encoded = amr.encode(wav, AMREncodeOptions(bitrate=br), tmp_path / f"amr_{br}.amr")
            assert encoded.is_file()

    def test_lc3_roundtrip(self, tmp_path: Path) -> None:
        lc3 = LC3Codec()
        if not lc3.is_installed:
            pytest.skip("LC3 reference codec not set up; run `audio-codecs setup` first")
        wav = tmp_path / "test_lc3.wav"
        generate_test_wav(wav, duration=0.3, sample_rate=48000)
        encoded = lc3.encode(wav, LC3EncodeOptions(bitrate=96.0, sample_rate=48000), tmp_path / "test.lc3")
        assert encoded.is_file()
        decoded = lc3.decode(encoded, tmp_path / "decoded.wav")
        assert decoded.is_file()

    def test_lc3plus_roundtrip(self, tmp_path: Path) -> None:
        lcp = LC3PlusCodec()
        if not lcp.is_installed:
            pytest.skip("LC3plus reference codec not set up; run `audio-codecs setup` first")
        wav = tmp_path / "test_lc3plus.wav"
        generate_test_wav(wav, duration=0.3, sample_rate=48000)
        encoded = lcp.encode(wav, LC3PlusEncodeOptions(bitrate=64.0, sample_rate=48000), tmp_path / "test.lc3plus")
        assert encoded.is_file()
        decoded = lcp.decode(encoded, tmp_path / "decoded.wav")
        assert decoded.is_file()

    def test_mp3_roundtrip(self, tmp_path: Path) -> None:
        mp3 = MP3Codec()
        if not mp3.is_installed:
            pytest.skip("MP3 reference codec not set up; run `audio-codecs setup` first")
        wav = tmp_path / "test_mp3.wav"
        generate_test_wav(wav, duration=0.3, sample_rate=44100)
        encoded = mp3.encode(wav, MP3EncodeOptions(bitrate=128.0, sample_rate=44100), tmp_path / "test.mp3")
        assert encoded.is_file()
        decoded = mp3.decode(encoded, tmp_path / "decoded.wav")
        assert decoded.is_file()

    def test_g719_roundtrip(self, tmp_path: Path) -> None:
        g719 = G719Codec()
        if not g719.is_installed:
            pytest.skip("G.719 reference codec not set up; run `audio-codecs setup` first")
        wav = tmp_path / "test_g719.wav"
        generate_test_wav(wav, duration=0.3, sample_rate=48000)
        encoded = g719.encode(wav, G719EncodeOptions(bitrate=48.0), tmp_path / "test.g719")
        assert encoded.is_file()
        decoded = g719.decode(encoded, tmp_path / "decoded.wav")
        assert decoded.is_file()


@pytest.fixture
def wav_file(tmp_path: Path, codec_fixture: dict) -> Path:
    """Generate a WAV file at the codec's sample rate."""
    sr = codec_fixture["sr"]
    dur = 0.5
    if codec_fixture["cls"].name == "passthrough":
        sr = 16000
    path = tmp_path / f"test_{codec_fixture['cls'].name}.wav"
    generate_test_wav(path, frequency=440, duration=dur, sample_rate=sr)
    return path


def _codec_name(codec_fixture: dict) -> str:
    return codec_fixture["cls"].name


@pytest.fixture(params=_CODEC_TABLE, ids=lambda c: c["cls"].name if isinstance(c, dict) else str(c))
def codec_fixture(request: pytest.FixtureRequest) -> dict:
    """Parametrized fixture yielding each codec config."""
    return request.param  # type: ignore[no-any-return]
