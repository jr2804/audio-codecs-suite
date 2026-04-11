"""Tests for G.722.1 codec wrapper."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from audio_codecs_suite.codecs.g7221 import G7221Codec, _read_sidecar, _write_sidecar
from audio_codecs_suite.core.options import G7221DecodeOptions, G7221EncodeOptions


class TestG7221Options:
    """Tests for G.722.1 encode/decode options."""

    def test_encode_defaults(self) -> None:
        opts = G7221EncodeOptions(bitrate=32.0)
        assert opts.bitrate == 32.0
        assert opts.bandwidth == 7000

    def test_encode_annex_c(self) -> None:
        opts = G7221EncodeOptions(bitrate=48.0, bandwidth=14000)
        assert opts.bitrate == 48.0
        assert opts.bandwidth == 14000

    def test_decode_defaults(self) -> None:
        opts = G7221DecodeOptions()
        assert isinstance(opts, G7221DecodeOptions)


class TestG7221CodecMeta:
    """Tests for G7221Codec metadata."""

    def test_name(self) -> None:
        assert G7221Codec.name == "g7221"

    def test_supported_bitrates(self) -> None:
        assert G7221Codec.supported_bitrates == (24.0, 32.0, 48.0)

    def test_default_bitrate(self) -> None:
        assert G7221Codec.default_bitrate == 32.0

    def test_supported_sample_rates(self) -> None:
        assert G7221Codec.supported_sample_rates == (16000, 32000)

    def test_channels(self) -> None:
        assert G7221Codec.channels.min == 1
        assert G7221Codec.channels.max == 1

    def test_format_modes(self) -> None:
        assert len(G7221Codec.format_modes) == 2
        assert G7221Codec.format_modes[0].name == "7khz"
        assert G7221Codec.format_modes[1].name == "14khz"

    def test_default_extension(self) -> None:
        assert G7221Codec.default_extension == ".g7221"


class TestG7221SampleRate:
    """Tests for sample rate resolution."""

    def test_7khz_mode(self) -> None:
        codec = G7221Codec.__new__(G7221Codec)
        opts = G7221EncodeOptions(bitrate=24.0, bandwidth=7000)
        assert codec.sample_rate_for_opts(opts) == 16000

    def test_14khz_mode(self) -> None:
        codec = G7221Codec.__new__(G7221Codec)
        opts = G7221EncodeOptions(bitrate=48.0, bandwidth=14000)
        assert codec.sample_rate_for_opts(opts) == 32000


class TestG7221Sidecar:
    """Tests for sidecar metadata read/write."""

    def test_write_read_roundtrip(self, tmp_path: Path) -> None:
        encoded = tmp_path / "test.g7221"
        encoded.write_bytes(b"\x00" * 10)
        _write_sidecar(encoded, 24.0, 7000)

        meta = _read_sidecar(encoded)
        assert meta["bitrate_kbps"] == 24.0
        assert meta["bandwidth"] == 7000

    def test_read_missing_sidecar(self, tmp_path: Path) -> None:
        encoded = tmp_path / "missing.g7221"
        encoded.write_bytes(b"\x00")
        meta = _read_sidecar(encoded)
        assert meta == {}


class TestG7221EncodeArgs:
    """Tests for encode argument building."""

    def test_7khz_24k(self) -> None:
        codec = G7221Codec.__new__(G7221Codec)
        with patch.object(codec, "_encoder_path", return_value=Path("/bin/g7221_encoder")):
            opts = G7221EncodeOptions(bitrate=24.0, bandwidth=7000)
            args = codec.encode_args(opts, Path("/in.raw"), Path("/out.g7221"))
            assert args[0] == "/bin/g7221_encoder"
            assert args[1] == "0"  # packed format
            assert args[2] == "/in.raw"
            assert args[3] == "/out.g7221"
            assert args[4] == "24000"
            assert args[5] == "7000"

    def test_14khz_48k(self) -> None:
        codec = G7221Codec.__new__(G7221Codec)
        with patch.object(codec, "_encoder_path", return_value=Path("/bin/g7221_encoder")):
            opts = G7221EncodeOptions(bitrate=48.0, bandwidth=14000)
            args = codec.encode_args(opts, Path("/in.raw"), Path("/out.g7221"))
            assert args[4] == "48000"
            assert args[5] == "14000"


class TestG7221DecodeArgs:
    """Tests for decode argument building."""

    def test_with_sidecar(self, tmp_path: Path) -> None:
        encoded = tmp_path / "test.g7221"
        encoded.write_bytes(b"\x00" * 10)
        _write_sidecar(encoded, 48.0, 14000)

        codec = G7221Codec.__new__(G7221Codec)
        with patch.object(codec, "_decoder_path", return_value=Path("/bin/g7221_decoder")):
            args = codec.decode_args(encoded, Path("/out.raw"))
            assert args[0] == "/bin/g7221_decoder"
            assert args[1] == "0"
            assert args[2] == str(encoded)
            assert args[3] == "/out.raw"
            assert args[4] == "48000"
            assert args[5] == "14000"

    def test_no_sidecar_defaults(self, tmp_path: Path) -> None:
        encoded = tmp_path / "test.g7221"
        encoded.write_bytes(b"\x00" * 10)

        codec = G7221Codec.__new__(G7221Codec)
        with patch.object(codec, "_decoder_path", return_value=Path("/bin/g7221_decoder")):
            args = codec.decode_args(encoded, Path("/out.raw"))
            assert args[4] == "32000"  # default 32 kbps
            assert args[5] == "7000"  # default 7 kHz


class TestG7221Provider:
    """Tests for the G.722.1 setup provider."""

    def test_provider_registered(self) -> None:
        from audio_codecs_suite.setup.providers import G7221Provider

        assert G7221Provider.codec_name == "g7221"

    def test_encoder_decoder_names(self) -> None:
        from audio_codecs_suite.setup.providers import G7221Provider

        assert G7221Provider.ENCODER_NAME == "g7221_encoder"
        assert G7221Provider.DECODER_NAME == "g7221_decoder"

    def test_license_text(self) -> None:
        from audio_codecs_suite.setup.providers import G7221Provider

        text = G7221Provider.license_text(G7221Provider)
        assert "Polycom" in text
        assert "G.722.1" in text


class TestG7221Registry:
    """Tests for codec registry integration."""

    def test_codec_registered(self) -> None:
        from audio_codecs_suite.core.registry import registry

        codec = registry.get("g7221")
        assert codec is not None
        assert codec.name == "g7221"

    def test_format_mode_bitrates(self) -> None:
        from audio_codecs_suite.core.registry import registry

        codec = registry.get("g7221")
        fm_7khz = codec.format_modes[0]
        fm_14khz = codec.format_modes[1]
        assert fm_7khz.bitrates == (24.0, 32.0)
        assert fm_14khz.bitrates == (24.0, 32.0, 48.0)
