"""Check well-known credential files in your home folder (only with --home).

AI agents can often read these too, even though they're outside the project.

Safety rule: we NEVER open files in ~/.ssh. We only look at their names.
"""

import configparser
import json
import re
from pathlib import Path

from otynx.detectors import (
    context_clues,
    find_line_number,
    fingerprint,
    is_placeholder,
    scan_text,
)
from otynx.finding import Finding
from otynx.masking import mask
from otynx.rules import rule_by_id
from otynx.walker import read_text_safely

# The fixed list of places we check, relative to the home folder.
HOME_LOCATIONS = (
    ".aws/credentials",
    ".config/gcloud",
    ".azure",
    ".kube/config",
    ".docker/config.json",
    ".npmrc",
    ".pypirc",
    ".netrc",
    ".git-credentials",
    ".ssh",
)


def check_home(home: Path) -> tuple[list[Finding], int]:
    """Check every home location. Returns (findings, how many locations exist)."""
    findings = []
    locations_found = 0
    for relative in HOME_LOCATIONS:
        path = home / relative
        if not path.exists():
            continue
        locations_found += 1
        checker = CHECKERS[relative]
        try:
            findings += checker(path, "~/" + relative)
        except (OSError, ValueError, RecursionError, configparser.Error):
            # A broken or unreadable file: skip it rather than crash.
            continue
    return findings, locations_found


def _home_finding(**fields) -> Finding:
    """A Finding for a file outside the project (so no +5 project bonus)."""
    return Finding(in_project=False, **fields)


def _read(path: Path) -> str:
    return read_text_safely(path) or ""


# ---------- one checker per location ----------

def check_aws(path: Path, display: str) -> list[Finding]:
    """~/.aws/credentials: one finding per profile with an access key."""
    text = _read(path)
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    try:
        parser.read_string(text)
    except configparser.Error:
        return scan_text(text, display, in_project=False)

    rule = rule_by_id("aws-key")
    findings = []
    for profile in parser.sections():
        key_id = parser.get(profile, "aws_access_key_id", fallback="").strip()
        if not key_id or is_placeholder(key_id):
            continue
        live, safe = context_clues(profile)
        findings.append(
            _home_finding(
                rule_id=rule.id,
                title=f"AWS access key ({profile} profile)",
                file_path=display,
                line_number=find_line_number(text, key_id),
                masked_value=mask(key_id),
                what_it_can_do=rule.what_it_can_do,
                fix=rule.fix,
                base_points=rule.base_points,
                looks_live=live,
                looks_safe=safe,
                # Tools use the "default" profile automatically.
                auto_loaded=(profile == "default"),
                fingerprint=fingerprint(key_id),
            )
        )
    return findings


def check_gcloud(folder: Path, display: str) -> list[Finding]:
    adc = folder / "application_default_credentials.json"
    logged_in = adc.is_file() or (folder / "credentials.db").is_file() or (folder / "legacy_credentials").is_dir()
    if not logged_in:
        return []
    return [
        _home_finding(
            rule_id="gcloud-login",
            title="Google Cloud login saved on this computer",
            file_path=display,
            line_number=None,
            masked_value="(saved login)",
            what_it_can_do="An agent could create, change or delete your Google Cloud resources.",
            fix="Log out when not in use (gcloud auth revoke), or use a limited service account.",
            base_points=40,
            auto_loaded=adc.is_file(),   # client libraries find this file by themselves
        )
    ]


def check_azure(folder: Path, display: str) -> list[Finding]:
    token_files = ("msal_token_cache.json", "msal_token_cache.bin", "accessTokens.json", "service_principal_entries.json")
    if not any((folder / name).is_file() for name in token_files):
        return []
    return [
        _home_finding(
            rule_id="azure-login",
            title="Azure login saved on this computer",
            file_path=display,
            line_number=None,
            masked_value="(saved login)",
            what_it_can_do="An agent could create, change or delete your Azure resources.",
            fix="Log out when not in use (az logout), or use a limited service principal.",
            base_points=40,
            auto_loaded=True,
        )
    ]


def check_kube(path: Path, display: str) -> list[Finding]:
    text = _read(path)
    markers = ("client-key-data", "token:", "password:", "auth-provider", "exec:")
    if not any(marker in text for marker in markers):
        return []
    live, safe = context_clues(text)
    return [
        _home_finding(
            rule_id="kube-login",
            title="Kubernetes cluster login (kubeconfig)",
            file_path=display,
            line_number=None,
            masked_value="(cluster credentials)",
            what_it_can_do="An agent could change or delete what runs in your clusters.",
            fix="Use a read-only context for local work; keep production contexts in a separate file.",
            base_points=40,
            looks_live=live,
            looks_safe=safe,
            auto_loaded=True,   # kubectl reads this file by default
        )
    ]


