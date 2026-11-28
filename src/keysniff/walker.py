"""Find which files KeySniff should look inside.

This is step 1 of the assembly line:
walker.py -> detectors.py -> scoring.py -> report.py
"""

from pathlib import Path

# Folders we never look inside. A "set" is like a list, but it's
# very fast at answering "is this item in here?".
SKIP_FOLDERS = {"node_modules", ".git", "venv", ".venv"}

# Files bigger than this are skipped. 1 MB is about 1,000,000 bytes.
# (The underscores are just to make the number easier to read.)
MAX_FILE_SIZE = 1_000_000

# Folders whose files we must NEVER open, even if someone scans their
# whole home folder. (Safety rule: never read private SSH keys.)
NEVER_READ_FOLDERS = [Path.home() / ".ssh"]


def is_text_file(path: Path) -> bool:
    """Guess whether a file holds readable text (not a picture or program).

    We peek at the first 1024 bytes. Binary files such as images almost
    always contain a "zero byte" (\\x00) near the start; text files don't.
    """
    try:
        with path.open("rb") as file:   # "rb" = read raw bytes
            start = file.read(1024)
    except OSError:
        # The file couldn't be opened (locked, no permission, ...). Skip it.
        return False
    return b"\x00" not in start


def find_files(folder: Path) -> list[Path]:
    """Return every text file inside `folder` (at any depth) worth scanning."""
    found = []

    # sorted() puts the paths in a fixed order, so results are predictable.
    for path in sorted(folder.rglob("*")):
        # The pieces of the path *below* the folder we were given,
        # e.g. ("node_modules", "react", "index.js").
        parts = path.relative_to(folder).parts

        # Skip anything that sits inside a folder from SKIP_FOLDERS.
        if any(part in SKIP_FOLDERS for part in parts):
            continue

        # Never even peek inside ~/.ssh.
        if any(path.is_relative_to(private) for private in NEVER_READ_FOLDERS):
            continue

        # rglob also returns folders; we only want files.
        if not path.is_file():
            continue

        if path.stat().st_size > MAX_FILE_SIZE:
            continue

        if not is_text_file(path):
            continue

        found.append(path)

    return found
