"""ITU-T G.729 codec wrapper using ITU-T reference implementation.

G.729 is a CS-ACELP codec at 8 kbps, 8 kHz sample rate (narrowband).
The encoder reads raw 16-bit PCM and outputs G.729 bitstreams.
The decoder reads G.729 bitstreams and outputs raw 16-bit PCM.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.options import G729DecodeOptions, G729EncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.subprocess_codec import SubprocessCodec


@registry.register
class G729Codec(SubprocessCodec):
    """G.729 codec wrapper using ITU-T reference implementation.

    G.729 operates at 8 kbps fixed, 8 kHz sample rate (narrowband).

    CLI: ``coder input.raw output.g729``
    CLI: ``decoder input.g729 output.raw``
    """

    name: ClassVar[str] = "g729"
    encoder_bin: ClassVar[str] = "coder"
    decoder_bin: ClassVar[str] = "decoder"
    default_extension: ClassVar[str] = ".g729"
    supported_bitrates: ClassVar[tuple[float, ...]] = (8.0,)
    supported_sample_rates: ClassVar[tuple[int, ...]] = (8000,)
    EncodeOptions = G729EncodeOptions
    DecodeOptions = G729DecodeOptions
    default_bitrate: ClassVar[float] = 8.0

    @override
    def encode_args(
        self,
        opts: G729EncodeOptions,
        raw_input: Path,
        output: Path,
    ) -> list[str]:
        return [
            str(self._encoder_path()),
            str(raw_input),
            str(output),
        ]

    @override
    def decode_args(
        self,
        encoded: Path,
        raw_output: Path,
        *,
        opts: G729DecodeOptions | None = None,
    ) -> list[str]:
        return [str(self._decoder_path()), str(encoded), str(raw_output)]
