"""ITU-T G.729.1 codec wrapper using openitu/STL reference implementation.

G.729.1 is an embedded variable-rate codec extending G.729.
The encoder reads raw 16-bit PCM at 8 kHz and outputs G.729.1 bitstreams.
The decoder reads G.729.1 bitstreams and outputs raw 16-bit PCM.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar

from audio_codecs_suite.core.options import G729_1DecodeOptions, G729_1EncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.subprocess_codec import SubprocessCodec


@registry.register
class G729_1Codec(SubprocessCodec):
    """G.729.1 codec wrapper using openitu/STL reference implementation.

    G.729.1 supports variable rates from 8 to 32 kbps.
    Sample rate is 8 kHz (narrowband).
    """

    name: ClassVar[str] = "g7291"
    encoder_bin: ClassVar[str] = "g7291test"
    decoder_bin: ClassVar[str] = "g7291test"
    default_extension: ClassVar[str] = ".g7291"
    supported_bitrates: ClassVar[tuple[float, ...]] = (8.0, 12.0, 14.0, 16.0, 18.0, 20.0, 24.0, 32.0)
    supported_sample_rates: ClassVar[tuple[int, ...]] = (8000,)
    EncodeOptions = G729_1EncodeOptions
    DecodeOptions = G729_1DecodeOptions

    def _build_encode_cmd(
        self,
        input_pcm: Path,
        output: Path,
        opts: G729_1EncodeOptions,
    ) -> list[str]:
        return [
            str(self._encoder_path()),
            "-bitrate",
            str(int(opts.bitrate)),
            str(input_pcm),
            str(output),
        ]

    def _build_decode_cmd(
        self,
        input_stream: Path,
        output: Path,
        opts: G729_1DecodeOptions,
    ) -> list[str]:
        return [str(self._decoder_path()), str(input_stream), str(output)]
