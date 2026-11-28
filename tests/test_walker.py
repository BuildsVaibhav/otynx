"""Tests for walker.py.

Each test gets `tmp_path` from pytest: a brand-new empty folder that is
deleted afterwards. We build a tiny fake project in it, then check what
find_files() returns.
"""

from keysniff import walker
from keysniff.walker import find_files


def make_file(path, text="hello"):
    """Helper: create a text file, making any missing folders first."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def names(found, folder):
    """Helper: turn full paths into short names like 'config/settings.json'."""
    return [p.relative_to(folder).as_posix() for p in found]


def test_finds_text_files_in_subfolders(tmp_path):
    make_file(tmp_path / "app.py")
    make_file(tmp_path / ".env")   # hidden files matter most for secrets!
    make_file(tmp_path / "config" / "settings.json", "{}")

    found = find_files(tmp_path)

    assert names(found, tmp_path) == [".env", "app.py", "config/settings.json"]


def test_skips_folders_we_never_scan(tmp_path):
    for folder in ["node_modules", ".git", "venv", ".venv"]:
        make_file(tmp_path / folder / "deep" / "inside.txt")
    make_file(tmp_path / "keep.txt")

    found = find_files(tmp_path)

    assert names(found, tmp_path) == ["keep.txt"]


def test_skips_files_over_1_mb(tmp_path):
    make_file(tmp_path / "big.log", "a" * 1_000_001)
    make_file(tmp_path / "small.txt")

    found = find_files(tmp_path)

    assert names(found, tmp_path) == ["small.txt"]


def test_skips_binary_files(tmp_path):
    # A fake picture: real images contain zero bytes like these.
    (tmp_path / "logo.png").write_bytes(b"\x89PNG\x00\x00fake-image")
    make_file(tmp_path / "notes.txt")

    found = find_files(tmp_path)

    assert names(found, tmp_path) == ["notes.txt"]


def test_empty_folder_gives_empty_list(tmp_path):
    assert find_files(tmp_path) == []


def test_never_reads_private_folders(tmp_path, monkeypatch):
    # Pretend tmp_path/.ssh is your real ~/.ssh folder.
    monkeypatch.setattr(walker, "NEVER_READ_FOLDERS", [tmp_path / ".ssh"])
    make_file(tmp_path / ".ssh" / "id_rsa")
    make_file(tmp_path / "app.py")

    found = find_files(tmp_path)

    assert names(found, tmp_path) == ["app.py"]
