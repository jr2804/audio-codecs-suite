"""G.722 codec wrapper using the sippy/libg722 reference implementation.

The G.722 encoder/decoder are subprocess-wrapped via a custom CLI wrapper
(``contrib/g722_cli.c``).  G.722 is a wideband codec operating at 16 kHz
with three bitrate modes: 48, 56, and 64 kbps.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar, override

from audio_codecs_suite.core.options import G722DecodeOptions, G722EncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.subprocess_codec import SubprocessCodec


@registry.register
class G722Codec(SubprocessCodec):
    """G.722 codec wrapper using sippy/libg722 reference implementation.

    Supports 3 bitrates at 16 kHz sample rate (wideband codec).
    """

    name: ClassVar[str] = "g722"
    supported_bitrates: ClassVar[tuple[float, ...]] = (48.0, 56.0, 64.0)
    supported_sample_rates: ClassVar[tuple[int, ...]] = (16000,)
    EncodeOptions = G722EncodeOptions
    DecodeOptions = G722DecodeOptions

    encoder_bin: ClassVar[str] = "g722_encoder"
    decoder_bin: ClassVar[str] = "g722_decoder"
    default_extension: ClassVar[str] = ".g722"

    @override
    def encode_args(
        self,
        opts: G722EncodeOptions,
        raw_input: Path,
        output: Path,
    ) -> list[str]:
        """Build G.722 encode command: g722_encoder encode input.raw output.g722."""
        return [str(self._encoder_path()), "encode", str(raw_input), str(output)]

    @override
    def decode_args(
        self,
        encoded: Path,
        raw_output: Path,
        *,
        opts: G722DecodeOptions | None = None,
    ) -> list[str]:
        """Build G.722 decode command: g722_decoder decode input.g722 output.raw."""
        return [str(self._decoder_path()), "decode", str(encoded), str(raw_output)]
