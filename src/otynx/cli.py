"""The `otynx scan` command.

typer turns the scan() function below into a command: its parameters
become the command's options, and its docstring becomes the --help text.
"""

import sys
from pathlib import Path
from typing import Annotated

import typer

from otynx.report import print_report, safe, to_json
from otynx.scanner import run_scan

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    # A crash report must never print variables: they can hold secrets.
    # (Older typer versions print them unless told not to.)
    pretty_exceptions_show_locals=False,
    help="Otynx: see which secrets your AI agent could reach.",
)


@app.callback()
def main() -> None:
    """Sniff out the keys your AI agent could grab."""
    # Having this callback makes `scan` a sub-command: `otynx scan .`


@app.command()
def scan(
    # Annotated[type, extra info] lets typer know how to treat each parameter.
    folder: Annotated[
        Path,
        typer.Argument(help="The project folder to scan.", exists=True, file_okay=False, dir_okay=True),
    ] = Path("."),
    home: Annotated[
        bool,
        typer.Option("--home", help="Also check credential files in your home folder (~/.aws, ~/.kube, ...)."),
    ] = False,
    json_output: Annotated[
        bool,
        typer.Option("--json", help="Print the results as JSON instead of a coloured report."),
    ] = False,
    list_files: Annotated[
        bool,
        typer.Option("--list-files", help="Also print every file that was scanned."),
    ] = False,
) -> None:
    """Scan FOLDER for secrets and risky AI-agent settings. Read-only and offline."""
    _make_output_safe()
    result = run_scan(folder, include_home=home)

    if json_output:
        typer.echo(to_json(result))
    else:
        if list_files:
            for path in result.scanned_paths:
                typer.echo(safe(path))   # file names can hold terminal control codes
            typer.echo()
        print_report(result)

    # Exit code 1 = something CRITICAL was found (useful in CI and hooks).
    raise typer.Exit(code=result.exit_code)


def _make_output_safe() -> None:
    """Some Windows terminals can't show symbols like '→'. Show '?' instead of crashing."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
