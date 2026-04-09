"""ITU-T G.726 ADPCM codec wrapper using openitu/STL reference implementation.

G.726 is an Adaptive Differential PCM codec operating at 16 kHz (wideband).
The encoder reads raw 16-bit PCM and outputs G.726 bitstreams.
The decoder reads G.726 bitstreams and outputs raw 16-bit PCM.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar

from audio_codecs_suite.core.options import G726DecodeOptions, G726EncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.subprocess_codec import SubprocessCodec

# Bitrate (kbps) → G.726 mode
_BITRATE_TO_MODE: dict[float, int] = {
    16.0: 0,
    24.0: 1,
    32.0: 2,
    40.0: 3,
}


@registry.register
class G726Codec(SubprocessCodec):
    """G.726 codec wrapper using openitu/STL reference implementation.

    G.726 ADPCM supports four bitrates: 16, 24, 32, and 40 kbps.
    Sample rate is 16 kHz (wideband).
    """

    name: ClassVar[str] = "g726"
    encoder_bin: ClassVar[str] = "g726demo"
    decoder_bin: ClassVar[str] = "g726demo"
    default_extension: ClassVar[str] = ".g726"
    supported_bitrates: ClassVar[tuple[float, ...]] = (16.0, 24.0, 32.0, 40.0)
    supported_sample_rates: ClassVar[tuple[int, ...]] = (16000,)
    EncodeOptions = G726EncodeOptions
    DecodeOptions = G726DecodeOptions

    def encode_args(
        self,
        opts: G726EncodeOptions,
        raw_input: Path,
        output: Path,
    ) -> list[str]:
        mode = _BITRATE_TO_MODE.get(opts.bitrate)
        if mode is None:
            msg = f"Unsupported G.726 bitrate: {opts.bitrate} kbps"
            raise ValueError(msg)
        return [
            str(self._encoder_path()),
            "-mode",
            str(mode),
            str(raw_input),
            str(output),
        ]

    def decode_args(
        self,
        encoded: Path,
        raw_output: Path,
        *,
        opts: G726DecodeOptions | None = None,
    ) -> list[str]:
        return [str(self._decoder_path()), str(encoded), str(raw_output)]
