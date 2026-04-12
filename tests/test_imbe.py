"""Tests for IMBE codec wrapper.

Tests cover registration, encode/decode args, WAV I/O overrides,
and format mode structure.  Binary-dependent tests are skipped
if wav2ambe/ambe2wav are not installed.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from audio_codecs_suite.codecs.imbe import IMBECodec
from audio_codecs_suite.core.options import IMBEDecodeOptions, IMBEEncodeOptions
from audio_codecs_suite.core.registry import registry

# ── Fixture ──────────────────────────────────────────────────────────────


@pytest.fixture
def codec() -> IMBECodec:
    return IMBECodec()


# ── Registration ─────────────────────────────────────────────────────────


class TestIMBERegistration:
    def test_codec_registered(self) -> None:
        assert "imbe" in registry.list_names()

    def test_name(self, codec: IMBECodec) -> None:
        assert codec.name == "imbe"

    def test_default_extension(self, codec: IMBECodec) -> None:
        assert codec.default_extension == ".imbe"


# ── Metadata ─────────────────────────────────────────────────────────────


class TestIMBEMetadata:
    def test_bitrates(self, codec: IMBECodec) -> None:
        assert codec.supported_bitrates == (7.2,)

    def test_default_bitrate(self, codec: IMBECodec) -> None:
        assert codec.default_bitrate == 7.2

    def test_sample_rates(self, codec: IMBECodec) -> None:
        assert codec.supported_sample_rates == (8000,)

    def test_channels_mono_only(self, codec: IMBECodec) -> None:
        assert codec.channels.min == 1
        assert codec.channels.max == 1

    def test_format_modes(self, codec: IMBECodec) -> None:
        names = [fm.name for fm in codec.format_modes]
        assert "fec" in names
        assert "raw" in names

    def test_encoder_bin(self, codec: IMBECodec) -> None:
        assert codec.encoder_bin == "wav2ambe"

    def test_decoder_bin(self, codec: IMBECodec) -> None:
        assert codec.decoder_bin == "ambe2wav"


# ── Encode args ──────────────────────────────────────────────────────────


class TestIMBEEncodeArgs:
    def test_default_fec_enabled(self, codec: IMBECodec) -> None:
        opts = IMBEEncodeOptions()
        cmd = codec.encode_args(opts, Path("/in.raw"), Path("/out.imbe"))
        assert "p25" in cmd
        assert "-f" not in cmd  # FEC is default, no flag needed
        assert str(Path("/in.raw")) in cmd
        assert str(Path("/out.imbe")) in cmd

    def test_fec_disabled(self, codec: IMBECodec) -> None:
        opts = IMBEEncodeOptions(fec=False)
        cmd = codec.encode_args(opts, Path("/in.raw"), Path("/out.imbe"))
        assert "-f" in cmd
        assert "0" in cmd

    def test_fec_enabled_explicit(self, codec: IMBECodec) -> None:
        opts = IMBEEncodeOptions(fec=True)
        cmd = codec.encode_args(opts, Path("/in.wav"), Path("/out.imbe"))
        # FEC is default — should not add -f flag
        assert "-f" not in cmd


# ── Decode args ──────────────────────────────────────────────────────────


class TestIMBEDecodeArgs:
    def test_default_fec(self, codec: IMBECodec) -> None:
        opts = IMBEDecodeOptions()
        cmd = codec.decode_args(Path("/in.imbe"), Path("/out.wav"), opts=opts)
        assert "p25" in cmd
        assert "-f" not in cmd

    def test_no_fec(self, codec: IMBECodec) -> None:
        opts = IMBEDecodeOptions(fec=False)
        cmd = codec.decode_args(Path("/in.imbe"), Path("/out.wav"), opts=opts)
        assert "-f" in cmd
        assert "0" in cmd


# ── Encode auto-output ───────────────────────────────────────────────────


class TestIMBEEncodeAutoOutput:
    def test_auto_output_extension(self, codec: IMBECodec, tmp_dir: Path) -> None:
        """Auto-generated output should use .imbe extension."""
        # Use tmp_dir to avoid clobbering real cached binaries
        codec._bin_dir = tmp_dir  # type: ignore[assignment]
        encoder = tmp_dir / "wav2ambe"
        encoder.write_text("#!/bin/bash\ntouch $@")
        encoder.chmod(0o755)

        input_file = tmp_dir / "test_speech.wav"
        input_file.write_bytes(b"fake wav data")

        mock_result = MagicMock(returncode=0)

        def fake_run(cmd: list[str], **kwargs: object) -> MagicMock:
            # Simulate writing output file
            for arg in cmd:
                if str(arg).endswith(".imbe"):
                    Path(arg).write_bytes(b"\x00" * 18)
            return mock_result

        with (
            patch("subprocess.run", side_effect=fake_run),
            patch("soundfile.info", side_effect=Exception("mock")),
        ):
            output = codec.encode(input_file, IMBEEncodeOptions())
            assert output.suffix == ".imbe"
            assert output.stem == "test_speech"


# ── Decode auto-output ───────────────────────────────────────────────────


class TestIMBEDecodeAutoOutput:
    def test_auto_output_extension(self, codec: IMBECodec, tmp_dir: Path) -> None:
        """Auto-generated output should use .wav extension."""
        # Use tmp_dir to avoid clobbering real cached binaries
        codec._bin_dir = tmp_dir  # type: ignore[assignment]
        decoder = tmp_dir / "ambe2wav"
        decoder.write_text("#!/bin/bash\ntouch $@")
        decoder.chmod(0o755)

        encoded_file = tmp_dir / "test_speech.imbe"
        encoded_file.write_bytes(b"\x00" * 18)

        mock_result = MagicMock(returncode=0)

        def fake_run(cmd: list[str], **kwargs: object) -> MagicMock:
            # Simulate writing output WAV
            for arg in cmd:
                if str(arg).endswith(".wav"):
                    Path(arg).write_bytes(b"RIFF" + b"\x00" * 100)
            return mock_result

        with patch("subprocess.run", side_effect=fake_run):
            output = codec.decode(encoded_file)
            assert output.suffix == ".wav"


# ── Options ──────────────────────────────────────────────────────────────


class TestIMBEOptions:
    def test_encode_defaults(self) -> None:
        opts = IMBEEncodeOptions()
        assert opts.fec is True

    def test_encode_no_fec(self) -> None:
        opts = IMBEEncodeOptions(fec=False)
        assert opts.fec is False

    def test_decode_defaults(self) -> None:
        opts = IMBEDecodeOptions()
        assert opts.fec is True

    def test_decode_no_fec(self) -> None:
        opts = IMBEDecodeOptions(fec=False)
        assert opts.fec is False

    def test_frozen(self) -> None:
        opts = IMBEEncodeOptions()
        with pytest.raises(AttributeError):
            opts.fec = False  # type: ignore[misc]
