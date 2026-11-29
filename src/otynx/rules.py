"""The list of detection rules.

Each rule is DATA, not logic: a name, a text pattern (a "regular
expression", or regex) and the words we show the user. To add a rule,
add one Rule(...) to RULES. You never need to touch the scanner code.

Regex cheat sheet for the patterns below:
    \\b          a word boundary (start or end of a word)
    [A-Z0-9]    one character from this set
    {16}        exactly 16 of the thing before;  {20,} = 20 or more
    (?:a|b)     "a" or "b" (a group we don't need to remember)
    (?P<secret>...)  a NAMED group: the part we call the secret
    (?<!x)      "not right after x";   (?!x)  "not right before x"
    (?i)        ignore upper/lower case
"""

import re
from dataclasses import dataclass

# Base damage points (see "Risk scoring" in SPEC.md).
DESTROYS = 40   # destroys or controls real systems
CHANGES = 30    # changes code or money
SPENDS = 20     # spends money / reads data
UNKNOWN = 10    # test keys or unknown secrets


# frozen=True means a Rule can't be changed after it is made.
@dataclass(frozen=True)
class Rule:
    id: str
    title: str
    pattern: re.Pattern
    base_points: int
    what_it_can_do: str
    fix: str
    # How to show what we found:
    #   "secret" -> only the masked secret, e.g. AKIA****ABCD
    #   "match"  -> the whole match with the secret part masked,
    #               e.g. postgres://app:****@prod-db:5432
    show: str = "secret"
    # False when the match is only a marker (a private-key header line),
    # not a secret value we can mask or compare.
    has_secret_value: bool = True
    # If set, the value must also look random (see detectors.looks_random).
    min_entropy: float | None = None
    # A quick pre-check: at least one of these lowercase words must be in
    # the file before we run the (slower) regex at all. Empty = always run.
    keywords: tuple[str, ...] = ()


