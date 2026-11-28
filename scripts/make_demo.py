"""Make docs/demo.svg: a picture of KeySniff scanning a fake leaky project.

Run it from the repo root:   python scripts/make_demo.py

The fake project is built in a temporary folder that is deleted
afterwards, and every secret in it is fake (see tests/fake_secrets.py).
"""

import io
import json
import sys
import tempfile
from pathlib import Path

from rich.console import Console

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))

from fake_secrets import DB_PASSWORD, GITHUB_TOKEN, OPENAI_KEY, STRIPE_TEST  # noqa: E402

from keysniff.report import print_report  # noqa: E402
from keysniff.scanner import run_scan  # noqa: E402


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def build_demo_app(app: Path) -> None:
    write(
        app / ".env",
        "PORT=3000\nNODE_ENV=production\nDEBUG=false\n"
        f"DATABASE_URL=postgres://app:{DB_PASSWORD}@prod-db.internal:5432/shop\n"
        f"OPENAI_API_KEY={OPENAI_KEY}\n",
    )
    mcp = {"mcpServers": {"github": {
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-github"],
        "env": {"GITHUB_PERSONAL_ACCESS_TOKEN": GITHUB_TOKEN},
    }}}
    write(app / ".mcp.json", json.dumps(mcp, indent=2))
    write(app / ".claude" / "settings.json", json.dumps({"permissions": {"allow": ["Bash", "Read"]}}, indent=2))
    write(app / "config" / "test.json", json.dumps({"stripe": STRIPE_TEST}, indent=2))
    write(app / "src" / "index.js", "console.log('hi')\n")


def main() -> None:
    with tempfile.TemporaryDirectory() as temp:
        app = Path(temp) / "my-app"
        build_demo_app(app)
        result = run_scan(app)
        result.root = "./my-app"     # show a short, friendly folder name

    # file=io.StringIO() keeps the output in memory: we only want the picture.
    console = Console(
        record=True, file=io.StringIO(), width=124,
        force_terminal=True, color_system="truecolor", legacy_windows=False,
    )
    console.print("$ keysniff scan ./my-app", style="bold")
    console.print()
    print_report(result, console)

    out = ROOT / "docs" / "demo.svg"
    out.parent.mkdir(exist_ok=True)
    console.save_svg(str(out), title="keysniff scan ./my-app")

    # Safety check: no fake secret may appear in the picture.
    picture = out.read_text(encoding="utf-8")
    for secret in (DB_PASSWORD, GITHUB_TOKEN, OPENAI_KEY, STRIPE_TEST):
        assert secret not in picture, "a secret leaked into the demo!"
    print(f"Saved {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
