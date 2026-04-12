"""Tests for MP3 codec wrapper (LAME encoder + mpg123 decoder)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from audio_codecs_suite.codecs.mp3 import MP3Codec
from audio_codecs_suite.core.options import MP3DecodeOptions, MP3EncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.setup.providers import MP3Provider


class TestMP3Options:
    """Tests for MP3 encode/decode options."""

    def test_encode_defaults(self) -> None:
        opts = MP3EncodeOptions(bitrate=128.0)
        assert opts.bitrate == 128.0
        assert opts.quality == 2
        assert opts.mode == "j"
        assert opts.sample_rate is None

    def test_encode_custom(self) -> None:
        opts = MP3EncodeOptions(bitrate=320.0, quality=0, mode="s", sample_rate=44100)
        assert opts.bitrate == 320.0
        assert opts.quality == 0
        assert opts.mode == "s"
        assert opts.sample_rate == 44100

    def test_decode_defaults(self) -> None:
        opts = MP3DecodeOptions()
        assert isinstance(opts, MP3DecodeOptions)


class TestMP3CodecMeta:
    """Tests for MP3Codec metadata."""

    def test_name(self) -> None:
        assert MP3Codec.name == "mp3"

    def test_default_bitrate(self) -> None:
        assert MP3Codec.default_bitrate == 128.0

    def test_supported_bitrates(self) -> None:
        assert 128.0 in MP3Codec.supported_bitrates
        assert 320.0 in MP3Codec.supported_bitrates

    def test_supported_sample_rates(self) -> None:
        assert 44100 in MP3Codec.supported_sample_rates
        assert 48000 in MP3Codec.supported_sample_rates

    def test_channels(self) -> None:
        assert MP3Codec.channels.min == 1
        assert MP3Codec.channels.max == 2

    def test_format_modes(self) -> None:
        assert len(MP3Codec.format_modes) == 2

    def test_default_extension(self) -> None:
        assert MP3Codec.default_extension == ".mp3"


class TestMP3EncodeArgs:
    """Tests for encode argument building."""

    def test_basic_encode(self) -> None:
        codec = MP3Codec.__new__(MP3Codec)
        codec._encode_channels = 2  # simulate stereo input via encode()
        with patch.object(codec, "_encoder_file", return_value=Path("/bin/lame")):
            opts = MP3EncodeOptions(bitrate=128.0)
            with patch.object(codec, "_get_target_sr", return_value=44100):
                args = codec.encode_args(opts, Path("/in.raw"), Path("/out.mp3"))
            assert args[0] == "/bin/lame"
            assert "-b" in args
            assert "128" in args
            assert "-q" in args
            assert "2" in args
            assert "-m" in args
            assert "j" in args

    def test_custom_quality(self) -> None:
        codec = MP3Codec.__new__(MP3Codec)
        codec._encode_channels = 2  # stereo input — mode override applies
        with patch.object(codec, "_encoder_file", return_value=Path("/bin/lame")):
            opts = MP3EncodeOptions(bitrate=320.0, quality=0, mode="s")
            with patch.object(codec, "_get_target_sr", return_value=44100):
                args = codec.encode_args(opts, Path("/in.raw"), Path("/out.mp3"))
            assert "320" in args
            assert "0" in args
            assert "s" in args

    def test_mono_input_forces_mono_mode(self) -> None:
        """Mono input (1 ch) should always produce '-m m' regardless of opts.mode."""
        codec = MP3Codec.__new__(MP3Codec)
        codec._encode_channels = 1
        with patch.object(codec, "_encoder_file", return_value=Path("/bin/lame")):
            opts = MP3EncodeOptions(bitrate=128.0, mode="j")
            with patch.object(codec, "_get_target_sr", return_value=44100):
                args = codec.encode_args(opts, Path("/in.raw"), Path("/out.mp3"))
            idx_m = args.index("-m")
            assert args[idx_m + 1] == "m"


class TestMP3DecodeArgs:
    """Tests for decode argument building."""

    def test_basic_decode(self) -> None:
        codec = MP3Codec.__new__(MP3Codec)
        with patch.object(codec, "_decoder_file", return_value=Path("/bin/mpg123")):
            args = codec.decode_args(Path("/in.mp3"), Path("/out.wav"))
            assert args[0] == "/bin/mpg123"
            assert "-w" in args
            assert "/out.wav" in args
            assert "/in.mp3" in args


class TestMP3Provider:
    """Tests for the MP3 setup provider."""

    def test_provider_registered(self) -> None:
        assert MP3Provider.codec_name == "mp3"

    def test_encoder_decoder_names(self) -> None:
        assert MP3Provider.ENCODER_NAME == "lame"
        assert MP3Provider.DECODER_NAME == "mpg123"

    def test_license_text(self) -> None:
        provider = MP3Provider()
        text = provider.license_text()
        assert "LAME" in text
        assert "mpg123" in text
        assert "LGPL" in text


class TestMP3Registry:
    """Tests for codec registry integration."""

    def test_codec_registered(self) -> None:
        codec = registry.get("mp3")
        assert codec is not None
        assert codec.name == "mp3"
