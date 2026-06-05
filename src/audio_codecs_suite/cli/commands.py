"""CLI command implementations for Audio Codecs Suite."""

from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

from audio_codecs_suite.cli import args
from audio_codecs_suite.cli.app import app
from audio_codecs_suite.config import CodecConfig
from audio_codecs_suite.core.pipeline import Pipeline
from audio_codecs_suite.core.registry import registry
from audio_codecs_suite.setup.doctor import run_doctor
from audio_codecs_suite.setup.manager import SetupManager, get_provider, list_provider_names

console = Console()


@app.command("list")
def list_codecs(
    cache_dir: args.CacheDir = None,
) -> None:
    """List all supported codecs and their installation status."""
    config = CodecConfig(cache_dir=cache_dir) if cache_dir else CodecConfig()
    codecs = registry.list_all_with_status(config=config)

    table = Table(title="Supported Codecs")
    table.add_column("Codec", style="cyan", no_wrap=True)
    table.add_column("Installed", style="green")

    for entry in codecs:
        installed = "✓" if entry["installed"] else "✗"
        style = "green" if entry["installed"] else "red"
        table.add_row(str(entry["name"]), f"[{style}]{installed}[/{style}]")

    console.print(table)


@app.command()
def setup(
    codec_name: args.CodecName = None,
    setup_all: args.SetupAll = False,
    show_licenses: args.ShowLicenses = False,
    cache_dir: args.CacheDir = None,
) -> None:
    """Download and build a codec's reference implementation.

    Run 'audio-codecs setup <codec-name>' to set up a specific codec,
    or use --all to set up all supported codecs.
    """
    config = CodecConfig(cache_dir=cache_dir) if cache_dir else CodecConfig()
    manager = SetupManager(config=config)

    if show_licenses:
        _show_licenses(codec_name, setup_all, config)
        return

    if setup_all:
        result = manager.setup_all()
        for name, bin_dir in result.succeeded.items():
            console.print(f"[green]✓ {name} built successfully[/green]")
            console.print(f"  Binaries: {bin_dir}")
        for name, error in result.failed.items():
            console.print(f"[red]✗ {name} setup failed: {error}[/red]")
        if result.failed and not result.succeeded:
            raise typer.Exit(code=1)
        return
    elif codec_name:
        _setup_codec(codec_name, manager)
    else:
        console.print("[yellow]Specify a codec name or use --all[/yellow]")
        raise typer.Exit(code=1)


def _setup_codec(codec_name: str, manager: SetupManager) -> None:
    """Set up a single codec."""
    console.print(f"[cyan]Setting up {codec_name}...[/cyan]")
    try:
        bin_dir = manager.setup_codec(codec_name)
        console.print(f"[green]✓ {codec_name} built successfully[/green]")
        console.print(f"  Binaries: {bin_dir}")
    except Exception as exc:
        console.print(f"[red]✗ {codec_name} setup failed: {exc}[/red]")
        raise typer.Exit(code=1) from exc


def _show_licenses(codec_name: str | None, show_all: bool, config: CodecConfig) -> None:
    """Show license information for codec(s)."""
    if show_all:
        names = list_provider_names()
    elif codec_name:
        names = [codec_name]
    else:
        console.print("[yellow]Specify a codec name or use --all[/yellow]")
        return

    for name in names:
        try:
            text = get_provider(name, config).license_text()
            console.print(f"\n[bold cyan]License for {name}:[/bold cyan]")
            console.print(text)
        except Exception as exc:
            console.print(f"[red]Could not get license for {name}: {exc}[/red]")


@app.command()
def evaluate(
    input_file: args.InputPath,
    codec_name: str = typer.Argument(help="Codec name"),
    bitrate: args.Bitrate = ...,
    output_dir: args.OutputDir = None,
    pattern: args.Pattern = "*.wav",
    cache_dir: args.CacheDir = None,
) -> None:
    """Evaluate a codec: encode and decode an audio file (or directory of files).

    Produces clean vs. codec-degraded signal pairs for quality evaluation.
    """
    config = CodecConfig(cache_dir=cache_dir) if cache_dir else CodecConfig()
    pipeline = Pipeline(config=config)

    if input_file.is_dir():
        results = pipeline.run_batch(
            input_dir=input_file,
            codec_name=codec_name,
            bitrate=bitrate,
            output_dir=output_dir,
            pattern=pattern,
        )
        console.print(f"[green]Processed {len(results)} files[/green]")
        for result in results:
            console.print(f"  {result.input_file.name} → {result.decoded_file}")
    else:
        result = pipeline.run(
            input_file=input_file,
            codec_name=codec_name,
            bitrate=bitrate,
            output_dir=output_dir,
        )
        console.print(f"[green]Encoded:[/green] {result.encoded_file}")
        console.print(f"[green]Decoded:[/green] {result.decoded_file}")


@app.command()
def status(
    cache_dir: args.CacheDir = None,
) -> None:
    """Show installation status of all codecs."""
    config = CodecConfig(cache_dir=cache_dir) if cache_dir else CodecConfig()
    installed = registry.list_installed(config=config)
    all_names = registry.list_names()

    console.print(f"[green]Installed: {len(installed)}/{len(all_names)}[/green]")
    for name in installed:
        console.print(f"  ✓ {name}")


@app.command()
def doctor(
    cache_dir: args.CacheDir = None,
) -> None:
    """Pre-flight environment and toolchain check.

    Reports which build tools are present and which codecs can be
    built from source (or installed via prebuilt binary) on this
    machine.  Exits 0 when the environment is complete, 1 otherwise.
    """
    config = CodecConfig(cache_dir=cache_dir) if cache_dir else CodecConfig()
    manager = SetupManager(config=config)
    report = run_doctor(manager)

    console.print(f"[bold cyan]Platform:[/bold cyan] {report.platform}\n")

    tool_table = Table(title="Build tools")
    tool_table.add_column("Tool", style="cyan", no_wrap=True)
    tool_table.add_column("Status", style="green")
    tool_table.add_column("Path", style="dim")
    for t in report.tools:
        mark = "✓" if t.available else "✗"
        style = "green" if t.available else "red"
        path = t.path or "(not found)"
        tool_table.add_row(t.name, f"[{style}]{mark}[/{style}]", path)
    console.print(tool_table)

    codec_table = Table(title="Codecs")
    codec_table.add_column("Codec", style="cyan", no_wrap=True)
    codec_table.add_column("Installed", style="green")
    codec_table.add_column("Source build", style="green")
    codec_table.add_column("Prebuilt", style="green")
    codec_table.add_column("Missing", style="red")
    for c in report.codecs:

        def mark(ok: bool) -> str:
            return "[green]✓[/green]" if ok else "[red]✗[/red]"

        codec_table.add_row(
            c.codec_name,
            mark(c.installed),
            mark(c.source_buildable),
            mark(c.prebuilt_available),
            ", ".join(c.missing_tools) or "—",
        )
    console.print(codec_table)

    if not report.all_ok:
        console.print(
            "\n[yellow]Some codecs cannot be built or installed in this environment.[/yellow]",
        )
        console.print(
            "[yellow]See https://github.com/anomalyco/audio-codecs-suite#readme for OS-specific install instructions.[/yellow]",
        )
        raise typer.Exit(code=1)
