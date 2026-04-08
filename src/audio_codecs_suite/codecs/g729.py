"""ITU-T G.729 codec wrapper using openitu/STL reference implementation.

G.729 is a CS-ACELP codec at 8 kbps, 8 kHz sample rate (narrowband).
The encoder reads raw 16-bit PCM and outputs G.729 bitstreams.
The decoder reads G.729 bitstreams and outputs raw 16-bit PCM.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar

from audio_codecs_suite.core.options import G729DecodeOptions, G729EncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.subprocess_codec import SubprocessCodec


@registry.register
class G729Codec(SubprocessCodec):
    """G.729 codec wrapper using openitu/STL reference implementation.

    G.729 operates at 8 kbps fixed, 8 kHz sample rate (narrowband).
    Annex A (reduced complexity) is used.
    """

    name: ClassVar[str] = "g729"
    encoder_bin: ClassVar[str] = "g729test"
    decoder_bin: ClassVar[str] = "g729test"
    default_extension: ClassVar[str] = ".g729"
    supported_bitrates: ClassVar[tuple[float, ...]] = (8.0,)
    supported_sample_rates: ClassVar[tuple[int, ...]] = (8000,)
    EncodeOptions = G729EncodeOptions
    DecodeOptions = G729DecodeOptions

    def _build_encode_cmd(
        self,
        input_pcm: Path,
        output: Path,
        opts: G729EncodeOptions,
    ) -> list[str]:
        return [
            str(self._encoder_path()),
            str(input_pcm),
            str(output),
        ]

    def _build_decode_cmd(
        self,
        input_stream: Path,
        output: Path,
        opts: G729DecodeOptions,
    ) -> list[str]:
        return [str(self._decoder_path()), str(input_stream), str(output)]
