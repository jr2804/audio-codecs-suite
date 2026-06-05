"""ITU-T G.726 ADPCM codec provider (from openitu/STL)."""

from __future__ import annotations

from typing import ClassVar

from audio_codecs_suite.setup.manager import register_provider
from audio_codecs_suite.setup.providers._itu_helpers import STLProvider


@register_provider
class G726Provider(STLProvider):
    """ITU-T G.726 ADPCM codec from openitu/STL.

    G.726 is a wideband codec (16 kHz sample rate) supporting
    40/32/24/16 kbps ADPCM modes.
    """

    codec_name = "g726"
    standard_version: ClassVar[str] = "ITU-T G.726 (12/1990, confirmed 2019)"
    source_version: ClassVar[str] = "ITU-T STL 2024 (G.191 05/2024)"
    ENCODER_NAME = "g726demo"
    DECODER_NAME = "g726demo"
    _cmake_target = "g726demo"
