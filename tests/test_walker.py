"""Tests for walker.py.

Each test gets `tmp_path` from pytest: a brand-new empty folder that is
deleted afterwards. We build a tiny fake project in it, then check what
find_files() returns.
"""

import os
import re
import subprocess
from pathlib import Path

import pytest

from otynx import walker
from otynx.walker import find_files, read_text_safely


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
    assert read_text_safely(tmp_path / "logo.png") is None


def test_empty_folder_gives_empty_list(tmp_path):
    assert find_files(tmp_path) == []


def test_never_reads_private_folders(tmp_path, monkeypatch):
    # Pretend tmp_path/.ssh is your real ~/.ssh folder.
    monkeypatch.setattr(walker, "NEVER_READ_FOLDERS", [tmp_path / ".ssh"])
    make_file(tmp_path / ".ssh" / "id_rsa")
    make_file(tmp_path / "app.py")

    found = find_files(tmp_path)

    assert names(found, tmp_path) == ["app.py"]


@pytest.fixture
def private(tmp_path, monkeypatch):
    """A pretend ~/.ssh folder."""
    folder = tmp_path / "home" / ".ssh"
    make_file(folder / "id_rsa", "not a real key")
    make_file(folder / "settings.json", "{}")
    monkeypatch.setattr(walker, "NEVER_READ_FOLDERS", [folder])
    return folder


def link(kind, target, place):
    place.parent.mkdir(parents=True, exist_ok=True)
    try:
        if kind == "junction":
            if os.name != "nt":
                pytest.skip("junctions only exist on Windows")
            subprocess.run(["cmd", "/c", "mklink", "/J", str(place), str(target)], check=True, capture_output=True)
        elif kind == "hard link":
            os.link(target, place)
        else:
            place.symlink_to(target, target_is_directory=target.is_dir())
    except OSError:
        pytest.skip(f"this computer doesn't allow creating a {kind}")


@pytest.mark.parametrize("kind", ["symlink", "hard link"])
def test_file_links_into_private_folder_are_not_read(tmp_path, private, kind):
    place = tmp_path / "project" / "innocent.txt"
    link(kind, private / "id_rsa", place)
    assert read_text_safely(place) is None


@pytest.mark.parametrize("kind", ["symlink", "junction"])
def test_folder_links_into_private_folder_are_not_followed(tmp_path, private, kind):
    project = tmp_path / "project"
    make_file(project / "app.py")
    link(kind, private, project / ".claude")
    assert names(find_files(project), project) == ["app.py"]
    assert read_text_safely(project / ".claude" / "settings.json") is None


def test_private_file_is_not_read_directly(private):
    assert read_text_safely(private / "id_rsa") is None


def test_a_normal_hard_link_is_still_read(tmp_path, private):
    make_file(tmp_path / "a.txt", "hello")
    link("hard link", tmp_path / "a.txt", tmp_path / "b.txt")
    assert read_text_safely(tmp_path / "b.txt") == "hello"


def test_a_folder_shortcut_loop_does_not_hang(tmp_path):
    make_file(tmp_path / "app.py")
    link("junction", tmp_path, tmp_path / "loop")
    assert names(find_files(tmp_path), tmp_path) == ["app.py"]


def test_reads_utf16_and_utf8_with_mark(tmp_path):
    (tmp_path / "a").write_bytes("hi".encode("utf-16"))
    (tmp_path / "b").write_bytes("hi".encode("utf-8-sig"))
    assert read_text_safely(tmp_path / "a") == read_text_safely(tmp_path / "b") == "hi"


def test_only_the_safe_reader_opens_files():
    # If a new check opens files some other way, it skips the ~/.ssh guard.
    for file in Path(walker.__file__).parent.glob("*.py"):
        code = file.read_text(encoding="utf-8")
        expected = 1 if file.name == "walker.py" else 0
        found = re.findall(r"\.read_text\(|\.read_bytes\(|\bopen\(", code)
        assert len(found) == expected, file.name
