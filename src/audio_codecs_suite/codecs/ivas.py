"""IVAS (Immersive Voice and Audio Services) codec wrapper.

Wraps the 3GPP TS 26.258 reference implementation CLI executables.
Supports all IVAS audio formats: mono, stereo, ISM, SBA, MASA, MC,
ISM-SBA, and ISM-MASA.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar, override

import soundfile as sf

from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.codec import (
    ChannelRange,
    CodecProtocol,
    FormatMode,
    MetadataRequirement,
)
from audio_codecs_suite.core.options import (
    IvasAmbiConvertOptions,
    IVASDecodeOptions,
    IVASEncodeOptions,
    IvasIsarRenderOptions,
    IvasRenderOptions,
)
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.runners import run_codec_command
from audio_codecs_suite.exceptions import (
    AudioFormatError,
    CodecError,
    CodecNotInstalledError,
)
from audio_codecs_suite.io.audio import resample, to_int16
from audio_codecs_suite.setup.platform import exe_name

# ── IVAS format → channel count mapping ──────────────────────────────────

_FORMAT_CHANNELS: dict[str, int] = {
    "mono": 1,
    "stereo": 2,
    "mc_5_1": 6,
    "mc_7_1": 8,
    "mc_5_1_2": 8,
    "mc_5_1_4": 10,
    "mc_7_1_4": 12,
}

_SBA_ORDER_CHANNELS: dict[int, int] = {
    1: 4,  # FOA
    2: 9,  # HOA2
    3: 16,  # HOA3
}

# IVAS EVS-mono bitrates (kbps).
# IVAS mono only supports EVS primary source-coding rates (3GPP TS 26.252).
# Higher EVS rates (32–128) require multi-channel IVAS formats.
_EVS_BITRATES: tuple[float, ...] = (
    5.9,
    7.2,
    8.0,
    9.6,
    13.2,
    16.4,
    24.4,
)

# IVAS stereo bitrates (kbps)
_STEREO_BITRATES: tuple[float, ...] = (
    13.2,
    16.4,
    24.4,
    32.0,
    48.0,
    64.0,
    80.0,
    96.0,
    128.0,
    160.0,
    192.0,
    256.0,
)

# IVAS immersive bitrates (SBA, MASA, MC, ISM-SBA, ISM-MASA) (kbps)
_IMMERSIVE_BITRATES: tuple[float, ...] = (
    13.2,
    16.4,
    24.4,
    32.0,
    48.0,
    64.0,
    80.0,
    96.0,
    128.0,
    160.0,
    192.0,
    256.0,
    384.0,
    512.0,
)

# ISM bitrates depend on object count (kbps)
_ISM_BITRATES: dict[int, tuple[float, ...]] = {
    1: (13.2, 16.4),
    2: (13.2, 16.4, 24.4, 32.0, 48.0, 64.0, 80.0, 96.0, 128.0),
    3: (24.4, 32.0, 48.0, 64.0, 80.0, 96.0, 128.0, 160.0, 192.0, 256.0, 384.0),
    4: (24.4, 32.0, 48.0, 64.0, 80.0, 96.0, 128.0, 160.0, 192.0, 256.0, 384.0, 512.0),
}

_MC_CONFIGS: frozenset[str] = frozenset({"5_1", "7_1", "5_1_2", "5_1_4", "7_1_4"})

_DECODE_OUTPUT_CONFIGS: frozenset[str] = frozenset(
    {
        "MONO",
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
    }
)


# Format → (prefix for matching, handler key)
_FORMAT_HANDLERS: dict[str, str] = {
    "ism": "ism",
    "sba": "sba",
    "masa": "masa",
    "mc": "mc",
    "ism_sba": "ism_sba",
    "ism_masa": "ism_masa",
}


@registry.register
class IVASCodec(CodecProtocol):
    """IVAS codec wrapper — all immersive audio formats.

    Supports: mono (EVS interop), stereo, ISM 1–4, SBA (Ambisonics),
    MASA, MC (5.1, 7.1, etc.), ISM-SBA, ISM-MASA.

    The encoder (IVAS_cod) reads multi-channel WAV and outputs IVAS bitstreams.
    The decoder (IVAS_dec) reads IVAS bitstreams and outputs multi-channel WAV.
    """

    name: ClassVar[str] = "ivas"
    supported_sample_rates: ClassVar[tuple[int, ...]] = (8000, 16000, 32000, 48000)
    default_bitrate: ClassVar[float | None] = 13.2
    default_extension: ClassVar[str] = ".ivas"
    EncodeOptions = IVASEncodeOptions
    DecodeOptions = IVASDecodeOptions

    channels: ClassVar[ChannelRange] = ChannelRange(1, 20)
    format_modes: ClassVar[tuple[FormatMode, ...]] = (
        FormatMode(
            "mono",
            "EVS Mono (EVS interop)",
            channels=ChannelRange(1, 1),
            bitrates=_EVS_BITRATES,
        ),
        FormatMode(
            "stereo",
            "Stereo",
            channels=ChannelRange(2, 2),
            bitrates=_STEREO_BITRATES,
        ),
        FormatMode(
            "ism",
            "Individual Source Metadata (1–4 objects)",
            channels=ChannelRange(1, 4),
            metadata=MetadataRequirement.REQUIRED,
            bitrates=_ISM_BITRATES[1] + _ISM_BITRATES[2] + _ISM_BITRATES[3] + _ISM_BITRATES[4],
        ),
        FormatMode(
            "sba",
            "Scene-Based Audio (Ambisonics)",
            channels=ChannelRange(4, 16),
            bitrates=_IMMERSIVE_BITRATES,
        ),
        FormatMode(
            "masa",
            "Metadata-Assisted Spatial Audio",
            channels=ChannelRange(1, 2),
            metadata=MetadataRequirement.REQUIRED,
            bitrates=_IMMERSIVE_BITRATES,
        ),
        FormatMode(
            "mc",
            "Multi-Channel (5.1 / 7.1 / etc.)",
            channels=ChannelRange(6, 12),
            bitrates=_IMMERSIVE_BITRATES,
        ),
        FormatMode(
            "ism_sba",
            "ISM + SBA Combined",
            channels=ChannelRange(5, 20),
            metadata=MetadataRequirement.REQUIRED,
            bitrates=_IMMERSIVE_BITRATES,
        ),
        FormatMode(
            "ism_masa",
            "ISM + MASA Combined",
            channels=ChannelRange(2, 6),
            metadata=MetadataRequirement.REQUIRED,
            bitrates=_IMMERSIVE_BITRATES,
        ),
    )

    supported_bitrates: ClassVar[tuple[float, ...]] = (
        5.9,
        7.2,
        8.0,
        9.6,
        13.2,
        16.4,
        24.4,
        32.0,
        48.0,
        64.0,
        80.0,
        96.0,
        128.0,
        160.0,
        192.0,
        256.0,
        384.0,
        512.0,
    )

    def __init__(self, config: CodecConfig | None = None) -> None:
        super().__init__(config)
        self._bin_dir = self._config.cache_dir / self.name / "bin"

    @property
    def sample_rate(self) -> int:
        return self.supported_sample_rates[-1]  # 48000

    @override
    def encode(
        self,
        input_file: Path,
        opts: IVASEncodeOptions,
        output_file: Path | None = None,
    ) -> Path:
        """Encode a WAV file to IVAS bitstream."""
        if not self._encoder_file().is_file():
            raise CodecNotInstalledError(self.name)

        if not input_file.is_file():
            raise AudioFormatError(str(input_file), "Input file not found")

        # Validate bitrate against the selected audio format.
        self.validate_bitrate_for_format(opts)

        if output_file is None:
            output_file = self._config.temp_dir / f"{input_file.stem}.ivas"
        output_file.parent.mkdir(parents=True, exist_ok=True)

        # Resample if input doesn't match target sample rate
        target_sr = opts.sample_rate or 48000
        encode_input = input_file
        try:
            info = sf.info(str(input_file))
        except Exception:
            # Not a valid audio file (e.g. mock in tests) — skip resample
            info = None
        if info is not None and (info.samplerate != target_sr or info.subtype != "PCM_16"):
            samples, sr = sf.read(str(input_file), always_2d=False, dtype="float64")
            samples_2d = samples.reshape(-1, 1) if samples.ndim == 1 else samples
            if int(sr) != target_sr:
                samples_2d = resample(samples_2d, int(sr), target_sr)
            pcm_int16 = to_int16(samples_2d)
            tmp_wav = output_file.with_suffix(".input.wav")
            sf.write(str(tmp_wav), pcm_int16, target_sr, subtype="PCM_16")
            encode_input = tmp_wav

        try:
            cmd = self._build_encode_cmd(encode_input, output_file, opts)
            run_codec_command(cmd, operation="encoding", codec_name=self.name, timeout=600)
        finally:
            if encode_input != input_file:
                encode_input.unlink(missing_ok=True)

        if not output_file.is_file():
            msg = f"{self.name} encoding produced no output"
            raise CodecError(msg)

        return output_file

    @override
    def decode(
        self,
        encoded_file: Path,
        output_file: Path | None = None,
        *,
        opts: IVASDecodeOptions | None = None,
    ) -> Path:
        """Decode an IVAS bitstream back to WAV."""
        if not self._decoder_file().is_file():
            raise CodecNotInstalledError(self.name)

        if not encoded_file.is_file():
            raise AudioFormatError(str(encoded_file), "Encoded file not found")

        opts = opts or IVASDecodeOptions()

        if output_file is None:
            output_file = self._config.temp_dir / f"{encoded_file.stem}_decoded.wav"
        output_file.parent.mkdir(parents=True, exist_ok=True)

        cmd = self._build_decode_cmd(encoded_file, output_file, opts)
        run_codec_command(cmd, operation="decoding", codec_name=self.name, timeout=600)

        if not output_file.is_file():
            msg = f"{self.name} decoding produced no output"
            raise CodecError(msg)

        return output_file

    def render(
        self,
        input_file: Path,
        opts: IvasRenderOptions,
        output_file: Path | None = None,
    ) -> Path:
        """Render audio between IVAS formats using IVAS_rend.

        Converts spatial audio formats without encoding/decoding.
        For example: 5.1 → binaural, Ambisonics → stereo, etc.

        Args:
            input_file: Path to input audio file.
            opts: Renderer options (input/output format, HRTF, etc.).
            output_file: Optional output path. Defaults to temp dir.

        Returns:
            Path to the rendered output file.

        Raises:
            CodecNotInstalledError: If IVAS_rend is not built.
            AudioFormatError: If input file not found.
            CodecError: If rendering fails.
        """
        renderer = self._renderer_file()
        if not renderer.is_file():
            raise CodecNotInstalledError("ivas (IVAS_rend)")

        if not input_file.is_file():
            raise AudioFormatError(str(input_file), "Input file not found")

        if output_file is None:
            output_file = self._config.temp_dir / f"{input_file.stem}_rendered.wav"
        output_file.parent.mkdir(parents=True, exist_ok=True)

        cmd = self._build_render_cmd(renderer, input_file, output_file, opts)
        run_codec_command(cmd, operation="rendering", codec_name=self.name, timeout=600)

        if not output_file.is_file():
            msg = f"{self.name} rendering produced no output"
            raise CodecError(msg)

        return output_file

    def render_isar(
        self,
        input_file: Path,
        opts: IvasIsarRenderOptions,
        output_file: Path | None = None,
    ) -> Path:
        """Convert split binaural to full binaural using ISAR_post_rend.

        Handles both BINAURAL_SPLIT_CODED (bitstream input) and
        BINAURAL_SPLIT_PCM (WAV input) formats.

        Args:
            input_file: Path to input file (bitstream or WAV).
            opts: ISAR render options (input format, metadata, etc.).
            output_file: Optional output path. Defaults to temp dir.

        Returns:
            Path to the binaural output WAV file.

        Raises:
            CodecNotInstalledError: If ISAR_post_rend is not built.
            AudioFormatError: If input file not found.
            CodecError: If rendering fails.
        """
        post_rend = self._post_rend_file()
        if not post_rend.is_file():
            raise CodecNotInstalledError("ivas (ISAR_post_rend)")

        if not input_file.is_file():
            raise AudioFormatError(str(input_file), "Input file not found")

        if output_file is None:
            output_file = self._config.temp_dir / f"{input_file.stem}_isar.wav"
        output_file.parent.mkdir(parents=True, exist_ok=True)

        cmd = self._build_isar_cmd(post_rend, input_file, output_file, opts)
        run_codec_command(cmd, operation="ISAR rendering", codec_name=self.name, timeout=600)

        if not output_file.is_file():
            msg = f"{self.name} ISAR rendering produced no output"
            raise CodecError(msg)

        return output_file

    def convert_ambisonics(
        self,
        input_file: Path,
        opts: IvasAmbiConvertOptions,
        output_file: Path | None = None,
    ) -> Path:
        """Convert between Ambisonics conventions using ambi_converter.

        Supported conventions:
            0: ACN-SN3D, 1: ACN-N3D, 2: FuMa-MaxN,
            3: FuMa-FuMa, 4: SID-SN3D, 5: SID-N3D.

        Either input or output convention must be ACN-SN3D (0).

        Args:
            input_file: Path to input Ambisonics WAV file.
            opts: Conversion options (input/output convention).
            output_file: Optional output path. Defaults to temp dir.

        Returns:
            Path to the converted Ambisonics WAV file.

        Raises:
            CodecNotInstalledError: If ambi_converter is not built.
            AudioFormatError: If input file not found.
            CodecError: If conversion fails.
        """
        converter = self._ambi_converter_file()
        if not converter.is_file():
            raise CodecNotInstalledError("ivas (ambi_converter)")

        if not input_file.is_file():
            raise AudioFormatError(str(input_file), "Input file not found")

        if output_file is None:
            output_file = self._config.temp_dir / f"{input_file.stem}_converted.wav"
        output_file.parent.mkdir(parents=True, exist_ok=True)

        cmd = [
            str(converter),
            str(input_file),
            str(output_file),
            str(opts.input_convention),
            str(opts.output_convention),
        ]
        run_codec_command(cmd, operation="Ambisonics conversion", codec_name=self.name, timeout=600)

        if not output_file.is_file():
            msg = f"{self.name} Ambisonics conversion produced no output"
            raise CodecError(msg)

        return output_file

    @staticmethod
    def validate_bitrate_for_format(opts: IVASEncodeOptions) -> None:
        """Validate that the bitrate is valid for the selected format."""
        fmt = opts.audio_format.lower()
        br = opts.bitrate

        if fmt == "mono":
            valid = _EVS_BITRATES
        elif fmt == "stereo":
            valid = _STEREO_BITRATES
        elif fmt.startswith("ism") and not fmt.startswith("ism_"):
            valid = _ISM_BITRATES.get(opts.ism_count, _IMMERSIVE_BITRATES)
        elif fmt in ("ism_sba", "ism_masa"):
            valid = _IMMERSIVE_BITRATES
        else:
            # SBA, MASA, MC
            valid = _IMMERSIVE_BITRATES

        if br not in valid:
            msg = f"Bitrate {br} kbps not valid for {fmt} format. Valid: {valid}"
            raise CodecError(msg)

        # 5.9 kbps is a DTX-only source-coding rate in IVAS (like EVS).
        if br == 5.9 and not opts.dtx:
            msg = f"IVAS {fmt} 5.9 kbps requires DTX mode (set opts.dtx=True)"
            raise CodecError(msg)

    def _encoder_file(self) -> Path:
        return self._bin_dir / exe_name("IVAS_cod")

    def _decoder_file(self) -> Path:
        return self._bin_dir / exe_name("IVAS_dec")

    def _build_encode_cmd(
        self,
        input_file: Path,
        output_file: Path,
        opts: IVASEncodeOptions,
    ) -> list[str]:
        """Build the IVAS_cod command line for the given format."""
        cmd = [str(self._encoder_file())]

        # Format-specific flags
        cmd.extend(_build_format_flags(opts))

        # DTX
        if opts.dtx:
            if opts.dtx_sid_interval is not None:
                cmd.extend(["-dtx", str(opts.dtx_sid_interval)])
            else:
                cmd.append("-dtx")

        # Bitstream format
        if opts.bitstream_format == "mime":
            cmd.append("-mime")

        # Bitrate (in bps for IVAS)
        bitrate_bps = int(opts.bitrate * 1000)
        cmd.append(str(bitrate_bps))

        # Sample rate (in kHz)
        sr = opts.sample_rate or 48000
        cmd.append(str(sr // 1000))

        # Input and output files
        cmd.append(str(input_file))
        cmd.append(str(output_file))

        return cmd

    def _build_decode_cmd(
        self,
        encoded_file: Path,
        output_file: Path,
        opts: IVASDecodeOptions,
    ) -> list[str]:
        """Build the IVAS_dec command line.

        IVAS_dec has two modes:
        - EVS mode:  ``IVAS_dec [Options] Fs bitstream_file output_file``
        - IVAS mode: ``IVAS_dec [Options] OutputConf Fs bitstream_file output_file``

        Mono output uses EVS mode (the reference code segfaults on
        MONO OutputConf with EVS-mono bitstreams). All other output
        configs use IVAS mode.
        """
        if opts.output_config.upper() == "MONO":
            return self._build_decode_evs_cmd(encoded_file, output_file, opts)
        return self._build_decode_ivas_cmd(encoded_file, output_file, opts)

    def _build_decode_evs_cmd(
        self,
        encoded_file: Path,
        output_file: Path,
        opts: IVASDecodeOptions,
    ) -> list[str]:
        """Build EVS-mode decoder command (mono output)."""
        cmd = [str(self._decoder_file()), "-evs"]

        if opts.bitstream_format == "mime":
            cmd.append("-mime")

        if not opts.delay_compensation:
            cmd.append("-no_delay_cmp")

        sr = opts.sample_rate or 48000
        cmd.append(str(sr // 1000))
        cmd.append(str(encoded_file))
        cmd.append(str(output_file))
        return cmd

    def _build_decode_ivas_cmd(
        self,
        encoded_file: Path,
        output_file: Path,
        opts: IVASDecodeOptions,
    ) -> list[str]:
        """Build IVAS-mode decoder command (all output configs except MONO)."""
        cmd = [str(self._decoder_file())]

        if opts.bitstream_format == "mime":
            cmd.append("-mime")

        if not opts.delay_compensation:
            cmd.append("-no_delay_cmp")

        if opts.hrtf_file:
            cmd.extend(["-hrtf", opts.hrtf_file])
        if opts.head_tracking_file:
            cmd.extend(["-T", opts.head_tracking_file])
        if opts.tracking_type:
            cmd.extend(["-otr", opts.tracking_type])
        if opts.render_config_file:
            cmd.extend(["-render_config", opts.render_config_file])
        if opts.room_size:
            cmd.extend(["-room_size", opts.room_size])

        cmd.append(opts.output_config.upper())

        sr = opts.sample_rate or 48000
        cmd.append(str(sr // 1000))
        cmd.append(str(encoded_file))
        cmd.append(str(output_file))
        return cmd

    # ── Utility methods ───────────────────────────────────────────────────

    def _renderer_file(self) -> Path:
        """Path to IVAS_rend executable."""
        return self._bin_dir / exe_name("IVAS_rend")

    def _post_rend_file(self) -> Path:
        """Path to ISAR_post_rend executable."""
        return self._bin_dir / exe_name("ISAR_post_rend")

    def _ambi_converter_file(self) -> Path:
        """Path to ambi_converter executable."""
        return self._bin_dir / exe_name("ambi_converter")

    # ── CLI builders for utility methods ──────────────────────────────────

    @staticmethod
    def _build_render_cmd(
        renderer: Path,
        input_file: Path,
        output_file: Path,
        opts: IvasRenderOptions,
    ) -> list[str]:
        """Build IVAS_rend command line."""
        cmd = [str(renderer)]

        cmd.extend(["-i", str(input_file)])
        cmd.extend(["-if", opts.input_format])

        if opts.metadata_files:
            cmd.extend(["-im", *opts.metadata_files])

        cmd.extend(["-o", str(output_file)])
        cmd.extend(["-of", opts.output_format])

        # Optional flags (condition, key, value_or_none)
        optional_flags: list[tuple[bool, str, str | None]] = [
            (opts.sample_rate_khz is not None, "-fs", str(opts.sample_rate_khz) if opts.sample_rate_khz is not None else None),
            (opts.frame_size_ms != 20, "-fr", str(opts.frame_size_ms)),
            (bool(opts.hrtf_file), "-hrtf", opts.hrtf_file),
            (bool(opts.head_tracking_file), "-T", opts.head_tracking_file),
            (bool(opts.tracking_type), "-otr", opts.tracking_type),
            (bool(opts.render_config_file), "-render_config", opts.render_config_file),
            (bool(opts.room_size), "-room_size", opts.room_size),
            (opts.non_diegetic_pan is not None, "-non_diegetic_pan", str(opts.non_diegetic_pan) if opts.non_diegetic_pan is not None else None),
            (bool(opts.external_orientation_file), "-exof", opts.external_orientation_file),
            (opts.acoustic_env_id is not None, "-aeid", str(opts.acoustic_env_id) if opts.acoustic_env_id is not None else None),
            (bool(opts.lfe_position), "-lp", opts.lfe_position),
            (bool(opts.lfe_panning_matrix_file), "-lm", opts.lfe_panning_matrix_file),
            (opts.metadata_sync_delay_ms != 0.0, "-smd", str(opts.metadata_sync_delay_ms)),
            (opts.input_gain is not None, "-g", str(opts.input_gain) if opts.input_gain is not None else None),
            (opts.no_delay_compensation, "-no_delay_cmp", None),
            (opts.complexity_level != 3, "-level", str(opts.complexity_level)),
        ]

        for condition, key, value in optional_flags:
            if not condition:
                continue
            if value is None:
                cmd.append(key)
            else:
                cmd.extend([key, value])

        # Directivity pattern IDs (potentially multiple)
        if opts.directivity_pattern_ids:
            for pid in opts.directivity_pattern_ids:
                cmd.extend(["-dpid", str(pid)])

        return cmd

    @staticmethod
    def _build_isar_cmd(
        post_rend: Path,
        input_file: Path,
        output_file: Path,
        opts: IvasIsarRenderOptions,
    ) -> list[str]:
        """Build ISAR_post_rend command line."""
        cmd = [str(post_rend)]

        cmd.extend(["-i", str(input_file)])
        cmd.extend(["-if", opts.input_format])

        if opts.metadata_file:
            cmd.extend(["-im", opts.metadata_file])

        cmd.extend(["-o", str(output_file)])
        cmd.extend(["-fs", str(opts.sample_rate_khz)])

        if opts.bfi_file:
            cmd.extend(["-prbfi", opts.bfi_file])

        return cmd


def _get_input_channels(opts: IVASEncodeOptions) -> int:
    """Determine the number of input channels for the given format."""
    fmt = opts.audio_format.lower()
    if fmt in ("mono", "stereo"):
        return _FORMAT_CHANNELS[fmt]
    return _channels_for_format(fmt, opts)


def _channels_for_format(fmt: str, opts: IVASEncodeOptions) -> int:
    """Calculate channel count for non-trivial IVAS formats."""
    # Combined formats
    if fmt == "ism_sba":
        sba_ch = _SBA_ORDER_CHANNELS.get(opts.sba_order, 4)
        return opts.ism_count + sba_ch
    if fmt == "ism_masa":
        return opts.ism_count + opts.masa_channels

    # ISM standalone
    if fmt.startswith("ism"):
        return opts.ism_count

    # SBA, MASA, MC — compute via helper
    return _channels_simple(fmt, opts)


def _channels_simple(fmt: str, opts: IVASEncodeOptions) -> int:
    """Channel count for SBA, MASA, and MC formats."""
    if fmt.startswith("sba"):
        if not opts.sba_3d:
            return sum(2 * n + 1 for n in range(opts.sba_order + 1))
        return _SBA_ORDER_CHANNELS.get(opts.sba_order, 4)
    if fmt.startswith("masa"):
        return opts.masa_channels
    if fmt.startswith("mc"):
        return _FORMAT_CHANNELS.get(f"mc_{opts.mc_config}", 6)
    return 1


def _build_format_flags(opts: IVASEncodeOptions) -> list[str]:  # noqa: PLR0911  one return per format branch, refactor when formats stabilize
    """Build encoder flags for the selected audio format."""
    fmt = opts.audio_format.lower()

    if fmt == "stereo":
        return ["-stereo"]
    if fmt.startswith("ism") and not fmt.startswith("ism_"):
        return _build_ism_flags(opts)
    if fmt.startswith("sba"):
        sign = "+" if opts.sba_3d else "-"
        return ["-sba", f"{sign}{opts.sba_order}"]
    if fmt.startswith("masa"):
        flags = ["-masa", str(opts.masa_channels)]
        if opts.masa_metadata_file:
            flags.append(opts.masa_metadata_file)
        return flags
    if fmt.startswith("mc"):
        return ["-mc", opts.mc_config]
    if fmt == "ism_sba":
        return _build_ism_sba_flags(opts)
    if fmt == "ism_masa":
        return _build_ism_masa_flags(opts)
    # mono is default, no flag needed
    return []


def _build_ism_flags(opts: IVASEncodeOptions) -> list[str]:
    """Build encoder flags for ISM format (standalone)."""
    flags = ["-ism"]
    if opts.ism_extended:
        flags.append(f"+{opts.ism_count}")
    else:
        flags.append(str(opts.ism_count))
    flags.extend(meta if meta else "NULL" for meta in (opts.ism_metadata_files or []))
    return flags


def _build_ism_sba_flags(opts: IVASEncodeOptions) -> list[str]:
    """Build encoder flags for ISM+SBA combined format."""
    sign = "+" if opts.sba_3d else "-"
    flags = ["-ism_sba", str(opts.ism_count), f"{sign}{opts.sba_order}"]
    flags.extend(meta if meta else "NULL" for meta in (opts.ism_metadata_files or []))
    return flags


def _build_ism_masa_flags(opts: IVASEncodeOptions) -> list[str]:
    """Build encoder flags for ISM+MASA combined format."""
    flags = ["-ism_masa", str(opts.ism_count), str(opts.masa_channels)]
    flags.extend(meta if meta else "NULL" for meta in (opts.ism_metadata_files or []))
    if opts.masa_metadata_file:
        flags.append(opts.masa_metadata_file)
    return flags
