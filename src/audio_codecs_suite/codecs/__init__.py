"""Audio Codecs Suite — Codec wrappers module.

Importing this module registers all available codec wrappers.
"""

from __future__ import annotations

# AMR-NB is imported conditionally — it needs the reference codec built
# to be functional, but it always registers itself.
from audio_codecs_suite.codecs.amr_nb import AMRNBCodec  # noqa: F401
from audio_codecs_suite.codecs.amr_wb import AMRWBCodec  # noqa: F401
from audio_codecs_suite.codecs.evs import EVSCodec  # noqa: F401
from audio_codecs_suite.codecs.passthrough import PassthroughCodec  # noqa: F401

__all__ = ["AMRNBCodec", "AMRWBCodec", "EVSCodec", "PassthroughCodec"]
