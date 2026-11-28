"""Find which files Otynx should look inside.

This is step 1 of the assembly line:
walker.py -> detectors.py -> scoring.py -> report.py
"""

import os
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


def _private_roots() -> set[Path]:
    """The never-read folders, both as written and with shortcuts followed."""
    roots = set()
    for private in NEVER_READ_FOLDERS:
        roots.add(private)
        try:
            roots.add(private.resolve())
        except (OSError, RuntimeError):
            pass
    return roots


def is_never_read(path: Path, roots: set[Path] | None = None, always_follow: bool = True) -> bool:
    """True for anything inside a folder like ~/.ssh, even when reached
    through a shortcut (symlink) that lives somewhere else.

    A project file can be a symlink pointing INTO ~/.ssh. Checking only the
    link's own location would miss that, so we also check where it points
    (path.resolve() follows the shortcut to the real file).
    Following is slow on Windows, so the walker only does it for files that
    really are shortcuts (always_follow=False).
    """
    roots = roots if roots is not None else _private_roots()
    places = [path]
    if always_follow or path.is_symlink():
        try:
            places.append(path.resolve())
        except (OSError, RuntimeError):
            return True   # can't tell where it really points: play safe, don't read it
    return any(place.is_relative_to(root) for place in places for root in roots)


def find_files(folder: Path) -> list[Path]:
    """Return every text file inside `folder` (at any depth) worth scanning."""
    found = []
    private = _private_roots()   # worked out once per scan, not once per file

    # os.walk visits the folder, then every folder inside it, and so on.
    # For each one it gives us: its path, the names of its sub-folders,
    # and the names of its files.
    for current, subfolders, filenames in os.walk(folder):
        current = Path(current)

        # Remove the folders we skip from the list. os.walk then never goes
        # inside them, which is MUCH faster than walking through all of
        # node_modules only to throw every file away.
        # (subfolders[:] = ... changes the list itself, which os.walk watches.)
        subfolders[:] = [
            name for name in subfolders
            if name not in SKIP_FOLDERS and not is_never_read(current / name, private, always_follow=False)
        ]

        for name in filenames:
            path = current / name

            # Never even peek inside ~/.ssh, even through a shortcut.
            if is_never_read(path, private, always_follow=False):
                continue

            # Skip broken links and other things that aren't normal files.
            if not path.is_file():
                continue

            if path.stat().st_size > MAX_FILE_SIZE:
                continue

            if not is_text_file(path):
                continue

            found.append(path)

    # sorted() puts the paths in a fixed order, so results are predictable.
    return sorted(found)
