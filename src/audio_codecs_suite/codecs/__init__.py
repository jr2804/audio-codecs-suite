"""Audio Codecs Suite — Codec wrappers module.

Importing this module registers all available codec wrappers.
Each import is isolated: a broken codec dependency never prevents the
rest from loading. Failed codecs are tracked in ``_FAILED_CODECS``.
"""

from __future__ import annotations

import importlib
import logging

_logger = logging.getLogger(__name__)

_FAILED_CODECS: list[str] = []
__all__: list[str] = []

_CODECS: list[tuple[str, str, str]] = [
    ("amr", "AMRCodec", "AMR"),
    ("amr_wb", "AMRWBCodec", "AMR-WB"),
    ("codec2", "Codec2Codec", "Codec2"),
    ("evs", "EVSCodec", "EVS"),
    ("g718", "G718Codec", "G.718"),
    ("g719", "G719Codec", "G.719"),
    ("g722", "G722Codec", "G.722"),
    ("g723", "G723Codec", "G.723.1"),
    ("g726", "G726Codec", "G.726"),
    ("g729", "G729Codec", "G.729"),
    ("g729_1", "G729_1Codec", "G.729.1"),
    ("g7221", "G7221Codec", "G.722.1"),
    ("imbe", "IMBECodec", "IMBE"),
    ("ivas", "IVASCodec", "IVAS"),
    ("lc3", "LC3Codec", "LC3"),
    ("lc3plus", "LC3PlusCodec", "LC3plus"),
    ("mp3", "MP3Codec", "MP3"),
    ("opus", "OpusCodec", "Opus"),
    ("passthrough", "PassthroughCodec", "Passthrough"),
    ("sbc", "SBCCodec", "SBC"),
]

for _module_name, _class_name, _display_name in _CODECS:
    try:
        _mod = importlib.import_module(f"audio_codecs_suite.codecs.{_module_name}")
        globals()[_class_name] = getattr(_mod, _class_name)
        __all__.append(_class_name)
    except Exception:
        _logger.warning("Codec %s failed to load and will be unavailable", _display_name, exc_info=True)
        globals()[_class_name] = None  # type: ignore[assignment]
        _FAILED_CODECS.append(_class_name)

del _CODECS, _module_name, _class_name, _display_name, _mod
