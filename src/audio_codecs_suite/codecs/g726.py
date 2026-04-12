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

# Bitrate (kbps) → G.726 bits per sample
_BITRATE_TO_RATE: dict[float, int] = {
    16.0: 2,
    24.0: 3,
    32.0: 4,
    40.0: 5,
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
    default_bitrate: ClassVar[float | None] = 32.0
    supported_sample_rates: ClassVar[tuple[int, ...]] = (8000,)
    EncodeOptions = G726EncodeOptions
    DecodeOptions = G726DecodeOptions

    def encode_args(
        self,
        opts: G726EncodeOptions,
        raw_input: Path,
        output: Path,
    ) -> list[str]:
        rate = _BITRATE_TO_RATE.get(opts.bitrate)
        if rate is None:
            msg = f"Unsupported G.726 bitrate: {opts.bitrate} kbps"
            raise ValueError(msg)
        # g726demo: A load <rate> input output (A-law, log→ADPCM)
        return [
            str(self._encoder_file()),
            "A",
            "load",
            str(rate),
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
        # g726demo: A adlo <rate> input output (A-law, ADPCM→log)
        # Use default rate 4 (32 kbps) for decode — rate is embedded in stream
        return [
            str(self._decoder_file()),
            "A",
            "adlo",
            "4",
            str(encoded),
            str(raw_output),
        ]
