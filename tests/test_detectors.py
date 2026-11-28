"""Every rule gets a test that MUST find a fake secret, and one that MUST
ignore a placeholder (see "Testing plan" in SPEC.md)."""

import pytest

from conftest import write
from fake_secrets import (
    ANTHROPIC_KEY, AWS_KEY, DB_PASSWORD, GENERIC_VALUE, GITHUB_TOKEN, GOOGLE_KEY,
    NPM_TOKEN, OPENAI_KEY, PRIVATE_KEY_HEADER, PYPI_TOKEN, SLACK_TOKEN, STRIPE_LIVE,
    STRIPE_TEST, SUPABASE_JWT,
)
from keysniff.detectors import (
    find_secrets_in_line,
    is_placeholder,
    scan_file,
    scan_text,
    shannon_entropy,
)
from keysniff.rules import RULES

MUST_FIND = [
    (f"DATABASE_URL=postgres://app:{DB_PASSWORD}@db.internal:5432/shop", "db-url"),
    (f"MONGO=mongodb+srv://app:{DB_PASSWORD}@cluster0.mongodb.net/app", "db-url"),
    (f"AWS_ACCESS_KEY_ID={AWS_KEY}", "aws-key"),
    (f"GITHUB_TOKEN={GITHUB_TOKEN}", "github-token"),
    (f"OPENAI_API_KEY={OPENAI_KEY}", "openai-key"),
    (f"ANTHROPIC_API_KEY={ANTHROPIC_KEY}", "anthropic-key"),
    (f"STRIPE_SECRET_KEY={STRIPE_LIVE}", "stripe-live"),
    (f"STRIPE_SECRET_KEY={STRIPE_TEST}", "stripe-test"),
    (f"SUPABASE_SERVICE_ROLE_KEY={SUPABASE_JWT}", "supabase-service"),
    (f"SLACK_BOT_TOKEN={SLACK_TOKEN}", "slack-token"),
    (f"GOOGLE_API_KEY={GOOGLE_KEY}", "google-key"),
    (PRIVATE_KEY_HEADER, "private-key"),
    (f"//registry.npmjs.org/:_authToken={NPM_TOKEN}", "npm-token"),
    (f"password = {PYPI_TOKEN}", "pypi-token"),
    (f'API_SECRET = "{GENERIC_VALUE}"', "generic-secret"),
    (f"client_secret: {GENERIC_VALUE}", "generic-secret"),
]

MUST_IGNORE = [
    "DATABASE_URL=postgres://user:password@localhost:5432/app",
    "DATABASE_URL=postgres://app:${DB_PASSWORD}@db:5432/app",
    "AWS_ACCESS_KEY_ID=" + "AKIA" + "IOSFODNN7" + "EXAMPLE",      # AWS's own docs example
    "GITHUB_TOKEN=ghp_" + "x" * 36,
    "OPENAI_API_KEY=sk-proj-your-key-here-replace-me-please",
    "STRIPE_SECRET_KEY=sk_live_" + "x" * 24,
    "SLACK_BOT_TOKEN=xoxb-your-token-here",
    "API_SECRET=changeme",
    "API_SECRET=" + "a" * 24,                           # not random-looking
    "TOKEN = process.env.GITHUB_TOKEN",                 # loaded from the environment
    "password = os.environ['DB_PASSWORD']",
    "-----BEGIN PUBLIC KEY-----",                       # public keys are fine
    "Use a stripe key like sk_live_****9f2a",           # already masked
]


# ids= gives each test case a short name like "aws-key". Without it, pytest
# would name tests after the fake secrets and save those names to disk.
@pytest.mark.parametrize("line, rule_id", MUST_FIND, ids=[rule_id for _, rule_id in MUST_FIND])
def test_must_find(line, rule_id):
    found = find_secrets_in_line(line)
    assert [match.rule.id for match in found] == [rule_id]


