"""Tests for G.718 codec wrapper.

Tests cover registration, encode/decode args, auto-output,
and options. Binary-dependent tests are skipped if encoder/decoder
are not installed.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pytest
import soundfile as sf

from audio_codecs_suite.codecs.g718 import G718Codec
from audio_codecs_suite.core.options import G718DecodeOptions, G718EncodeOptions
from audio_codecs_suite.core.registry import registry


@pytest.fixture
def codec() -> G718Codec:
    return G718Codec()


# ── Registration ─────────────────────────────────────────────────────────


class TestG718Registration:
    def test_codec_registered(self) -> None:
        assert "g718" in registry.list_names()

    def test_name(self, codec: G718Codec) -> None:
        assert codec.name == "g718"

    def test_default_extension(self, codec: G718Codec) -> None:
        assert codec.default_extension == ".g718"


# ── Metadata ─────────────────────────────────────────────────────────────


class TestG718Metadata:
    def test_bitrates(self, codec: G718Codec) -> None:
        assert codec.supported_bitrates == (8.0, 12.0, 16.0, 24.0, 32.0, 36.0, 40.0, 48.0)

    def test_default_bitrate(self, codec: G718Codec) -> None:
        assert codec.default_bitrate == 32.0

    def test_sample_rates(self, codec: G718Codec) -> None:
        assert codec.supported_sample_rates == (8000, 16000, 32000)

    def test_channels_mono_only(self, codec: G718Codec) -> None:
        assert codec.channels.min == 1
        assert codec.channels.max == 1

    def test_encoder_bin(self, codec: G718Codec) -> None:
        assert codec.encoder_bin == "vbr_enc"

    def test_decoder_bin(self, codec: G718Codec) -> None:
        assert codec.decoder_bin == "vbr_dec"


# ── Encode args ──────────────────────────────────────────────────────────


class TestG718EncodeArgs:
    def test_32kbps_16khz(self, codec: G718Codec) -> None:
        opts = G718EncodeOptions(bitrate=32.0, sample_rate=16000)
        cmd = codec.encode_args(opts, Path("/in.raw"), Path("/out.g718"))
        assert str(codec._encoder_file()) in cmd[0]
        assert "-quiet" in cmd
        assert "-maxBR" in cmd
        assert "32000" in cmd  # bitrate
        assert "16" in cmd  # sr_khz
        assert str(Path("/in.raw")) in cmd
        assert str(Path("/out.g718")) in cmd

    def test_24kbps_8khz(self, codec: G718Codec) -> None:
        opts = G718EncodeOptions(bitrate=24.0, sample_rate=8000)
        cmd = codec.encode_args(opts, Path("/in.raw"), Path("/out.g718"))
        assert "24000" in cmd  # bitrate
        assert "8" in cmd  # sr_khz

    def test_48kbps_32khz(self, codec: G718Codec) -> None:
        opts = G718EncodeOptions(bitrate=48.0, sample_rate=32000)
        cmd = codec.encode_args(opts, Path("/in.raw"), Path("/out.g718"))
        assert "48000" in cmd  # bitrate
        assert "32" in cmd  # sr_khz


# ── Decode args ──────────────────────────────────────────────────────────


class TestG718DecodeArgs:
    def test_decode_default_sr(self, codec: G718Codec) -> None:
        cmd = codec.decode_args(Path("/in.g718"), Path("/out.raw"))
        assert str(codec._decoder_file()) in cmd[0]
        assert "-quiet" in cmd
        assert "8" in cmd  # default sr_khz (8000/1000)
        assert str(Path("/in.g718")) in cmd
        assert str(Path("/out.raw")) in cmd

    def test_decode_16khz(self, codec: G718Codec) -> None:
        opts = G718DecodeOptions(sample_rate=16000)
        cmd = codec.decode_args(Path("/in.g718"), Path("/out.raw"), opts=opts)
        assert "16" in cmd

    def test_decode_32khz(self, codec: G718Codec) -> None:
        opts = G718DecodeOptions(sample_rate=32000)
        cmd = codec.decode_args(Path("/in.g718"), Path("/out.raw"), opts=opts)
        assert "32" in cmd


# ── Encode auto-output ───────────────────────────────────────────────────


class TestG718EncodeAutoOutput:
    def test_auto_output_extension(self, codec: G718Codec, tmp_dir: Path) -> None:
        codec._bin_dir = tmp_dir  # type: ignore[assignment]
        encoder = tmp_dir / "vbr_enc"
        encoder.write_text("#!/bin/bash\ntouch $@")
        encoder.chmod(0o755)

        # Create a valid WAV file

        input_file = tmp_dir / "test_speech.wav"
        samples = np.zeros(8000, dtype=np.float64)  # 1s silence at 8kHz
        sf.write(str(input_file), samples, 8000, subtype="PCM_16")

        mock_result = MagicMock(returncode=0)

        def fake_run(cmd: list[str], **kwargs: object) -> MagicMock:
            for arg in cmd:
                if str(arg).endswith(".g718"):
                    Path(arg).write_bytes(b"\x00" * 100)
            return mock_result

        with patch("subprocess.run", side_effect=fake_run):
            output = codec.encode(input_file, G718EncodeOptions(bitrate=32.0))
            assert output.suffix == ".g718"
            assert output.stem.startswith("test_speech")


# ── Decode auto-output ───────────────────────────────────────────────────


class TestG718DecodeAutoOutput:
    def test_auto_output_extension(self, codec: G718Codec, tmp_dir: Path) -> None:
        codec._bin_dir = tmp_dir  # type: ignore[assignment]
        decoder = tmp_dir / "vbr_dec"
        decoder.write_text("#!/bin/bash\ntouch $@")
        decoder.chmod(0o755)

        encoded_file = tmp_dir / "test_speech.g718"
        encoded_file.write_bytes(b"\x00" * 100)

        mock_result = MagicMock(returncode=0)

        def fake_run(cmd: list[str], **kwargs: object) -> MagicMock:
            for arg in cmd:
                if str(arg).endswith(".raw"):
                    Path(arg).write_bytes(b"\x00" * 200)
            return mock_result

        with (
            patch("subprocess.run", side_effect=fake_run),
            patch("numpy.fromfile", return_value=__import__("numpy").zeros(100, dtype=__import__("numpy").int16)),
        ):
            output = codec.decode(encoded_file)
            assert output.suffix == ".wav"


# ── Options ──────────────────────────────────────────────────────────────


class TestG718Options:
    def test_encode_defaults(self) -> None:
        opts = G718EncodeOptions(bitrate=32.0)
        assert opts.bitrate == 32.0
        assert opts.sample_rate is None

    def test_encode_with_sample_rate(self) -> None:
        opts = G718EncodeOptions(bitrate=24.0, sample_rate=8000)
        assert opts.sample_rate == 8000

    def test_decode_defaults(self) -> None:
        opts = G718DecodeOptions()
        assert opts.sample_rate is None

    def test_frozen(self) -> None:
        opts = G718EncodeOptions(bitrate=32.0)
        with pytest.raises(AttributeError):
            opts.bitrate = 24.0  # type: ignore[misc]
