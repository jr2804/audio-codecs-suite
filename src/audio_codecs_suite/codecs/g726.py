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
    encoder_bin: ClassVar[str] = "g726test"
    decoder_bin: ClassVar[str] = "g726test"
    default_extension: ClassVar[str] = ".g726"
    supported_bitrates: ClassVar[tuple[float, ...]] = (16.0, 24.0, 32.0, 40.0)
    supported_sample_rates: ClassVar[tuple[int, ...]] = (16000,)
    EncodeOptions = G726EncodeOptions
    DecodeOptions = G726DecodeOptions

    def _build_encode_cmd(
        self,
        input_pcm: Path,
        output: Path,
        opts: G726EncodeOptions,
    ) -> list[str]:
        mode = _BITRATE_TO_MODE.get(opts.bitrate)
        if mode is None:
            msg = f"Unsupported G.726 bitrate: {opts.bitrate} kbps"
            raise ValueError(msg)
        return [
            str(self._encoder_path()),
            "-mode",
            str(mode),
            str(input_pcm),
            str(output),
        ]

    def _build_decode_cmd(
        self,
        input_stream: Path,
        output: Path,
        opts: G726DecodeOptions,
    ) -> list[str]:
        return [str(self._decoder_path()), str(input_stream), str(output)]
