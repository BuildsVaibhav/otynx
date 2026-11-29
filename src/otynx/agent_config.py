"""Check AI-agent settings files for secrets and loose permissions.

- MCP configs (.mcp.json, .cursor/mcp.json, .vscode/mcp.json): secrets
  written straight into "env" or "headers" instead of loaded from the
  environment.
- Claude Code settings (.claude/settings.json, .claude/settings.local.json):
  all Bash commands allowed with no deny rules for destructive commands.
"""

import json
import re
from pathlib import Path

from otynx.detectors import (
    context_clues,
    find_line_number,
    find_secrets_in_line,
    fingerprint,
    is_placeholder,
)
from otynx.finding import Finding
from otynx.masking import mask
from otynx.walker import read_text_safely

MCP_FILES = (".mcp.json", ".cursor/mcp.json", ".vscode/mcp.json")
CLAUDE_SETTINGS_FILES = (".claude/settings.json", ".claude/settings.local.json")

MCP_FIX = (
    'Load it from an environment variable instead, e.g. "${GITHUB_TOKEN}", '
    "and keep the real value outside the project."
)

# Names that suggest a value is a secret.
SECRET_NAME = re.compile(r"(?i)secret|token|passw|pwd|api[_-]?key|access[_-]?key|private[_-]?key|auth|credential")

# Allow rules that mean "the agent may run ANY shell command".
BROAD_BASH_RULES = {"Bash", "Bash(*)", "Bash(**)", "Bash(:*)"}

# Deny rules that block at least one destructive command.
DESTRUCTIVE = re.compile(r"(?i)(?<![a-z])(?:rm|drop|delete|truncate|mkfs|dd)(?![a-z])|--force|reset --hard")


def check_agent_configs(root: Path) -> list[Finding]:
    """Run every agent-config check on the project folder `root`."""
    findings = []
    for name in MCP_FILES:
        path = root / name
        if path.is_file():
            findings += check_mcp_file(path, name)
    for name in CLAUDE_SETTINGS_FILES:
        path = root / name
        if path.is_file():
            findings += check_claude_settings(path, name)
    return findings


def load_json(path: Path) -> tuple[object, str]:
    """Return (parsed JSON or None, raw text). Broken JSON gives None."""
    text = read_text_safely(path)
    if text is None:
        return None, ""
    try:
        return json.loads(text), text
    except (ValueError, RecursionError):   # broken, or nested absurdly deep
        return None, text


def is_reference(value: str) -> bool:
    """True when a value points to the environment instead of holding a secret.

    e.g. "${GITHUB_TOKEN}", "${env:GITHUB_TOKEN}", "$TOKEN", or "".
    """
    value = value.strip()
    return value == "" or value.startswith(("$", "{{", "%")) or value.lower().startswith("env:")


# ---------- MCP configs ----------

def check_mcp_file(path: Path, display: str) -> list[Finding]:
    """Find secrets written directly into an MCP config."""
    data, text = load_json(path)
    if not isinstance(data, dict):
        return []

    # Claude Code and Cursor use "mcpServers"; VS Code uses "servers".
    servers = data.get("mcpServers") or data.get("servers") or {}
    if not isinstance(servers, dict):
        return []

    findings = []
    for server_name, server in servers.items():
        if not isinstance(server, dict):
            continue
        for section in ("env", "headers"):
            values = server.get(section)
            if not isinstance(values, dict):
                continue
            for key, value in values.items():
                if isinstance(value, str) and not is_reference(value):
                    findings += _secrets_in_mcp_value(key, value, str(server_name), display, text)
    return findings


def _secrets_in_mcp_value(key: str, value: str, server: str, display: str, text: str) -> list[Finding]:
    line_number = find_line_number(text, value)
    live, safe = context_clues(f"{key} {server} {display}")
    common = dict(
        file_path=display,
        line_number=line_number,
        fix=MCP_FIX,
        looks_live=live,
        looks_safe=safe,
        in_project=True,
    )

    # 1. A value with a known shape (GitHub token, Stripe key, ...).
    matches = find_secrets_in_line(value, skip_generic=True)
    if matches:
        return [
            Finding(
                rule_id=m.rule.id,
                title=f"{m.rule.title} written inside MCP config",
                masked_value=m.shown,
                what_it_can_do=m.rule.what_it_can_do,
                base_points=m.rule.base_points,
                fingerprint=fingerprint(m.secret) if m.rule.has_secret_value else "",
                **common,
            )
            for m in matches
        ]

    # 2. Unknown shape, but the name says it's a secret.
    if SECRET_NAME.search(key) and len(value) >= 8 and not is_placeholder(value):
        return [
            Finding(
                rule_id="mcp-secret",
                title=f"Secret written inside MCP config ({key})",
                masked_value=mask(value),
                what_it_can_do=f"Unknown: anything the '{server}' MCP server can do with it.",
                base_points=10,
                fingerprint=fingerprint(value),
                **common,
            )
        ]
    return []


# ---------- Claude Code settings ----------

def _text_list(value: object) -> list[str]:
    """Only the text items, and only if `value` really is a list."""
    return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []


def check_claude_settings(path: Path, display: str) -> list[Finding]:
    """Flag very loose permissions in .claude/settings*.json."""
    data, text = load_json(path)
    if not isinstance(data, dict):
        return []

    permissions = data.get("permissions")
    if not isinstance(permissions, dict):
        permissions = {}
    allow = _text_list(permissions.get("allow"))
    deny = _text_list(permissions.get("deny"))

    findings = []

    broad = [rule for rule in allow if rule.replace(" ", "") in BROAD_BASH_RULES]
    has_destructive_deny = any(rule.startswith("Bash") and DESTRUCTIVE.search(rule) for rule in deny)
    if broad and not has_destructive_deny:
        findings.append(
            Finding(
                rule_id="agent-loose-bash",
                title="Bash commands allowed with no deny rules",
                file_path=display,
                line_number=find_line_number(text, f'"{broad[0]}"'),
                masked_value=f'allow: "{broad[0]}"',
                what_it_can_do="The agent can run rm -rf, DROP TABLE, etc. without asking.",
                fix='Add deny rules for destructive commands, e.g. "Bash(rm:*)", "Bash(git push --force:*)".',
                is_permission=True,
            )
        )

    if permissions.get("defaultMode") == "bypassPermissions":
        findings.append(
            Finding(
                rule_id="agent-bypass-permissions",
                title="Permission prompts are turned off (bypassPermissions)",
                file_path=display,
                line_number=find_line_number(text, "bypassPermissions"),
                masked_value='defaultMode: "bypassPermissions"',
                what_it_can_do="The agent can run any command and edit any file without asking.",
                fix="Remove bypassPermissions and allow only the commands you need.",
                is_permission=True,
            )
        )

    return findings