@pytest.mark.parametrize("line", MUST_IGNORE, ids=[f"placeholder-{n}" for n in range(len(MUST_IGNORE))])
def test_must_ignore(line):
    assert find_secrets_in_line(line) == []


def test_every_rule_has_a_must_find_test():
    tested = {rule_id for _, rule_id in MUST_FIND}
    assert tested == {rule.id for rule in RULES}


def test_finds_fake_aws_key_in_a_test_folder(tmp_path):
    # Week 2 milestone from SPEC.md.
    path = write(tmp_path / "config.ini", f"[aws]\nkey = {AWS_KEY}\n")
    findings = scan_file(path, tmp_path)
    assert len(findings) == 1
    assert findings[0].rule_id == "aws-key"
    assert findings[0].file_path == "config.ini"
    assert findings[0].line_number == 2


def test_finding_is_masked():
    findings = scan_text(f"STRIPE_SECRET_KEY={STRIPE_LIVE}\n", "app.env")
    assert findings[0].masked_value == "sk_live_****" + STRIPE_LIVE[-4:]
    assert STRIPE_LIVE not in findings[0].masked_value


def test_db_url_shows_host_but_hides_password():
    line = f"postgres://app:{DB_PASSWORD}@prod-db.internal:5432/shop"
    finding = scan_text(line, ".env")[0]
    assert finding.masked_value == "postgres://app:****@prod-db.internal:5432"
    assert finding.looks_live          # "prod" in the host name


def test_specific_rule_wins_over_generic():
    # GITHUB_TOKEN=... matches both github-token and generic-secret,
    # but should only be reported once.
    found = find_secrets_in_line(f"GITHUB_TOKEN={GITHUB_TOKEN}")
    assert len(found) == 1


def test_example_file_skips_generic_but_keeps_known_keys(tmp_path):
    path = write(tmp_path / ".env.example", f"API_SECRET={GENERIC_VALUE}\nAWS_ACCESS_KEY_ID={AWS_KEY}\n")
    findings = scan_file(path, tmp_path)
    assert [f.rule_id for f in findings] == ["aws-key"]


def test_docs_skip_generic_but_keep_known_keys(tmp_path):
    # Found while testing on Flask: its docs show sample SECRET_KEY values.
    path = write(tmp_path / "docs" / "config.rst", f"SECRET_KEY = '{GENERIC_VALUE}'\nkey = {AWS_KEY}\n")
    assert [f.rule_id for f in scan_file(path, tmp_path)] == ["aws-key"]


def test_agent_instruction_files_are_fully_checked(tmp_path):
    # Secrets pasted into CLAUDE.md / AGENTS.md must always be flagged.
    for name in ["CLAUDE.md", "AGENTS.md"]:
        path = write(tmp_path / name, f"Use API_SECRET={GENERIC_VALUE} to log in.\n")
        assert [f.rule_id for f in scan_file(path, tmp_path)] == ["generic-secret"]


def test_dot_env_is_auto_loaded(tmp_path):
    path = write(tmp_path / ".env", f"AWS_ACCESS_KEY_ID={AWS_KEY}\n")
    assert scan_file(path, tmp_path)[0].auto_loaded


def test_clues_from_file_path():
    finding = scan_text(f"KEY={AWS_KEY}", "tests/config.json")[0]
    assert finding.looks_safe


def test_prod_inside_another_word_is_not_a_clue():
    finding = scan_text(f"PRODUCT_KEY={AWS_KEY}", "app.cfg")[0]
    assert not finding.looks_live


def test_entropy():
    assert shannon_entropy("") == 0
    assert shannon_entropy("aaaaaaaa") == 0
    assert shannon_entropy("abcd") == 2.0          # 4 different letters = 2 bits each
    assert shannon_entropy(GENERIC_VALUE) > 4


@pytest.mark.parametrize("value", ["your-key-here", "xxxxxxxx", "<API_KEY>", "changeme", "PASSWORD", "${TOKEN}"])
def test_placeholders(value):
    assert is_placeholder(value)
