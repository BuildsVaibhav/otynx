"""Lets you run KeySniff with `python -m keysniff scan <folder>`."""

from keysniff.cli import app

if __name__ == "__main__":
    app(prog_name="keysniff")
