"""ITU-T G.729.1 codec wrapper using ITU-T reference implementation.

G.729.1 is an embedded variable-rate codec extending G.729.
The encoder reads raw 16-bit PCM at 16 kHz and outputs G.729.1 bitstreams.
The decoder reads G.729.1 bitstreams and outputs raw 16-bit PCM at 16 kHz.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.options import G729_1DecodeOptions, G729_1EncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.subprocess_codec import SubprocessCodec


@registry.register
class G729_1Codec(SubprocessCodec):
    """G.729.1 codec wrapper using ITU-T reference implementation.

    G.729.1 supports variable rates from 8 to 32 kbps.
    Sample rate is 16 kHz (wideband output).

    CLI: ``encoder -rXXXXX input.raw output.g7291``
    CLI: ``decoder -rXXXXX input.g7291 output.raw``
    """

    name: ClassVar[str] = "g7291"
    encoder_bin: ClassVar[str] = "encoder"
    decoder_bin: ClassVar[str] = "decoder"
    default_extension: ClassVar[str] = ".g7291"
    supported_bitrates: ClassVar[tuple[float, ...]] = (8.0, 12.0, 14.0, 16.0, 18.0, 20.0, 24.0, 32.0)
    supported_sample_rates: ClassVar[tuple[int, ...]] = (16000,)
    EncodeOptions = G729_1EncodeOptions
    DecodeOptions = G729_1DecodeOptions
    default_bitrate: ClassVar[float] = 32.0

    @override
    def encode_args(
        self,
        opts: G729_1EncodeOptions,
        raw_input: Path,
        output: Path,
    ) -> list[str]:
        return [
            str(self._encoder_path()),
            f"-r{int(opts.bitrate * 1000)}",
            str(raw_input),
            str(output),
        ]

    @override
    def decode_args(
        self,
        encoded: Path,
        raw_output: Path,
        *,
        opts: G729_1DecodeOptions | None = None,
    ) -> list[str]:
        return [str(self._decoder_path()), str(encoded), str(raw_output)]
