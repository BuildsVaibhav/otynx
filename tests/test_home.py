"""Tests for --home. Each test uses a FAKE home folder (tmp_path), never yours."""

import builtins
import io
import json

from conftest import write
from fake_secrets import AWS_KEY, AWS_KEY_2, GENERIC_VALUE, GITHUB_TOKEN, NPM_TOKEN, PYPI_TOKEN
from otynx.home import check_home
from otynx.scoring import score_all


def test_empty_home_finds_nothing(tmp_path):
    assert check_home(tmp_path) == ([], 0)


def test_aws_default_profile_is_critical(tmp_path):
    write(
        tmp_path / ".aws" / "credentials",
        f"[default]\naws_access_key_id = {AWS_KEY}\naws_secret_access_key = {GENERIC_VALUE}\n\n"
        f"[ci]\naws_access_key_id = {AWS_KEY_2}\n",
    )
    findings, locations = check_home(tmp_path)
    score_all(findings)

    assert locations == 1
    assert [(f.title, f.level) for f in findings] == [
        ("AWS access key (default profile)", "CRITICAL"),
        ("AWS access key (ci profile)", "HIGH"),
    ]
    assert findings[0].file_path == "~/.aws/credentials"
    assert findings[0].line_number == 2
    assert not findings[0].in_project


def test_ssh_keys_are_reported_but_never_opened(tmp_path, monkeypatch):
    ssh = tmp_path / ".ssh"
    write(ssh / "id_ed25519", "not a real key")
    write(ssh / "id_ed25519.pub", "public key")
    write(ssh / "known_hosts", "github.com ...")

    # From here on, opening ANY file in .ssh makes the test fail.
    real_open = builtins.open

    def guarded_open(file, *args, **kwargs):
        assert ".ssh" not in str(file), f"Otynx tried to open {file}!"
        return real_open(file, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", guarded_open)
    monkeypatch.setattr(io, "open", guarded_open)

    findings, _ = check_home(tmp_path)
    assert [(f.file_path, f.masked_value) for f in findings] == [
        ("~/.ssh/id_ed25519", "(contents not read)"),
    ]


def test_git_credentials(tmp_path):
    write(tmp_path / ".git-credentials", f"https://me:{GITHUB_TOKEN}@github.com\n")
    findings, _ = check_home(tmp_path)
    assert findings[0].title == "Saved git login for github.com"
    assert GITHUB_TOKEN not in findings[0].masked_value


def test_netrc(tmp_path):
    write(tmp_path / ".netrc", f"machine api.example.org\n  login me\n  password {GENERIC_VALUE}\n")
    findings, _ = check_home(tmp_path)
    assert [(f.rule_id, f.line_number) for f in findings] == [("netrc-password", 3)]


def test_npmrc_and_pypirc(tmp_path):
    write(tmp_path / ".npmrc", f"//registry.npmjs.org/:_authToken={NPM_TOKEN}\n")
    write(tmp_path / ".pypirc", f"[pypi]\nusername = __token__\npassword = {PYPI_TOKEN}\n")
    findings, locations = check_home(tmp_path)
    assert locations == 2
    assert sorted(f.rule_id for f in findings) == ["npm-token", "pypi-token"]


def test_docker_kube_gcloud_azure(tmp_path):
    write(tmp_path / ".docker" / "config.json", json.dumps({"auths": {"ghcr.io": {"auth": GENERIC_VALUE}}}))
    write(tmp_path / ".kube" / "config", "users:\n- name: admin\n  user:\n    client-key-data: abc\n")
    write(tmp_path / ".config" / "gcloud" / "application_default_credentials.json", "{}")
    write(tmp_path / ".azure" / "msal_token_cache.json", "{}")
    findings, locations = check_home(tmp_path)
    assert locations == 4
    assert sorted(f.rule_id for f in findings) == ["azure-login", "docker-login", "gcloud-login", "kube-login"]


def test_docker_with_credential_helper_is_fine(tmp_path):
    write(tmp_path / ".docker" / "config.json", json.dumps({"auths": {"ghcr.io": {}}, "credsStore": "desktop"}))
    assert check_home(tmp_path) == ([], 1)


def test_broken_file_does_not_crash(tmp_path):
    write(tmp_path / ".docker" / "config.json", "{ not json")
    assert check_home(tmp_path) == ([], 1)


def test_docker_registry_name_never_shows_a_password(tmp_path):
    config = {"auths": {"https://u:" + GENERIC_VALUE + "@r.io": {"auth": "x"}}}
    write(tmp_path / ".docker" / "config.json", json.dumps(config))
    findings, _ = check_home(tmp_path)
    assert findings[0].title == "Docker registry login (r.io)"


def test_git_login_never_shows_part_of_the_password(tmp_path):
    for password in ["%@%SecretTail99c/x", "a@b@SecretTail99", "SecretTail99@", "p#?SecretTail99"]:
        write(tmp_path / ".git-credentials", f"https://u:{password}@github.com\n")
        findings, _ = check_home(tmp_path)
        assert findings[0].title == "Saved git login for github.com"
        assert "SecretTail99" not in findings[0].masked_value


def test_one_broken_git_line_does_not_hide_the_others(tmp_path):
    write(tmp_path / ".git-credentials", f"https://u:p@[bad/x\nrubbish\nhttps://{GITHUB_TOKEN}@github.com\n")
    findings, _ = check_home(tmp_path)
    assert [f.line_number for f in findings] == [1, 3]
    assert findings[1].title == "Saved git login for github.com"
