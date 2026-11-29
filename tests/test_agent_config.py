import json

from conftest import write
from fake_secrets import GITHUB_TOKEN
from otynx.agent_config import check_agent_configs


def mcp(env=None, headers=None, key="mcpServers"):
    server = {"command": "npx", "args": ["some-mcp"]}
    if env is not None:
        server["env"] = env
    if headers is not None:
        server["headers"] = headers
    return json.dumps({key: {"github": server}}, indent=2)


def test_flags_token_written_inside_mcp_config(tmp_path):
    # Week 4 milestone from SPEC.md.
    write(tmp_path / ".mcp.json", mcp(env={"GITHUB_TOKEN": GITHUB_TOKEN}))
    findings = check_agent_configs(tmp_path)
    assert len(findings) == 1
    finding = findings[0]
    assert finding.rule_id == "github-token"
    assert finding.title == "GitHub token written inside MCP config"
    assert finding.file_path == ".mcp.json"
    assert finding.line_number == 9
    assert GITHUB_TOKEN not in finding.masked_value


def test_value_loaded_from_environment_is_fine(tmp_path):
    write(tmp_path / ".mcp.json", mcp(env={"GITHUB_TOKEN": "${GITHUB_TOKEN}"}))
    write(tmp_path / ".vscode" / "mcp.json", mcp(env={"TOKEN": "${env:GITHUB_TOKEN}"}, key="servers"))
    assert check_agent_configs(tmp_path) == []


def test_vscode_and_cursor_configs_and_headers(tmp_path):
    write(tmp_path / ".cursor" / "mcp.json", mcp(env={"GITHUB_TOKEN": GITHUB_TOKEN}))
    write(tmp_path / ".vscode" / "mcp.json", mcp(headers={"Authorization": "Bearer " + GITHUB_TOKEN}, key="servers"))
    files = sorted(f.file_path for f in check_agent_configs(tmp_path))
    assert files == [".cursor/mcp.json", ".vscode/mcp.json"]


def test_unknown_secret_with_secret_name(tmp_path):
    write(tmp_path / ".mcp.json", mcp(env={"MY_SERVICE_API_KEY": "abc" + "12345xyz"}))
    findings = check_agent_configs(tmp_path)
    assert [f.rule_id for f in findings] == ["mcp-secret"]
    assert "abc12345xyz" not in findings[0].masked_value


def test_plain_settings_in_env_are_fine(tmp_path):
    write(tmp_path / ".mcp.json", mcp(env={"LOG_LEVEL": "debug", "REGION": "eu-west-1"}))
    assert check_agent_configs(tmp_path) == []


def test_broken_json_does_not_crash(tmp_path):
    write(tmp_path / ".mcp.json", "{ this is not json")
    write(tmp_path / ".claude" / "settings.json", "")
    assert check_agent_configs(tmp_path) == []


def settings(allow=(), deny=(), mode=None):
    permissions = {"allow": list(allow), "deny": list(deny)}
    if mode:
        permissions["defaultMode"] = mode
    return json.dumps({"permissions": permissions}, indent=2)


def test_all_bash_allowed_with_no_deny_rules(tmp_path):
    write(tmp_path / ".claude" / "settings.json", settings(allow=["Bash"]))
    findings = check_agent_configs(tmp_path)
    assert [f.rule_id for f in findings] == ["agent-loose-bash"]
    assert findings[0].is_permission
    assert findings[0].line_number == 4


def test_bash_star_in_local_settings(tmp_path):
    write(tmp_path / ".claude" / "settings.local.json", settings(allow=["Bash(*)"]))
    assert [f.rule_id for f in check_agent_configs(tmp_path)] == ["agent-loose-bash"]


def test_deny_rule_for_destructive_commands_is_enough(tmp_path):
    write(tmp_path / ".claude" / "settings.json", settings(allow=["Bash"], deny=["Bash(rm:*)"]))
    assert check_agent_configs(tmp_path) == []


def test_narrow_allow_rules_are_fine(tmp_path):
    write(tmp_path / ".claude" / "settings.json", settings(allow=["Bash(npm test:*)", "Read"]))
    assert check_agent_configs(tmp_path) == []


def test_bypass_permissions_mode(tmp_path):
    write(tmp_path / ".claude" / "settings.json", settings(mode="bypassPermissions"))
    assert [f.rule_id for f in check_agent_configs(tmp_path)] == ["agent-bypass-permissions"]


def test_odd_settings_do_not_crash_or_hide_problems(tmp_path):
    path = tmp_path / ".claude" / "settings.json"
    write(path, '{"permissions": {"allow": 5, "deny": "x"}}')
    assert check_agent_configs(tmp_path) == []
    write(path, "[" * 200_000)
    assert check_agent_configs(tmp_path) == []
    write(path, "\ufeff" + settings(allow=["Bash"]))     # saved with an invisible mark
    assert [f.rule_id for f in check_agent_configs(tmp_path)] == ["agent-loose-bash"]
