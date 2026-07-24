"""Unified haql CLI — entry point for all haql tools."""
from __future__ import annotations

import os
import subprocess
import sys

import click

from haql_cli import __version__


def _find_rs_binary() -> str | None:
    """Locate the haql-rs binary."""
    # Check PATH first
    from shutil import which
    path = which("haql-rs")
    if path:
        return path
    # Check known locations
    candidates = [
        os.path.expanduser("~/.local/bin/haql-rs"),
        os.path.expanduser("~/Desktop/haql/build/src/haql-rs"),
        "haql-rs",
    ]
    for c in candidates:
        if os.path.isfile(c) and os.access(c, os.X_OK):
            return c
    return None


@click.group(invoke_without_command=True)
@click.option("--version", "-v", is_flag=True, help="Show haql version.")
@click.pass_context
def cli(ctx: click.Context, version: bool):
    """haql — unified reservoir intelligence CLI.

    Subcommands:
      haql insight        Launch Haql-insight TUI
      haql insight ...    Run Haql-insight commands directly
      haql rs             PINN reservoir simulator (delegates to haql-rs)
    """
    if version:
        click.echo(f"haql v{__version__}")
        return
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


# ---------------------------------------------------------------------------
# haql insight — parent group
# ---------------------------------------------------------------------------

@cli.group()
def insight():
    """Haql-insight — pipeline data intelligence."""


# ---------------------------------------------------------------------------
# haql insight (no subcommand) → launch TUI
# ---------------------------------------------------------------------------

@insight.command(name="tui", hidden=True)
def insight_tui():
    """Launch the Haql-insight interactive TUI."""
    from haql_insight.__main__ import main
    main()





# ---------------------------------------------------------------------------
# haql insight analyze
# ---------------------------------------------------------------------------

@insight.command()
@click.argument("path")
@click.option("-o", "--output", default=None, help="Output file path.")
def analyze(path: str, output: str | None):
    """Full pipeline analysis — pressure, flow, corrosion, leak & integrity."""
    from haql_insight.commands import _cmd_analyze
    try:
        args = [path]
        if output:
            args += ["-o", output]
        title, data = _cmd_analyze(args)
        _print_result(title, data)
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        raise SystemExit(1)


# ---------------------------------------------------------------------------
# haql insight detect
# ---------------------------------------------------------------------------

@insight.command()
@click.argument("path")
@click.option("-t", "--threshold", default="3.0", help="Z-score threshold (default: 3.0).")
def detect(path: str, threshold: str):
    """Z-score anomaly detection on numeric columns."""
    from haql_insight.commands import _cmd_detect
    try:
        title, data = _cmd_detect([path, "-t", threshold])
        _print_result(title, data)
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        raise SystemExit(1)


# ---------------------------------------------------------------------------
# haql insight patterns
# ---------------------------------------------------------------------------

@insight.command()
@click.argument("path")
def patterns(path: str):
    """Seasonality, trend, and change point detection."""
    from haql_insight.commands import _cmd_patterns
    try:
        title, data = _cmd_patterns([path])
        _print_result(title, data)
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        raise SystemExit(1)


# ---------------------------------------------------------------------------
# haql insight forecast
# ---------------------------------------------------------------------------

@insight.command()
@click.argument("path")
@click.option("-h", "--horizon", default="24", help="Forecast horizon (default: 24).")
@click.option("--seasonal", default="24", help="Seasonal period (default: 24).")
def forecast(path: str, horizon: str, seasonal: str):
    """Time series forecasting with trend + seasonal decomposition."""
    from haql_insight.commands import _cmd_forecast
    try:
        args = [path, "-h", horizon, "--seasonal", seasonal]
        title, data = _cmd_forecast(args)
        _print_result(title, data)
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        raise SystemExit(1)


# ---------------------------------------------------------------------------
# haql insight report
# ---------------------------------------------------------------------------

@insight.command()
@click.argument("path")
@click.option("-f", "--format", "fmt", default="markdown",
              type=click.Choice(["markdown", "json", "html"]),
              help="Output format (default: markdown).")
@click.option("-o", "--output", default=None, help="Write report to file.")
def report(path: str, fmt: str, output: str | None):
    """Statistical summary report."""
    from haql_insight.commands import _cmd_report
    try:
        args = [path, "-f", fmt]
        if output:
            args += ["-o", output]
        result = _cmd_report(args)
        if isinstance(result, tuple):
            title, data = result
            _print_result(title, data)
        else:
            click.echo(result)
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        raise SystemExit(1)


# ---------------------------------------------------------------------------
# haql insight query
# ---------------------------------------------------------------------------

@insight.command()
@click.argument("path")
@click.argument("sql", required=False, default=None)
def query(path: str, sql: str | None):
    """Run DuckDB SQL on Parquet datasets."""
    from haql_insight.commands import _cmd_query
    try:
        args = [path]
        if sql:
            args.append(sql)
        title, data = _cmd_query(args)
        _print_result(title, data)
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        raise SystemExit(1)


# ---------------------------------------------------------------------------
# haql insight ingest
# ---------------------------------------------------------------------------

