"""audio_codecs_suite package."""

from __future__ import annotations

from audio_codecs_suite import __about__
from audio_codecs_suite import codecs as codecs

try:
    __version__ = __about__.__version__
except AttributeError:
    __version__ = "0.0.0"

# Import codecs and setup to trigger registration
import audio_codecs_suite.codecs  # noqa: F401
import audio_codecs_suite.setup  # noqa: F401
