"""Show the results: a coloured terminal report, or JSON.

This is the last step of the assembly line. It only PRINTS findings;
every value it shows was already masked by masking.py.
"""

import json

from rich.console import Console
from rich.text import Text

from keysniff import __version__
from keysniff.scanner import ScanResult
from keysniff.scoring import LEVEL_ORDER

LEVEL_STYLES = {
    "CRITICAL": "bold white on red",
    "HIGH": "bold red",
    "MEDIUM": "bold yellow",
    "LOW": "bold cyan",
}

INDENT = " " * 10          # lines up with the text after the level word
LOCATION_WIDTH = 26


def header(result: ScanResult) -> str:
    line = f"KeySniff v{__version__}  ·  scanned {result.files_scanned:,} files in {result.root}"
    if result.home_locations is not None:
        line += f" + {result.home_locations} home locations"
    return line


def summary(result: ScanResult) -> str:
    parts = [f"{result.count(level)} {level.lower()}" for level in LEVEL_ORDER]
    return "Score: " + " · ".join(parts)


def print_report(result: ScanResult, console: Console | None = None) -> None:
    """Print the coloured report, most dangerous findings first."""
    console = console or Console()
    console.print(Text(header(result), style="bold"))
    console.print()

    if not result.findings:
        console.print(Text("Nothing found: no secrets or risky agent settings an agent could reach.", style="bold green"))
        return

    for finding in result.findings:
        # Text() treats the words as plain text, so a "[" in a file name
        # can't be mistaken for a colour code.
        first = Text()
        first.append(finding.level, style=LEVEL_STYLES[finding.level])
        first.append(" " * (10 - len(finding.level)))
        location = finding.location
        first.append(location, style="bold")
        first.append(" " * max(LOCATION_WIDTH - len(location), 1))
        first.append(finding.title)
        if finding.looks_live and not finding.looks_safe:
            first.append(" (looks like production)", style="red")
        elif finding.looks_safe and not finding.looks_live:
            first.append(" (looks like test/dev)", style="dim")

        console.print(first)
        console.print(Text(f"{INDENT}{finding.masked_value}", style="dim"))
        console.print(Text(f"{INDENT}→ {finding.what_it_can_do}"))
        console.print(Text(f"{INDENT}Fix: {finding.fix}", style="green"))
        console.print()

    console.print(Text(summary(result), style="bold"))


def to_json(result: ScanResult) -> str:
    """The results as JSON text, for other programs (CI, hooks) to read."""
    data = {
        "tool": "keysniff",
        "version": __version__,
        "root": result.root,
        "files_scanned": result.files_scanned,
        "home_locations": result.home_locations,
        "summary": {level.lower(): result.count(level) for level in LEVEL_ORDER},
        "findings": [finding.to_dict() for finding in result.findings],
    }
    return json.dumps(data, indent=2)
