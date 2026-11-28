"""Hide secrets before they are shown anywhere: sk_live_****9f2a.

Safety rule: KeySniff must NEVER print, log or store a full secret.
Everything that shows a secret goes through mask() first.
"""

# Public prefixes that say WHAT kind of key it is. They are the same for
# everyone, so showing them gives nothing away. Longest first, so that
# "sk-proj-" wins over "sk-".
KNOWN_PREFIXES = (
    "github_pat_", "sb_secret_",
    "sk-proj-", "sk-ant-", "sk_live_", "sk_test_", "rk_live_", "rk_test_",
    "ghp_", "gho_", "ghu_", "ghs_", "ghr_",
    "xoxb-", "xoxp-", "xoxa-", "xoxr-", "xoxs-",
    "npm_", "pypi-", "AKIA", "ASIA", "AIza", "sk-",
)

HIDDEN = "****"

# We only show the last 4 characters when at least this many characters
# stay hidden, so a short password is never half-revealed.
MIN_LENGTH_TO_SHOW_END = 16


def mask(secret: str) -> str:
    """Return a safe version of `secret`: known prefix + **** + last 4."""
    prefix = ""
    for known in KNOWN_PREFIXES:
        if secret.startswith(known):
            prefix = known
            break

    rest = secret[len(prefix):]
    if len(rest) >= MIN_LENGTH_TO_SHOW_END:
        return prefix + HIDDEN + rest[-4:]
    return prefix + HIDDEN