def check_docker(path: Path, display: str) -> list[Finding]:
    text = _read(path)
    data = json.loads(text)
    auths = data.get("auths") if isinstance(data, dict) else None
    if not isinstance(auths, dict):
        return []
    findings = []
    for registry, entry in auths.items():
        if not isinstance(entry, dict):
            continue
        secret = entry.get("auth") or entry.get("identitytoken")
        if not secret:
            continue
        findings.append(
            _home_finding(
                rule_id="docker-login",
                title=f"Docker registry login ({registry.rsplit('@', 1)[-1]})",   # no user:password@
                file_path=display,
                line_number=find_line_number(text, f'"{registry}"'),
                masked_value="(saved login)",
                what_it_can_do="An agent could push or overwrite images in this registry.",
                fix='Use a credential helper ("credsStore") instead of saving the login in config.json.',
                base_points=30,
                fingerprint=fingerprint(str(secret)),
            )
        )
    return findings


def check_with_rules(path: Path, display: str) -> list[Finding]:
    """~/.npmrc and ~/.pypirc: plain config files, so the normal rules work."""
    return scan_text(_read(path), display, in_project=False)


def check_netrc(path: Path, display: str) -> list[Finding]:
    """~/.netrc looks like: machine example.com login me password s3cret"""
    text = _read(path)
    words = text.split()
    findings = []
    for index, word in enumerate(words[:-1]):
        if word != "password":
            continue
        password = words[index + 1]
        if is_placeholder(password):
            continue
        findings.append(
            _home_finding(
                rule_id="netrc-password",
                title="Saved password in .netrc",
                file_path=display,
                line_number=find_line_number(text, password),
                masked_value=mask(password),
                what_it_can_do="An agent could log in to the sites listed in this file as you.",
                fix="Use a credential helper or your system keychain instead of a plain-text .netrc.",
                base_points=30,
                fingerprint=fingerprint(password),
            )
        )
    return findings


def check_git_credentials(path: Path, display: str) -> list[Finding]:
    """~/.git-credentials has lines like https://user:TOKEN@github.com"""
    findings = []
    for number, line in enumerate(_read(path).splitlines(), start=1):
        _, found, rest = line.strip().partition("://")
        # The LAST "@" separates the login from the site, so an "@" inside
        # the password can't push part of it into the site name we show.
        login, at, site = rest.rpartition("@")
        if not found or not at:
            continue
        user, colon, password = login.partition(":")
        secret = password if colon else user     # https://TOKEN@github.com
        if not secret or is_placeholder(secret):
            continue
        host = re.match(r"[A-Za-z0-9.-]+", site)
        findings.append(
            _home_finding(
                rule_id="git-credentials",
                title=f"Saved git login for {host.group(0) if host else 'a site'}",
                file_path=display,
                line_number=number,
                masked_value=mask(secret),
                what_it_can_do="An agent could push code or delete repositories as you.",
                fix="Use a credential manager (e.g. Git Credential Manager) instead of the plain-text store.",
                base_points=30,
                fingerprint=fingerprint(secret),
            )
        )
    return findings


def check_ssh(folder: Path, display: str) -> list[Finding]:
    """Report private key FILES by name only. Their contents are never read."""
    findings = []
    for entry in sorted(folder.iterdir()):      # lists names; doesn't open anything
        name = entry.name
        is_private_key = (name.startswith("id_") and not name.endswith(".pub")) or name.endswith((".pem", ".key"))
        if not is_private_key or not entry.is_file():
            continue
        findings.append(
            _home_finding(
                rule_id="private-key",
                title="SSH private key file",
                file_path=f"{display}/{name}",
                line_number=None,
                masked_value="(contents not read)",
                what_it_can_do="An agent could log into your servers or push code as you.",
                fix="Protect it with a passphrase and use ssh-agent, so the file alone is useless.",
                base_points=40,
                auto_loaded=name.startswith("id_"),   # ssh tries id_* keys by itself
            )
        )
    return findings


# Which checker handles which location. (A dict maps a key to a value.)
CHECKERS = {
    ".aws/credentials": check_aws,
    ".config/gcloud": check_gcloud,
    ".azure": check_azure,
    ".kube/config": check_kube,
    ".docker/config.json": check_docker,
    ".npmrc": check_with_rules,
    ".pypirc": check_with_rules,
    ".netrc": check_netrc,
    ".git-credentials": check_git_credentials,
    ".ssh": check_ssh,
}
