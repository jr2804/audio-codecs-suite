"""ITU-T G.723.1 codec wrapper using openitu/STL reference implementation.

G.723.1 is a dual-rate speech coder at 5.3 kbps (ACELP) or 6.3 kbps (MP-MLQ).
The encoder reads raw 16-bit PCM at 8 kHz and outputs G.723.1 bitstreams.
The decoder reads G.723.1 bitstreams and outputs raw 16-bit PCM.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar

from audio_codecs_suite.core.options import G723DecodeOptions, G723EncodeOptions
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.core.subprocess_codec import SubprocessCodec

# G.723.1 supports two bitrates: 5.3 and 6.3 kbps
_BITRATE_TO_MODE: dict[float, str] = {
    5.3: "l",  # ACELP 5.3 kbps
    6.3: "h",  # MP-MLQ 6.3 kbps
}


@registry.register
class G723Codec(SubprocessCodec):
    """G.723.1 codec wrapper using openitu/STL reference implementation.

    G.723.1 supports two bitrates: 5.3 kbps (ACELP) and 6.3 kbps (MP-MLQ).
    Sample rate is 8 kHz (narrowband).
    """

    name: ClassVar[str] = "g723"
    encoder_bin: ClassVar[str] = "g723test"
    decoder_bin: ClassVar[str] = "g723test"
    default_extension: ClassVar[str] = ".g723"
    supported_bitrates: ClassVar[tuple[float, ...]] = (5.3, 6.3)
    supported_sample_rates: ClassVar[tuple[int, ...]] = (8000,)
    EncodeOptions = G723EncodeOptions
    DecodeOptions = G723DecodeOptions

    def _build_encode_cmd(
        self,
        input_pcm: Path,
        output: Path,
        opts: G723EncodeOptions,
    ) -> list[str]:
        mode = _BITRATE_TO_MODE.get(opts.bitrate)
        if mode is None:
            msg = f"Unsupported G.723.1 bitrate: {opts.bitrate} kbps"
            raise ValueError(msg)
        return [
            str(self._encoder_path()),
            mode,
            str(input_pcm),
            str(output),
        ]

    def _build_decode_cmd(
        self,
        input_stream: Path,
        output: Path,
        opts: G723DecodeOptions,
    ) -> list[str]:
        return [str(self._decoder_path()), str(input_stream), str(output)]