@insight.command()
@click.argument("path")
@click.option("-f", "--format", "fmt", default=None,
              type=click.Choice(["csv", "json", "parquet"]),
              help="Input format (auto-detected if omitted).")
@click.option("--compression", default="zstd",
              type=click.Choice(["zstd", "snappy", "lz4"]),
              help="Output compression (default: zstd).")
def ingest(path: str, fmt: str | None, compression: str):
    """Import CSV/JSON to Parquet."""
    from haql_insight.commands import _cmd_ingest
    try:
        args = [path]
        if fmt:
            args += ["-f", fmt]
        args += ["--compression", compression]
        result = _cmd_ingest(args)
        click.echo(result)
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        raise SystemExit(1)


# ---------------------------------------------------------------------------
# haql insight configure
# ---------------------------------------------------------------------------

@insight.command()
def configure():
    """Open API key configuration wizard."""
    from haql_insight.commands import _cmd_configure
    try:
        result = _cmd_configure([])
        if result == "__open_config_wizard__":
            click.echo("Opening configuration wizard...")
            from haql_insight.widgets.config_screen import ConfigWizard
            from textual.app import App
            # For CLI mode, just show vault status
            from haql_insight.vault import KeyVault
            kv = KeyVault()
            keys = kv.list_keys()
            if keys:
                click.echo("Stored keys:")
                for k in keys:
                    click.echo(f"  - {k}")
            else:
                click.echo("No keys configured. Run 'haql insight' then /configure in the TUI.")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        raise SystemExit(1)


# ---------------------------------------------------------------------------
# haql insight vault
# ---------------------------------------------------------------------------

@insight.command()
@click.argument("action", type=click.Choice(["list", "set", "delete"]))
@click.argument("key", required=False)
@click.argument("value", required=False)
def vault(action: str, key: str | None, value: str | None):
    """Manage encrypted API key vault."""
    from haql_insight.vault import KeyVault
    kv = KeyVault()

    if action == "list":
        keys = kv.list_keys()
        if not keys:
            click.echo("No keys stored.")
        else:
            for k in sorted(keys):
                click.echo(f"  {k}")
    elif action == "set":
        if not key:
            raise click.UsageError("Key name required: haql insight vault set <key> <value>")
        kv.set(key, value or "")
        click.echo(f"Key '{key}' stored.")
    elif action == "delete":
        if not key:
            raise click.UsageError("Key name required: haql insight vault delete <key>")
        kv.delete(key)
        click.echo(f"Key '{key}' deleted.")


# ---------------------------------------------------------------------------
# haql rs — delegates to haql-rs binary
# ---------------------------------------------------------------------------

@cli.command(context_settings=dict(ignore_unknown_options=True, allow_interspersed_args=True))
@click.argument("args", nargs=-1)
def rs(args: tuple):
    """PINN reservoir simulator (delegates to haql-rs binary).

    Examples:
      haql rs run --epochs 200
      haql rs validate
      haql rs status
      haql rs predict --x 0.5 --y 0.5 --t 100
    """
    binary = _find_rs_binary()
    if not binary:
        click.echo("Error: haql-rs binary not found.", err=True)
        click.echo("Build it: cd ~/Desktop/haql && mkdir -p build && cd build && cmake .. && make", err=True)
        raise SystemExit(1)

    cmd = [binary] + list(args)
    try:
        result = subprocess.run(cmd, check=False)
        raise SystemExit(result.returncode)
    except FileNotFoundError:
        click.echo(f"Error: cannot execute {binary}", err=True)
        raise SystemExit(1)


# ---------------------------------------------------------------------------
# haql chat — delegates to haql-chat.py
# ---------------------------------------------------------------------------

@cli.command(context_settings=dict(ignore_unknown_options=True, allow_interspersed_args=True))
@click.argument("args", nargs=-1)
def chat(args: tuple):
    """Interactive AI reservoir engineering assistant.

    Launches haql-chat.py with RAG context from the haql knowledge base.
    """
    chat_script = os.path.expanduser("~/Desktop/haql/tools/haql-chat.py")
    if not os.path.isfile(chat_script):
        click.echo(f"Error: {chat_script} not found.", err=True)
        raise SystemExit(1)

    cmd = [sys.executable, chat_script] + list(args)
    try:
        result = subprocess.run(cmd, check=False)
        raise SystemExit(result.returncode)
    except FileNotFoundError:
        click.echo("Error: python3 not found.", err=True)
        raise SystemExit(1)


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _print_result(title: str, data):
    """Print a (title, data) result to stdout."""
    from rich.console import Console
    from rich.table import Table
    from rich.tree import Tree
    from rich.panel import Panel
    from rich.text import Text

    console = Console()
    console.print(f"\n[bold green]━━━ {title} ━━━[/bold green]\n")

    if isinstance(data, (Table, Tree, Panel)):
        console.print(data)
    elif isinstance(data, str):
        console.print(data)
    else:
        console.print(str(data))


# ---------------------------------------------------------------------------
# entry point
# ---------------------------------------------------------------------------

def main():
    cli()


if __name__ == "__main__":
    main()
