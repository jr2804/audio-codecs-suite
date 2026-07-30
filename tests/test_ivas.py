"""Tests for IVAS codec wrapper and provider.

Covers option construction, CLI command building, channel count calculation,
bitrate validation, and provider registration — all formats.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from audio_codecs_suite.codecs.ivas import (
    IVASCodec,
    _build_format_flags,
    _get_input_channels,
)
from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.options import (
    IvasAmbiConvertOptions,
    IVASDecodeOptions,
    IVASEncodeOptions,
    IvasIsarRenderOptions,
    IvasRenderOptions,
)
from audio_codecs_suite.exceptions import CodecError, CodecNotInstalledError
from audio_codecs_suite.setup.manager import get_provider
from audio_codecs_suite.setup.platform import exe_name
from audio_codecs_suite.setup.providers.ivas import IVASProvider

# ── Fixtures ─────────────────────────────────────────────────────────────


@pytest.fixture
def codec(tmp_dir: Path) -> IVASCodec:
    """IVAS codec with a temp config."""
    config = CodecConfig(cache_dir=tmp_dir / "cache", temp_dir=tmp_dir / "tmp")
    return IVASCodec(config)


def _make_encode_opts(**overrides: object) -> IVASEncodeOptions:
    """Create encode options with sensible defaults."""
    defaults = {"bitrate": 13.2}
    defaults.update(overrides)
    return IVASEncodeOptions(**defaults)  # type: ignore[arg-type]


# ── Channel count tests ──────────────────────────────────────────────────


class TestGetInputChannels:
    """Test channel count calculation for all IVAS formats."""

    def test_mono(self) -> None:
        opts = _make_encode_opts(audio_format="mono")
        assert _get_input_channels(opts) == 1

    def test_stereo(self) -> None:
        opts = _make_encode_opts(audio_format="stereo")
        assert _get_input_channels(opts) == 2

    @pytest.mark.parametrize("count", [1, 2, 3, 4])
    def test_ism(self, count: int) -> None:
        opts = _make_encode_opts(audio_format="ism", ism_count=count)
        assert _get_input_channels(opts) == count

    @pytest.mark.parametrize(("order", "expected"), [(1, 4), (2, 9), (3, 16)])
    def test_sba_3d(self, order: int, expected: int) -> None:
        opts = _make_encode_opts(audio_format="sba", sba_order=order, sba_3d=True)
        assert _get_input_channels(opts) == expected

    def test_sba_2d_order1(self) -> None:
        # 2D planar: 2*0+1 + 2*1+1 = 1+3 = 4 for order 1
        opts = _make_encode_opts(audio_format="sba", sba_order=1, sba_3d=False)
        assert _get_input_channels(opts) == 4

    def test_sba_2d_order2(self) -> None:
        # 2D planar order 2: 1+3+5 = 9
        opts = _make_encode_opts(audio_format="sba", sba_order=2, sba_3d=False)
        assert _get_input_channels(opts) == 9

    @pytest.mark.parametrize("channels", [1, 2])
    def test_masa(self, channels: int) -> None:
        opts = _make_encode_opts(audio_format="masa", masa_channels=channels)
        assert _get_input_channels(opts) == channels

    @pytest.mark.parametrize(
        ("config", "expected"),
        [("5_1", 6), ("7_1", 8), ("5_1_2", 8), ("5_1_4", 10), ("7_1_4", 12)],
    )
    def test_mc(self, config: str, expected: int) -> None:
        opts = _make_encode_opts(audio_format="mc", mc_config=config)
        assert _get_input_channels(opts) == expected

    def test_ism_sba(self) -> None:
        # 2 ISM + FOA(4) = 6
        opts = _make_encode_opts(
            audio_format="ism_sba",
            ism_count=2,
            sba_order=1,
            sba_3d=True,
        )
        assert _get_input_channels(opts) == 6

    def test_ism_masa(self) -> None:
        # 3 ISM + 2 MASA = 5
        opts = _make_encode_opts(
            audio_format="ism_masa",
            ism_count=3,
            masa_channels=2,
        )
        assert _get_input_channels(opts) == 5

    def test_unknown_format(self) -> None:
        opts = _make_encode_opts(audio_format="unknown")
        assert _get_input_channels(opts) == 1


# ── Format flags tests ───────────────────────────────────────────────────


class TestBuildFormatFlags:
    """Test encoder flag construction for all formats."""

    def test_mono_no_flags(self) -> None:
        opts = _make_encode_opts(audio_format="mono")
        assert _build_format_flags(opts) == []

    def test_stereo_flag(self) -> None:
        opts = _make_encode_opts(audio_format="stereo")
        assert _build_format_flags(opts) == ["-stereo"]

    def test_ism_basic(self) -> None:
        opts = _make_encode_opts(audio_format="ism", ism_count=2)
        assert _build_format_flags(opts) == ["-ism", "2"]

    def test_ism_extended(self) -> None:
        opts = _make_encode_opts(
            audio_format="ism",
            ism_count=3,
            ism_extended=True,
            ism_metadata_files=["a.csv", "b.csv", "c.csv"],
        )
        flags = _build_format_flags(opts)
        assert flags == ["-ism", "+3", "a.csv", "b.csv", "c.csv"]

    def test_ism_null_metadata(self) -> None:
        opts = _make_encode_opts(
            audio_format="ism",
            ism_count=2,
            ism_metadata_files=["a.csv", None],
        )
        flags = _build_format_flags(opts)
        assert flags == ["-ism", "2", "a.csv", "NULL"]

    def test_sba_3d(self) -> None:
        opts = _make_encode_opts(audio_format="sba", sba_order=2, sba_3d=True)
        assert _build_format_flags(opts) == ["-sba", "+2"]

    def test_sba_2d(self) -> None:
        opts = _make_encode_opts(audio_format="sba", sba_order=1, sba_3d=False)
        assert _build_format_flags(opts) == ["-sba", "-1"]

    def test_masa_with_metadata(self) -> None:
        opts = _make_encode_opts(
            audio_format="masa",
            masa_channels=2,
            masa_metadata_file="audio.met",
        )
        assert _build_format_flags(opts) == ["-masa", "2", "audio.met"]

    def test_masa_no_metadata(self) -> None:
        opts = _make_encode_opts(audio_format="masa", masa_channels=1)
        assert _build_format_flags(opts) == ["-masa", "1"]

    def test_mc(self) -> None:
        opts = _make_encode_opts(audio_format="mc", mc_config="7_1")
        assert _build_format_flags(opts) == ["-mc", "7_1"]

    def test_ism_sba(self) -> None:
        opts = _make_encode_opts(
            audio_format="ism_sba",
            ism_count=2,
            sba_order=1,
            sba_3d=True,
        )
        flags = _build_format_flags(opts)
        assert flags == ["-ism_sba", "2", "+1"]

    def test_ism_masa(self) -> None:
        opts = _make_encode_opts(
            audio_format="ism_masa",
            ism_count=2,
            masa_channels=1,
            masa_metadata_file="meta.met",
        )
        flags = _build_format_flags(opts)
        assert flags == ["-ism_masa", "2", "1", "meta.met"]


# ── Encode command tests ─────────────────────────────────────────────────


class TestBuildEncodeCmd:
    """Test full encode command line construction."""

    def test_mono_encode(self, codec: IVASCodec, tmp_dir: Path) -> None:
        opts = _make_encode_opts(audio_format="mono", bitrate=13.2)
        cmd = codec._build_encode_cmd(
            tmp_dir / "in.wav",
            tmp_dir / "out.ivas",
            opts,
        )
        assert cmd[0].endswith(exe_name("IVAS_cod"))
        assert "13200" in cmd  # bitrate in bps
        assert "48" in cmd  # 48 kHz
        assert str(tmp_dir / "in.wav") in cmd
        assert str(tmp_dir / "out.ivas") in cmd

    def test_stereo_encode(self, codec: IVASCodec, tmp_dir: Path) -> None:
        opts = _make_encode_opts(audio_format="stereo", bitrate=32.0)
        cmd = codec._build_encode_cmd(
            tmp_dir / "in.wav",
            tmp_dir / "out.ivas",
            opts,
        )
        assert "-stereo" in cmd
        assert "32000" in cmd

    def test_dtx_flag(self, codec: IVASCodec, tmp_dir: Path) -> None:
        opts = _make_encode_opts(dtx=True)
        cmd = codec._build_encode_cmd(
            tmp_dir / "in.wav",
            tmp_dir / "out.ivas",
            opts,
        )
        assert "-dtx" in cmd

    def test_dtx_with_sid(self, codec: IVASCodec, tmp_dir: Path) -> None:
        opts = _make_encode_opts(dtx=True, dtx_sid_interval=10)
        cmd = codec._build_encode_cmd(
            tmp_dir / "in.wav",
            tmp_dir / "out.ivas",
            opts,
        )
        assert "-dtx" in cmd
        assert "10" in cmd

    def test_mime_flag(self, codec: IVASCodec, tmp_dir: Path) -> None:
        opts = _make_encode_opts(bitstream_format="mime")
        cmd = codec._build_encode_cmd(
            tmp_dir / "in.wav",
            tmp_dir / "out.ivas",
            opts,
        )
        assert "-mime" in cmd

    def test_custom_sample_rate(self, codec: IVASCodec, tmp_dir: Path) -> None:
        opts = _make_encode_opts(sample_rate=16000)
        cmd = codec._build_encode_cmd(
            tmp_dir / "in.wav",
            tmp_dir / "out.ivas",
            opts,
        )
        assert "16" in cmd


# ── Decode command tests ─────────────────────────────────────────────────


class TestBuildDecodeCmd:
    """Test decode command line construction."""

    def test_basic_decode(self, codec: IVASCodec, tmp_dir: Path) -> None:
        opts = IVASDecodeOptions()
        cmd = codec._build_decode_cmd(
            tmp_dir / "in.ivas",
            tmp_dir / "out.wav",
            opts,
        )
        assert cmd[0].endswith(exe_name("IVAS_dec"))
        assert "-evs" in cmd  # mono uses EVS decode mode
        assert "48" in cmd

    def test_stereo_decode(self, codec: IVASCodec, tmp_dir: Path) -> None:
        opts = IVASDecodeOptions(output_config="STEREO")
        cmd = codec._build_decode_cmd(
            tmp_dir / "in.ivas",
            tmp_dir / "out.wav",
            opts,
        )
        assert "STEREO" in cmd

    def test_binaural_decode(self, codec: IVASCodec, tmp_dir: Path) -> None:
        opts = IVASDecodeOptions(output_config="BINAURAL", hrtf_file="hrtf.bin")
        cmd = codec._build_decode_cmd(
            tmp_dir / "in.ivas",
            tmp_dir / "out.wav",
            opts,
        )
        assert "BINAURAL" in cmd
        assert "-hrtf" in cmd
        assert "hrtf.bin" in cmd

    def test_no_delay_cmp(self, codec: IVASCodec, tmp_dir: Path) -> None:
        opts = IVASDecodeOptions(delay_compensation=False)
        cmd = codec._build_decode_cmd(
            tmp_dir / "in.ivas",
            tmp_dir / "out.wav",
            opts,
        )
        assert "-no_delay_cmp" in cmd

    def test_head_tracking(self, codec: IVASCodec, tmp_dir: Path) -> None:
        opts = IVASDecodeOptions(
            output_config="BINAURAL",
            head_tracking_file="track.csv",
            tracking_type="avg",
        )
        cmd = codec._build_decode_cmd(
            tmp_dir / "in.ivas",
            tmp_dir / "out.wav",
            opts,
        )
        assert "-T" in cmd
        assert "track.csv" in cmd
        assert "-otr" in cmd
        assert "avg" in cmd

    def test_mime_decode(self, codec: IVASCodec, tmp_dir: Path) -> None:
        opts = IVASDecodeOptions(bitstream_format="mime")
        cmd = codec._build_decode_cmd(
            tmp_dir / "in.ivas",
            tmp_dir / "out.wav",
            opts,
        )
        assert "-mime" in cmd


# ── Bitrate validation tests ─────────────────────────────────────────────


class TestBitrateValidation:
    """Test bitrate validation across formats."""

    def test_mono_valid_bitrate(self) -> None:
        opts = _make_encode_opts(audio_format="mono", bitrate=13.2)
        IVASCodec.validate_bitrate_for_format(opts)  # no error

    def test_mono_invalid_bitrate(self) -> None:
        opts = _make_encode_opts(audio_format="mono", bitrate=999.0)
        with pytest.raises(CodecError, match="not valid"):
            IVASCodec.validate_bitrate_for_format(opts)

    def test_stereo_valid_bitrate(self) -> None:
        opts = _make_encode_opts(audio_format="stereo", bitrate=64.0)
        IVASCodec.validate_bitrate_for_format(opts)

    def test_stereo_invalid_bitrate(self) -> None:
        opts = _make_encode_opts(audio_format="stereo", bitrate=5.9)
        with pytest.raises(CodecError, match="not valid"):
            IVASCodec.validate_bitrate_for_format(opts)

    def test_ism1_valid_bitrate(self) -> None:
        opts = _make_encode_opts(audio_format="ism", ism_count=1, bitrate=13.2)
        IVASCodec.validate_bitrate_for_format(opts)

    def test_ism4_valid_bitrate(self) -> None:
        opts = _make_encode_opts(audio_format="ism", ism_count=4, bitrate=512.0)
        IVASCodec.validate_bitrate_for_format(opts)

    def test_sba_valid_bitrate(self) -> None:
        opts = _make_encode_opts(audio_format="sba", bitrate=128.0)
        IVASCodec.validate_bitrate_for_format(opts)

    def test_mc_valid_bitrate(self) -> None:
        opts = _make_encode_opts(audio_format="mc", bitrate=384.0)
        IVASCodec.validate_bitrate_for_format(opts)


# ── Encode/Decode integration (mocked) ───────────────────────────────────


class TestIVASCodecMocked:
    """Test encode/decode with mocked subprocess."""

    def test_encode_not_installed(self, codec: IVASCodec) -> None:
        opts = _make_encode_opts()
        with pytest.raises(CodecNotInstalledError):
            codec.encode(Path("/nonexistent.wav"), opts)

    def test_decode_not_installed(self, codec: IVASCodec) -> None:
        with pytest.raises(CodecNotInstalledError):
            codec.decode(Path("/nonexistent.ivas"))

    def test_encode_auto_output(
        self,
        codec: IVASCodec,
        tmp_dir: Path,
    ) -> None:
        """Test that encode creates output in temp dir by default."""
        codec._bin_dir.mkdir(parents=True, exist_ok=True)
        encoder = codec._bin_dir / exe_name("IVAS_cod")
        encoder.write_text("#!/bin/bash\ntouch $@")
        encoder.chmod(0o755)

        input_file = tmp_dir / "input.wav"
        input_file.write_bytes(b"fake wav data")

        opts = _make_encode_opts()

        def create_output(*args: object, **kwargs: object) -> MagicMock:
            cmd = args[0]
            Path(cmd[-1]).write_bytes(b"fake ivas data")
            return MagicMock(returncode=0)

        with patch("subprocess.run", side_effect=create_output):
            result = codec.encode(input_file, opts)

        assert result.is_file()
        assert result.suffix == ".ivas"

    def test_decode_auto_output(
        self,
        codec: IVASCodec,
        tmp_dir: Path,
    ) -> None:
        """Test that decode creates output in temp dir by default."""
        codec._bin_dir.mkdir(parents=True, exist_ok=True)
        decoder = codec._bin_dir / exe_name("IVAS_dec")
        decoder.write_text("#!/bin/bash\ntouch $@")
        decoder.chmod(0o755)

        encoded_file = tmp_dir / "encoded.ivas"
        encoded_file.write_bytes(b"fake ivas bitstream")

        def create_output(*args: object, **kwargs: object) -> MagicMock:
            cmd = args[0]
            Path(cmd[-1]).write_bytes(b"fake wav data")
            return MagicMock(returncode=0)

        with patch("subprocess.run", side_effect=create_output):
            result = codec.decode(encoded_file)

        assert result.is_file()
        assert result.suffix == ".wav"

    def test_encode_failure(self, codec: IVASCodec, tmp_dir: Path) -> None:
        """Test that encode raises on non-zero exit."""
        codec._bin_dir.mkdir(parents=True, exist_ok=True)
        (codec._bin_dir / exe_name("IVAS_cod")).write_text("fake")

        input_file = tmp_dir / "input.wav"
        input_file.write_bytes(b"data")

        opts = _make_encode_opts()
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                returncode=1,
                stderr="IVAS error: bad input",
            )
            with pytest.raises(CodecError, match="encoding failed"):
                codec.encode(input_file, opts)


# ── Provider tests ───────────────────────────────────────────────────────


class TestIVASProvider:
    """Test IVAS provider configuration."""

    def test_provider_name(self) -> None:
        provider = IVASProvider()
        assert provider.codec_name == "ivas"

    def test_required_tools(self) -> None:
        assert "make" in IVASProvider.required_tools

    def test_encoder_decoder_names(self) -> None:
        provider = IVASProvider()
        assert provider.encoder_name == "IVAS_cod"
        assert provider.decoder_name == "IVAS_dec"

    def test_license_text(self) -> None:
        provider = IVASProvider()
        text = provider.license_text()
        assert "3GPP" in text
        assert "IVAS" in text

    def test_source_url(self) -> None:
        assert "26.258" in IVASProvider.SOURCE_URL
        assert "26258-j20.zip" in IVASProvider.SOURCE_URL

    def test_registered(self) -> None:
        """Provider should be discoverable via the registry."""
        provider = get_provider("ivas")
        assert isinstance(provider, IVASProvider)


# ── Decode output config enumeration ─────────────────────────────────────


class TestDecodeOutputConfigs:
    """Test all supported decode output configurations."""

    @pytest.mark.parametrize(
        "config",
        [
            "STEREO",
            "5_1",
            "7_1",
            "5_1_2",
            "5_1_4",
            "7_1_4",
            "FOA",
            "HOA2",
            "HOA3",
            "BINAURAL",
            "BINAURAL_ROOM_IR",
            "BINAURAL_ROOM_REVERB",
            "BINAURAL_SPLIT_CODED",
            "BINAURAL_SPLIT_PCM",
            "EXT",
        ],
    )
    def test_output_config_in_cmd(
        self,
        config: str,
        codec: IVASCodec,
        tmp_dir: Path,
    ) -> None:
        opts = IVASDecodeOptions(output_config=config)
        cmd = codec._build_decode_cmd(
            tmp_dir / "in.ivas",
            tmp_dir / "out.wav",
            opts,
        )
        assert config in cmd

    def test_mono_decode_uses_evs_mode(
        self,
        codec: IVASCodec,
        tmp_dir: Path,
    ) -> None:
        """MONO decode uses EVS mode (no OutputConf, -evs flag)."""
        opts = IVASDecodeOptions(output_config="MONO")
        cmd = codec._build_decode_cmd(
            tmp_dir / "in.ivas",
            tmp_dir / "out.wav",
            opts,
        )
        assert "-evs" in cmd
        assert "MONO" not in cmd


# ── Room rendering tests ─────────────────────────────────────────────────


class TestRoomRendering:
    """Test room size and render config decode options."""

    @pytest.mark.parametrize("room_size", ["S", "M", "L"])
    def test_room_size_flag(
        self,
        room_size: str,
        codec: IVASCodec,
        tmp_dir: Path,
    ) -> None:
        opts = IVASDecodeOptions(output_config="BINAURAL", room_size=room_size)
        cmd = codec._build_decode_cmd(
            tmp_dir / "in.ivas",
            tmp_dir / "out.wav",
            opts,
        )
        assert "-room_size" in cmd
        assert room_size in cmd

    def test_render_config_flag(self, codec: IVASCodec, tmp_dir: Path) -> None:
        opts = IVASDecodeOptions(
            output_config="BINAURAL",
            render_config_file="renderer.cfg",
        )
        cmd = codec._build_decode_cmd(
            tmp_dir / "in.ivas",
            tmp_dir / "out.wav",
            opts,
        )
        assert "-render_config" in cmd
        assert "renderer.cfg" in cmd


# ── IVAS_rend (renderer) tests ─────────────────────────────────────────────


class TestRendererCmd:
    """Test IVAS_rend command line construction."""

    def test_basic_render(self, codec: IVASCodec, tmp_dir: Path) -> None:
        opts = IvasRenderOptions(input_format="5_1", output_format="BINAURAL")
        renderer = tmp_dir / "IVAS_rend"
        cmd = IVASCodec._build_render_cmd(
            renderer,
            tmp_dir / "in.wav",
            tmp_dir / "out.wav",
            opts,
        )
        assert str(renderer) == cmd[0]
        assert "-i" in cmd
        assert "-if" in cmd
        assert "5_1" in cmd
        assert "-o" in cmd
        assert "-of" in cmd
        assert "BINAURAL" in cmd

    def test_render_with_hrtf(self, codec: IVASCodec, tmp_dir: Path) -> None:
        opts = IvasRenderOptions(
            input_format="HOA3",
            output_format="BINAURAL",
            hrtf_file="hrtf.bin",
            head_tracking_file="track.csv",
            tracking_type="avg",
        )
        cmd = IVASCodec._build_render_cmd(
            tmp_dir / "IVAS_rend",
            tmp_dir / "in.wav",
            tmp_dir / "out.wav",
            opts,
        )
        assert "-hrtf" in cmd
        assert "hrtf.bin" in cmd
        assert "-T" in cmd
        assert "track.csv" in cmd
        assert "-otr" in cmd
        assert "avg" in cmd

    def test_render_with_metadata(self, codec: IVASCodec, tmp_dir: Path) -> None:
        opts = IvasRenderOptions(
            input_format="ISM",
            output_format="STEREO",
            metadata_files=["obj1.csv", "obj2.csv"],
        )
        cmd = IVASCodec._build_render_cmd(
            tmp_dir / "IVAS_rend",
            tmp_dir / "in.wav",
            tmp_dir / "out.wav",
            opts,
        )
        assert "-im" in cmd
        assert "obj1.csv" in cmd
        assert "obj2.csv" in cmd

    def test_render_with_room(self, codec: IVASCodec, tmp_dir: Path) -> None:
        opts = IvasRenderOptions(
            input_format="5_1",
            output_format="BINAURAL",
            room_size="L",
        )
        cmd = IVASCodec._build_render_cmd(
            tmp_dir / "IVAS_rend",
            tmp_dir / "in.wav",
            tmp_dir / "out.wav",
            opts,
        )
        assert "-room_size" in cmd
        assert "L" in cmd

    def test_render_frame_size(self, codec: IVASCodec, tmp_dir: Path) -> None:
        opts = IvasRenderOptions(frame_size_ms=10)
        cmd = IVASCodec._build_render_cmd(
            tmp_dir / "IVAS_rend",
            tmp_dir / "in.wav",
            tmp_dir / "out.wav",
            opts,
        )
        assert "-fr" in cmd
        assert "10" in cmd

    def test_render_default_frame_size_omitted(
        self,
        codec: IVASCodec,
        tmp_dir: Path,
    ) -> None:
        opts = IvasRenderOptions()  # default frame_size_ms=20
        cmd = IVASCodec._build_render_cmd(
            tmp_dir / "IVAS_rend",
            tmp_dir / "in.wav",
            tmp_dir / "out.wav",
            opts,
        )
        assert "-fr" not in cmd

    def test_render_not_installed(self, codec: IVASCodec, tmp_dir: Path) -> None:
        opts = IvasRenderOptions()
        with pytest.raises(CodecNotInstalledError, match="IVAS_rend"):
            codec.render(tmp_dir / "in.wav", opts)

    def test_render_mocked(self, codec: IVASCodec, tmp_dir: Path) -> None:
        codec._bin_dir.mkdir(parents=True, exist_ok=True)
        (codec._bin_dir / exe_name("IVAS_rend")).write_text("fake")

        input_file = tmp_dir / "input.wav"
        input_file.write_bytes(b"fake wav")

        opts = IvasRenderOptions(input_format="5_1", output_format="BINAURAL")

        def fake_run(*args: object, **kwargs: object) -> MagicMock:
            cmd = args[0]
            # -o is followed by output path
            out_idx = cmd.index("-o") + 1
            Path(cmd[out_idx]).write_bytes(b"rendered wav")
            return MagicMock(returncode=0)

        with patch("subprocess.run", side_effect=fake_run):
            result = codec.render(input_file, opts)

        assert result.is_file()
        assert "_rendered" in result.name


# ── ISAR_post_rend tests ─────────────────────────────────────────────────


class TestIsarCmd:
    """Test ISAR_post_rend command line construction."""

    def test_basic_isar(self, codec: IVASCodec, tmp_dir: Path) -> None:
        opts = IvasIsarRenderOptions()
        cmd = IVASCodec._build_isar_cmd(
            tmp_dir / "ISAR_post_rend",
            tmp_dir / "in.wav",
            tmp_dir / "out.wav",
            opts,
        )
        assert "-i" in cmd
        assert "-if" in cmd
        assert "BINAURAL_SPLIT_PCM" in cmd
        assert "-o" in cmd
        assert "-fs" in cmd
        assert "48" in cmd

    def test_isar_with_metadata(self, codec: IVASCodec, tmp_dir: Path) -> None:
        opts = IvasIsarRenderOptions(
            input_format="BINAURAL_SPLIT_PCM",
            metadata_file="meta.bin",
        )
        cmd = IVASCodec._build_isar_cmd(
            tmp_dir / "ISAR_post_rend",
            tmp_dir / "in.wav",
            tmp_dir / "out.wav",
            opts,
        )
        assert "-im" in cmd
        assert "meta.bin" in cmd

    def test_isar_coded_input(self, codec: IVASCodec, tmp_dir: Path) -> None:
        opts = IvasIsarRenderOptions(input_format="BINAURAL_SPLIT_CODED")
        cmd = IVASCodec._build_isar_cmd(
            tmp_dir / "ISAR_post_rend",
            tmp_dir / "in.ivas",
            tmp_dir / "out.wav",
            opts,
        )
        assert "BINAURAL_SPLIT_CODED" in cmd

    def test_isar_bfi_file(self, codec: IVASCodec, tmp_dir: Path) -> None:
        opts = IvasIsarRenderOptions(bfi_file="bfi.bin")
        cmd = IVASCodec._build_isar_cmd(
            tmp_dir / "ISAR_post_rend",
            tmp_dir / "in.wav",
            tmp_dir / "out.wav",
            opts,
        )
        assert "-prbfi" in cmd
        assert "bfi.bin" in cmd

    def test_isar_not_installed(self, codec: IVASCodec, tmp_dir: Path) -> None:
        opts = IvasIsarRenderOptions()
        with pytest.raises(CodecNotInstalledError, match="ISAR_post_rend"):
            codec.render_isar(tmp_dir / "in.wav", opts)

    def test_isar_mocked(self, codec: IVASCodec, tmp_dir: Path) -> None:
        codec._bin_dir.mkdir(parents=True, exist_ok=True)
        (codec._bin_dir / exe_name("ISAR_post_rend")).write_text("fake")

        input_file = tmp_dir / "split_binaural.wav"
        input_file.write_bytes(b"fake split pcm")

        opts = IvasIsarRenderOptions()

        def fake_run(*args: object, **kwargs: object) -> MagicMock:
            cmd = args[0]
            out_idx = cmd.index("-o") + 1
            Path(cmd[out_idx]).write_bytes(b"full binaural")
            return MagicMock(returncode=0)

        with patch("subprocess.run", side_effect=fake_run):
            result = codec.render_isar(input_file, opts)

        assert result.is_file()
        assert "_isar" in result.name


# ── ambi_converter tests ──────────────────────────────────────────────────


class TestAmbiConverterCmd:
    """Test ambi_converter invocation."""

    def test_basic_conversion(self, codec: IVASCodec, tmp_dir: Path) -> None:
        codec._bin_dir.mkdir(parents=True, exist_ok=True)
        (codec._bin_dir / exe_name("ambi_converter")).write_text("fake")

        input_file = tmp_dir / "ambisonics.wav"
        input_file.write_bytes(b"fake ambisonics")

        opts = IvasAmbiConvertOptions(input_convention=0, output_convention=1)

        def fake_run(*args: object, **kwargs: object) -> MagicMock:
            cmd = args[0]
            # Last arg is output for ambi_converter
            Path(cmd[2]).write_bytes(b"converted ambisonics")
            return MagicMock(returncode=0)

        with patch("subprocess.run", side_effect=fake_run):
            result = codec.convert_ambisonics(input_file, opts)

        assert result.is_file()
        assert "_converted" in result.name

    def test_ambi_convention_in_cmd(
        self,
        codec: IVASCodec,
        tmp_dir: Path,
    ) -> None:
        codec._bin_dir.mkdir(parents=True, exist_ok=True)
        (codec._bin_dir / exe_name("ambi_converter")).write_text("fake")

        input_file = tmp_dir / "ambisonics.wav"
        input_file.write_bytes(b"fake")

        opts = IvasAmbiConvertOptions(input_convention=2, output_convention=0)

        cmd = None

        def capture_cmd(*args: object, **kwargs: object) -> MagicMock:
            nonlocal cmd
            cmd = args[0]
            Path(cmd[2]).write_bytes(b"out")
            return MagicMock(returncode=0)

        with patch("subprocess.run", side_effect=capture_cmd):
            codec.convert_ambisonics(input_file, opts)

        assert cmd is not None
        # ambi_converter: input_file output_file in_conv out_conv
        assert cmd[-2] == "2"  # input convention
        assert cmd[-1] == "0"  # output convention

    def test_ambi_not_installed(self, codec: IVASCodec, tmp_dir: Path) -> None:
        opts = IvasAmbiConvertOptions()
        with pytest.raises(CodecNotInstalledError, match="ambi_converter"):
            codec.convert_ambisonics(tmp_dir / "in.wav", opts)
