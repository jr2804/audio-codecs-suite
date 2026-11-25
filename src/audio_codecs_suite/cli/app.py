"""Typer CLI app for Audio Codecs Suite."""

from __future__ import annotations

import sys

import typer

from audio_codecs_suite import __about__


def _get_version() -> str:
    """Get application version from package metadata."""
    try:
        return __about__.__version__  # type: ignore[attr-defined]
    except AttributeError:
        return "0.0.0"


app = typer.Typer(
    name="audio-codecs",
    help="Standardized speech codec evaluation toolkit using official SDO reference implementations.",
    add_completion=True,
    no_args_is_help=True,
    rich_markup_mode="rich",
)


@app.callback(invoke_without_command=True)
def _callback(
    show_version: bool = typer.Option(
        False,
        "--version",
        "-v",
        help="Show version and exit",
        is_eager=True,
    ),
) -> None:
    """Standardized speech codec evaluation toolkit."""
    if show_version:
        typer.echo(_get_version())
        raise typer.Exit()


def main() -> None:
    """Entry point for the CLI application."""
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]

    app()


# Import commands to register them with app
from audio_codecs_suite.cli import commands  # noqa: E402, F401  side-effect import registers CLI commands