RULES = [
    Rule(
        id="db-url",
        title="Database URL with password",
        pattern=re.compile(
            r"\b(?:postgres(?:ql)?|mysql|mariadb|mongodb(?:\+srv)?|rediss?|amqps?|mssql)://"
            # The user name may be empty (redis://:pass@host). The password runs
            # to the LAST "@", so one containing "@" or "/" is hidden completely.
            # (?!\d+[/?#]) skips a port: postgres://host:5432/db?email=a@b.com
            r"[^\s:/'\"]{0,128}:(?!\d{1,5}[/?#])(?P<secret>[^\s'\"]{1,512})@[^\s/'\"?#@]+"
        ),
        base_points=DESTROYS,
        what_it_can_do="An agent could read, change or DELETE your database.",
        fix="Move it to a secrets manager, or use a read-only dev database.",
        show="match",
        keywords=("postgres", "mysql", "mariadb", "mongodb", "redis", "amqp", "mssql"),
    ),
    Rule(
        id="aws-key",
        title="AWS access key",
        pattern=re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
        base_points=DESTROYS,
        what_it_can_do="An agent could create, change or delete your cloud servers and data.",
        fix="Use a limited IAM user for local work, and keep keys out of the project.",
        keywords=("akia", "asia"),
    ),
    Rule(
        id="github-token",
        title="GitHub token",
        pattern=re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{20,})\b"),
        base_points=CHANGES,
        what_it_can_do="An agent could push code or delete your repositories.",
        fix="Use a fine-grained token limited to the repos it needs, loaded from an environment variable.",
        keywords=("ghp_", "gho_", "ghu_", "ghs_", "ghr_", "github_pat_"),
    ),
    Rule(
        id="openai-key",
        title="OpenAI API key",
        pattern=re.compile(
            r"(?<![A-Za-z0-9_-])sk-(?:(?:proj|svcacct|admin)-[A-Za-z0-9_-]{20,}|[A-Za-z0-9]{48})"
            r"(?![A-Za-z0-9_-])"
        ),
        base_points=SPENDS,
        what_it_can_do="An agent could spend your money on OpenAI API calls.",
        fix="Keep it outside the project and set a monthly spending limit.",
        keywords=("sk-",),
    ),
    Rule(
        id="anthropic-key",
        title="Anthropic API key",
        pattern=re.compile(r"(?<![A-Za-z0-9_-])sk-ant-[A-Za-z0-9_-]{20,}"),
        base_points=SPENDS,
        what_it_can_do="An agent could spend your money on Anthropic API calls.",
        fix="Keep it outside the project and set a monthly spending limit.",
        keywords=("sk-ant-",),
    ),
    Rule(
        id="stripe-live",
        title="Stripe LIVE secret key",
        pattern=re.compile(r"\b[sr]k_live_[A-Za-z0-9]{16,}\b"),
        base_points=CHANGES,
        what_it_can_do="An agent could charge, refund or read your customers' payments.",
        fix="Use a restricted key with only the permissions you need, kept outside the project.",
        keywords=("k_live_",),
    ),
    Rule(
        id="stripe-test",
        title="Stripe TEST key",
        pattern=re.compile(r"\b[sr]k_test_[A-Za-z0-9]{16,}\b"),
        base_points=UNKNOWN,
        what_it_can_do="Test-only, little real damage.",
        fix="Fine for local work. Never put a live key under the same name.",
        keywords=("k_test_",),
    ),
    Rule(
        id="supabase-service",
        title="Supabase service-role key",
        pattern=re.compile(
            # A JWT (three parts that start "eyJ...") next to SERVICE_ROLE in the name,
            # or one of Supabase's newer "sb_secret_" keys.
            r"(?i:service_?role[A-Za-z0-9_]{0,40})[\"']?[ \t]*[:=][ \t]*[\"']?"
            r"(?P<secret>eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+)"
            r"|\bsb_secret_[A-Za-z0-9_-]{20,}"
        ),
        base_points=DESTROYS,
        what_it_can_do="An agent could bypass all your database security rules.",
        fix="Keep the service-role key out of the project; use the anon key for local work.",
        keywords=("service_role", "servicerole", "sb_secret_"),
    ),
    Rule(
        id="slack-token",
        title="Slack token",
        pattern=re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
        base_points=SPENDS,
        what_it_can_do="An agent could read and post messages in your Slack.",
        fix="Use a bot token with the fewest scopes, loaded from an environment variable.",
        keywords=("xox",),
    ),
    Rule(
        id="google-key",
        title="Google API key",
        pattern=re.compile(r"\bAIza[0-9A-Za-z_-]{35}(?![0-9A-Za-z_-])"),
        base_points=SPENDS,
        what_it_can_do="An agent could spend money on Google APIs.",
        fix="Restrict the key to specific APIs in Google Cloud Console.",
        keywords=("aiza",),
    ),
    Rule(
        id="private-key",
        title="Private key",
        pattern=re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----"),
        base_points=DESTROYS,
        what_it_can_do="An agent could log into your servers or sign things as you.",
        fix="Keep private keys out of the project, protected with a passphrase.",
        show="match",
        has_secret_value=False,
        keywords=("private key",),
    ),
    Rule(
        id="npm-token",
        title="npm access token",
        pattern=re.compile(r"\bnpm_[A-Za-z0-9]{36}\b"),
        base_points=CHANGES,
        what_it_can_do="An agent could publish npm packages under your name.",
        fix="Use a granular token limited to your packages, or log in only when publishing.",
        keywords=("npm_",),
    ),
    Rule(
        id="pypi-token",
        title="PyPI API token",
        pattern=re.compile(r"\bpypi-AgEIcHlwaS5vcmc[A-Za-z0-9_-]{50,}"),
        base_points=CHANGES,
        what_it_can_do="An agent could publish Python packages under your name.",
        fix="Use a token scoped to one project, or use trusted publishing from CI.",
        keywords=("pypi-",),
    ),
    # Keep this one LAST: it only catches what the specific rules above missed.
    Rule(
        id="generic-secret",
        title="Possible secret (unknown type)",
        pattern=re.compile(
            # Starts at the suspicious word itself (e.g. the "SECRET" in API_SECRET).
            r"(?i)(?:secret|token|passw(?:or)?d|pwd|api[_-]?key|access[_-]?key|private[_-]?key|auth[_-]?key|credential)"
            # [ \t]* = spaces or tabs only, so a match never jumps to the next line.
            r"[A-Za-z0-9_.-]{0,40}[\"']?[ \t]*[:=][ \t]*[\"']?"
            r"(?P<secret>[A-Za-z0-9+/=_.~-]{16,})"
        ),
        base_points=UNKNOWN,
        what_it_can_do="Unknown, so check what this value can unlock.",
        fix="If it's real, move it out of the project into an environment variable or secrets manager.",
        min_entropy=3.5,
        keywords=("secret", "token", "passw", "pwd", "key", "credential"),
    ),
]


# --- Avoiding false alarms ---

# If a value CONTAINS one of these (upper/lower case ignored), it's a placeholder.
PLACEHOLDER_WORDS = (
    "your-", "your_", "yourkey", "xxxx", "changeme", "change-me", "change_me",
    "example", "placeholder", "dummy", "redacted", "insert", "replace",
    "<", ">", "${", "{{", "%(", "****", "...",
)

# If a value IS exactly one of these, it's a placeholder.
PLACEHOLDER_VALUES = {"password", "pass", "passwd", "pwd", "secret", "changeme", "none", "null"}


def rule_by_id(rule_id: str) -> Rule:
    """Look up a rule by its id, e.g. rule_by_id("aws-key")."""
    for rule in RULES:
        if rule.id == rule_id:
            return rule
    raise KeyError(rule_id)
