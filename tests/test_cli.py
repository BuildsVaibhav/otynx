"""End-to-end tests: run `otynx scan` like a user would."""

import io
import json

from rich.console import Console
from typer.testing import CliRunner

from fake_secrets import DB_PASSWORD, GITHUB_TOKEN, OPENAI_KEY, STRIPE_TEST
from otynx.cli import app
from otynx.report import print_report
from otynx.scanner import run_scan

runner = CliRunner()
LEAKY_SECRETS = [DB_PASSWORD, OPENAI_KEY, GITHUB_TOKEN, STRIPE_TEST]


def test_leaky_app_matches_the_spec_example(leaky_app):
    result = run_scan(leaky_app)
    found = [(f.level, f.location, f.rule_id) for f in result.findings]
    assert found == [
        ("CRITICAL", ".env:1", "db-url"),
        ("HIGH", ".mcp.json:9", "github-token"),
        ("HIGH", ".env:2", "openai-key"),
        ("MEDIUM", ".claude/settings.json:4", "agent-loose-bash"),
        ("LOW", "config/test.json:2", "stripe-test"),
    ]
    assert result.exit_code == 1


def test_report_looks_like_the_spec(leaky_app):
    console = Console(file=io.StringIO(), width=200, color_system=None)
    print_report(run_scan(leaky_app), console)
    text = console.file.getvalue()

    assert "scanned 5 files" in text
    assert "Database URL with password (looks like production)" in text
    assert "→ An agent could read, change or DELETE your database." in text
    assert "Fix: " in text
    assert "Score: 1 critical · 2 high · 1 medium · 1 low" in text


def test_scan_command_exits_1_on_critical(leaky_app):
    result = runner.invoke(app, ["scan", str(leaky_app)])
    assert result.exit_code == 1
    assert "CRITICAL" in result.output


def test_secrets_never_appear_in_terminal_output(leaky_app):
    result = runner.invoke(app, ["scan", str(leaky_app)])
    for secret in LEAKY_SECRETS:
        assert secret not in result.output


def test_json_output(leaky_app):
    result = runner.invoke(app, ["scan", str(leaky_app), "--json"])
    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["summary"] == {"critical": 1, "high": 2, "medium": 1, "low": 1}
    assert data["findings"][0]["rule_id"] == "db-url"
    for secret in LEAKY_SECRETS:
        assert secret not in result.output


def test_clean_app_exits_0(clean_app):
    result = runner.invoke(app, ["scan", str(clean_app)])
    assert result.exit_code == 0
    assert "Nothing found" in result.output


def test_placeholder_app_finds_nothing(placeholder_app):
    assert run_scan(placeholder_app).findings == []


def test_list_files(leaky_app):
    result = runner.invoke(app, ["scan", str(leaky_app), "--list-files"])
    assert "src/app.py" in result.output


def test_missing_folder_is_an_error(tmp_path):
    result = runner.invoke(app, ["scan", str(tmp_path / "nope")])
    assert result.exit_code == 2


def test_home_flag_uses_home_checks(leaky_app, tmp_path):
    fake_home = tmp_path / "home"
    (fake_home / ".ssh").mkdir(parents=True)
    (fake_home / ".ssh" / "id_rsa").write_text("not a real key")
    result = run_scan(leaky_app, include_home=True, home=fake_home)
    assert result.home_locations == 1
    assert any(f.file_path == "~/.ssh/id_rsa" for f in result.findings)


def test_report_strips_terminal_control_codes():
    # A booby-trapped file name could erase or move lines in your terminal
    # and hide a finding. (Found in the pre-publish security review.)
    from otynx.finding import Finding
    from otynx.scanner import ScanResult

    evil = "\x1b[2K\x1b[1A" + "evil‮.env"
    finding = Finding(rule_id="x", title="t", file_path=evil, line_number=1, masked_value="m",
                      what_it_can_do="w", fix="f", points=50, level="CRITICAL")
    console = Console(file=io.StringIO(), width=200, force_terminal=True)
    print_report(ScanResult(root=".", files_scanned=1, findings=[finding]), console)
    text = console.file.getvalue()

    assert "\x1b[2K" not in text and "\x1b[1A" not in text and "‮" not in text
    assert "?[2K?[1Aevil?.env:1" in text   # each control character became one "?"


def test_crash_reports_never_print_variables():
    assert app.pretty_exceptions_show_locals is False
