"""CLI arguments, options, and flags for Audio Codecs Suite."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

# Application name for environment variables
APP_NAME_UPPERCASE = "AUDIO_CODECS_SUITE"

# Global options

OutputDir = Annotated[
    Path | None,
    typer.Option(
        "--output-dir",
        "-o",
        help="Directory for output files",
        envvar=f"{APP_NAME_UPPERCASE}_OUTPUT_DIR",
    ),
]

CacheDir = Annotated[
    Path | None,
    typer.Option(
        "--cache-dir",
        help="Cache directory for codec artifacts",
        envvar=f"{APP_NAME_UPPERCASE}_CACHE_DIR",
    ),
]

# Command-specific arguments and options

CodecName = Annotated[
    str,
    typer.Argument(help="Codec name (e.g. amr-nb, amr-wb, evs, g722, lc3, lc3+)"),
]

Bitrate = Annotated[
    float,
    typer.Option(
        "--bitrate",
        "-b",
        help="Target bitrate in kbps",
    ),
]

InputPath = Annotated[
    Path,
    typer.Argument(
        help="Input WAV file or directory for batch processing",
        exists=True,
    ),
]

Pattern = Annotated[
    str,
    typer.Option(
        help="Glob pattern for batch file discovery",
    ),
]

SetupAll = Annotated[
    bool,
    typer.Option(
        help="Set up all supported codecs",
    ),
]

ShowLicenses = Annotated[
    bool,
    typer.Option(
        help="Display license information for codec reference code",
    ),
]
