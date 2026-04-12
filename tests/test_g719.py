"""Tests for G.719 codec wrapper.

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

from audio_codecs_suite.codecs.g719 import G719Codec
from audio_codecs_suite.core.options import G719DecodeOptions, G719EncodeOptions
from audio_codecs_suite.core.registry import registry


@pytest.fixture
def codec() -> G719Codec:
    return G719Codec()


# ── Registration ─────────────────────────────────────────────────────────


class TestG719Registration:
    def test_codec_registered(self) -> None:
        assert "g719" in registry.list_names()

    def test_name(self, codec: G719Codec) -> None:
        assert codec.name == "g719"

    def test_default_extension(self, codec: G719Codec) -> None:
        assert codec.default_extension == ".g719"


# ── Metadata ─────────────────────────────────────────────────────────────


class TestG719Metadata:
    def test_bitrates(self, codec: G719Codec) -> None:
        assert codec.supported_bitrates == (32.0, 48.0, 64.0)

    def test_default_bitrate(self, codec: G719Codec) -> None:
        assert codec.default_bitrate == 48.0

    def test_sample_rates(self, codec: G719Codec) -> None:
        assert codec.supported_sample_rates == (16000, 32000, 48000)

    def test_channels_mono_only(self, codec: G719Codec) -> None:
        assert codec.channels.min == 1
        assert codec.channels.max == 1

    def test_encoder_bin(self, codec: G719Codec) -> None:
        assert codec.encoder_bin == "encoder"

    def test_decoder_bin(self, codec: G719Codec) -> None:
        assert codec.decoder_bin == "decoder"


# ── Encode args ──────────────────────────────────────────────────────────


class TestG719EncodeArgs:
    def test_48kbps(self, codec: G719Codec) -> None:
        opts = G719EncodeOptions(bitrate=48.0)
        cmd = codec.encode_args(opts, Path("/in.raw"), Path("/out.g719"))
        assert str(codec._encoder_file()) in cmd[0]
        assert "-q" in cmd
        assert "-r" in cmd
        assert "48000" in cmd
        assert "-i" in cmd
        assert str(Path("/in.raw")) in cmd
        assert "-o" in cmd
        assert str(Path("/out.g719")) in cmd

    def test_32kbps(self, codec: G719Codec) -> None:
        opts = G719EncodeOptions(bitrate=32.0)
        cmd = codec.encode_args(opts, Path("/in.raw"), Path("/out.g719"))
        assert "32000" in cmd

    def test_64kbps(self, codec: G719Codec) -> None:
        opts = G719EncodeOptions(bitrate=64.0)
        cmd = codec.encode_args(opts, Path("/in.raw"), Path("/out.g719"))
        assert "64000" in cmd


# ── Decode args ──────────────────────────────────────────────────────────


class TestG719DecodeArgs:
    def test_decode_args(self, codec: G719Codec) -> None:
        cmd = codec.decode_args(Path("/in.g719"), Path("/out.raw"))
        assert str(codec._decoder_file()) in cmd[0]
        assert "-q" in cmd
        assert "-i" in cmd
        assert str(Path("/in.g719")) in cmd
        assert "-o" in cmd
        assert str(Path("/out.raw")) in cmd


# ── Encode auto-output ───────────────────────────────────────────────────


class TestG719EncodeAutoOutput:
    def test_auto_output_extension(self, codec: G719Codec, tmp_dir: Path) -> None:
        codec._bin_dir = tmp_dir  # type: ignore[assignment]
        encoder = tmp_dir / "encoder"
        encoder.write_text("#!/bin/bash\ntouch $@")
        encoder.chmod(0o755)

        # Create a valid WAV file

        input_file = tmp_dir / "test_speech.wav"
        samples = np.zeros(16000, dtype=np.float64)  # 1s silence at 16kHz
        sf.write(str(input_file), samples, 16000, subtype="PCM_16")

        mock_result = MagicMock(returncode=0)

        def fake_run(cmd: list[str], **kwargs: object) -> MagicMock:
            for arg in cmd:
                if str(arg).endswith(".g719"):
                    Path(arg).write_bytes(b"\x00" * 100)
            return mock_result

        with patch("subprocess.run", side_effect=fake_run):
            output = codec.encode(input_file, G719EncodeOptions(bitrate=48.0))
            assert output.suffix == ".g719"
            assert output.stem.startswith("test_speech")


# ── Decode auto-output ───────────────────────────────────────────────────


class TestG719DecodeAutoOutput:
    def test_auto_output_extension(self, codec: G719Codec, tmp_dir: Path) -> None:
        codec._bin_dir = tmp_dir  # type: ignore[assignment]
        decoder = tmp_dir / "decoder"
        decoder.write_text("#!/bin/bash\ntouch $@")
        decoder.chmod(0o755)

        encoded_file = tmp_dir / "test_speech.g719"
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


class TestG719Options:
    def test_encode_defaults(self) -> None:
        opts = G719EncodeOptions(bitrate=48.0)
        assert opts.bitrate == 48.0
        assert opts.sample_rate is None

    def test_encode_with_sample_rate(self) -> None:
        opts = G719EncodeOptions(bitrate=32.0, sample_rate=32000)
        assert opts.sample_rate == 32000

    def test_decode_defaults(self) -> None:
        opts = G719DecodeOptions()
        assert opts.sample_rate is None

    def test_frozen(self) -> None:
        opts = G719EncodeOptions(bitrate=48.0)
        with pytest.raises(AttributeError):
            opts.bitrate = 32.0  # type: ignore[misc]
