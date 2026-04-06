"""Typer CLI app for Audio Codecs Suite."""

from __future__ import annotations

from importlib.metadata import version

import typer


def _get_version() -> str:
    """Get application version from package metadata."""
    try:
        return version("audio_codecs_suite")
    except Exception:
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
    app()


# Import commands to register them with app
from audio_codecs_suite.cli import commands  # noqa: E402, F401
