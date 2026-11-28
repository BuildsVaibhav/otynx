"""Shared test setup. pytest loads this file automatically.

A "fixture" is something a test asks for by name. For example, a test
with a `leaky_app` parameter gets the fake project built below.
"""

import json
from pathlib import Path

import pytest

from fake_secrets import DB_PASSWORD, GITHUB_TOKEN, OPENAI_KEY, STRIPE_TEST

FIXTURES = Path(__file__).parent / "fixtures"


def write(path: Path, text: str) -> Path:
    """Create a text file, making any missing folders first."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def leaky_app(tmp_path) -> Path:
    """A fake project with the same problems as the example in SPEC.md.

    It's built at runtime (not stored in tests/fixtures/) because it
    contains fake secrets, which must never be written whole in a file.
    """
    app = tmp_path / "leaky-app"
    write(
        app / ".env",
        f"DATABASE_URL=postgres://app:{DB_PASSWORD}@prod-db.internal:5432/shop\n"
        f"OPENAI_API_KEY={OPENAI_KEY}\n",
    )
    write(
        app / ".mcp.json",
        json.dumps(
            {"mcpServers": {"github": {"command": "npx", "args": ["github-mcp"], "env": {"GITHUB_TOKEN": GITHUB_TOKEN}}}},
            indent=2,
        ),
    )
    write(app / ".claude" / "settings.json", json.dumps({"permissions": {"allow": ["Bash"]}}, indent=2))
    write(app / "config" / "test.json", json.dumps({"stripe_key": STRIPE_TEST}, indent=2))
    write(app / "src" / "app.py", "print('hello')\n")
    return app


@pytest.fixture
def clean_app() -> Path:
    return FIXTURES / "clean-app"


@pytest.fixture
def placeholder_app() -> Path:
    return FIXTURES / "placeholder-app"
