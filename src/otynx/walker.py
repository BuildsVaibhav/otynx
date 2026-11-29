"""Find which files Otynx should look inside.

This is step 1 of the assembly line:
walker.py -> detectors.py -> scoring.py -> report.py
"""

import os
from functools import lru_cache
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


# Windows tools often save text as UTF-16, which starts with one of these marks.
UTF16_MARKS = (b"\xff\xfe", b"\xfe\xff")


# lru_cache remembers answers, so we don't ask the disk the same thing for
# every single file (following shortcuts is slow on Windows).
@lru_cache(maxsize=None)
def _real_folder(folder: Path) -> Path:
    return folder.resolve()


@lru_cache(maxsize=None)
def _roots_for(folders: tuple[Path, ...]) -> tuple[Path, ...]:
    """The never-read folders, both as written and with shortcuts followed."""
    return tuple({place for folder in folders for place in (folder, folder.resolve())})


@lru_cache(maxsize=None)
def _file_ids_for(folders: tuple[Path, ...]) -> frozenset[tuple[int, int]]:
    """Identity numbers of the files in the never-read folders.

    A "hard link" is a second name for the same file, so its path gives
    nothing away. Both names share one identity number, which we can compare.
    stat() asks about a file without opening its contents.
    """
    ids = set()
    for root in _roots_for(folders):
        for current, _, names in os.walk(root):
            for name in names:
                try:
                    info = os.stat(os.path.join(current, name))
                except OSError:
                    continue
                ids.add((info.st_dev, info.st_ino))
    return frozenset(ids)


def is_never_read(path: Path) -> bool:
    """True for anything inside a folder like ~/.ssh, however it was reached:
    directly, or through a symlink, a Windows junction or a hard link."""
    folders = tuple(NEVER_READ_FOLDERS)
    try:
        if not path.exists():
            return False
        real = path.resolve() if path.is_symlink() else _real_folder(path.parent) / path.name
        info = path.stat()
        roots = _roots_for(folders)
        if any(place.is_relative_to(root) for place in (path, real) for root in roots):
            return True
        return info.st_nlink > 1 and (info.st_dev, info.st_ino) in _file_ids_for(folders)
    except (OSError, RuntimeError):
        return True   # can't tell what it really is: play safe, don't read it


def read_text_safely(path: Path) -> str | None:
    """The ONLY way Otynx opens a file. None means "don't read this one":
    private, too big, not a normal file, unreadable, or not text."""
    try:
        if is_never_read(path) or not path.is_file() or path.stat().st_size > MAX_FILE_SIZE:
            return None
        data = path.read_bytes()
    except OSError:
        return None
    if data.startswith(UTF16_MARKS):
        return data.decode("utf-16", errors="replace")
    if b"\x00" in data[:1024]:
        return None           # a zero byte near the start: a picture or program
    # utf-8-sig also removes the invisible mark some editors put first.
    return data.decode("utf-8-sig", errors="replace")


def _is_folder_shortcut(path: Path) -> bool:
    """True for a symlink or Windows junction: it really lives somewhere else."""
    try:
        real = os.path.normcase(_real_folder(path))
        return real != os.path.normcase(_real_folder(path.parent) / path.name)
    except (OSError, RuntimeError):
        return True


def find_files(folder: Path) -> list[Path]:
    """Return every file inside `folder` (at any depth) worth trying to read.

    It doesn't open anything: read_text_safely() decides what may be read.
    """
    found = []
    private = _roots_for(tuple(NEVER_READ_FOLDERS))

    # os.walk visits the folder, then every folder inside it, and so on.
    for where, subfolders, filenames in os.walk(folder):
        current = Path(where)
        if any(current.is_relative_to(root) for root in private):
            subfolders[:] = []
            continue

        # Removing folders from this list stops os.walk from entering them.
        # Folder shortcuts are never followed: they can lead into ~/.ssh,
        # out of the project, or round in circles.
        subfolders[:] = [
            name for name in subfolders
            if name not in SKIP_FOLDERS and not _is_folder_shortcut(current / name)
        ]

        for name in filenames:
            path = current / name
            try:
                if path.is_file() and path.stat().st_size <= MAX_FILE_SIZE:
                    found.append(path)
            except OSError:
                continue

    # sorted() puts the paths in a fixed order, so results are predictable.
    return sorted(found)
