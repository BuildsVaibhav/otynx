"""Look inside text for secrets, using the rules from rules.py.

This is step 2 of the assembly line:
walker.py -> detectors.py -> scoring.py -> report.py
"""

import bisect
import hashlib
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from otynx.finding import Finding
from otynx.masking import mask
from otynx.rules import PLACEHOLDER_VALUES, PLACEHOLDER_WORDS, RULES, Rule
from otynx.walker import read_text_safely

# Words near a secret that hint it's real ("live") or harmless ("safe").
# (?<![a-z]) and (?![a-z]) stop "prod" matching inside "product".
LIVE_CLUES = re.compile(r"(?<![a-z])(?:prod|production|live)(?![a-z])", re.IGNORECASE)
SAFE_CLUES = re.compile(
    r"(?<![a-z])(?:localhost|127\.0\.0\.1|test|tests|testing|dev|development|sandbox)(?![a-z])",
    re.IGNORECASE,
)

# Files like ".env.example" are templates, not real config.
EXAMPLE_ENDINGS = (".example", ".sample", ".template", ".dist")

# Documentation is full of sample values like SECRET_KEY = "192b9bdd...",
# so in docs we only report keys with a known shape (AWS, GitHub, ...).
DOC_ENDINGS = (".md", ".mdx", ".rst", ".adoc")

# ...except instruction files that AI agents read every session.
AGENT_INSTRUCTION_FILES = {"claude.md", "agents.md", "gemini.md", "copilot-instructions.md"}


@dataclass
class SecretMatch:
    """One secret found in one line (before it becomes a Finding)."""
    rule: Rule
    secret: str    # the real value - stays in memory only, never shown
    start: int     # where it starts in the line
    end: int       # where it ends in the line
    shown: str     # the masked text that is safe to show


# ---------- small helpers ----------

def shannon_entropy(text: str) -> float:
    """How random a string looks, in bits per character.

    "aaaaaaaa" -> 0.0 (not random at all). A real key like "q8Zr2Lm9..."
    scores about 4. The formula adds up -p * log2(p) for every character,
    where p is how often that character appears.
    """
    if not text:
        return 0.0
    counts = Counter(text)          # e.g. Counter("aab") -> {"a": 2, "b": 1}
    total = len(text)
    return -sum((n / total) * math.log2(n / total) for n in counts.values())


def looks_random(value: str, min_entropy: float) -> bool:
    """Real secrets mix letters and digits and look random."""
    has_digit = any(char.isdigit() for char in value)
    has_letter = any(char.isalpha() for char in value)
    return has_digit and has_letter and shannon_entropy(value) >= min_entropy


def is_placeholder(value: str) -> bool:
    """True for fake values like 'your-key-here', 'xxxx' or '<API_KEY>'."""
    lowered = value.lower()
    if lowered in PLACEHOLDER_VALUES:
        return True
    # A template like "{DB_PASSWORD}" (Python f-strings, .format(), ...).
    # ...or a blank to fill in, like "<API_KEY>". (A real password may simply
    # contain "<" or ">", so both have to wrap the whole value.)
    if (lowered[:1], lowered[-1:]) in {("{", "}"), ("<", ">")}:
        return True
    return any(word in lowered for word in PLACEHOLDER_WORDS)


def fingerprint(secret: str) -> str:
    """A one-way hash of the secret, used only to spot the same secret twice.

    You can't turn a hash back into the secret, so it's safe to keep.
    """
    return hashlib.sha256(secret.encode("utf-8")).hexdigest()[:16]


def context_clues(text: str) -> tuple[bool, bool]:
    """Return (looks_live, looks_safe) for some text near a secret."""
    return bool(LIVE_CLUES.search(text)), bool(SAFE_CLUES.search(text))


def find_line_number(text: str, needle: str) -> int | None:
    """The first line (counting from 1) that contains `needle`."""
    for number, line in enumerate(text.splitlines(), start=1):
        if needle in line:
            return number
    return None


def is_example_file(path: Path) -> bool:
    """True for templates like '.env.example' or 'config.sample.json'."""
    name = path.name.lower()
    return name.endswith(EXAMPLE_ENDINGS) or ".example." in name or ".sample." in name


def is_docs_file(path: Path) -> bool:
    """True for documentation like README.md, but not CLAUDE.md or AGENTS.md."""
    name = path.name.lower()
    return name.endswith(DOC_ENDINGS) and name not in AGENT_INSTRUCTION_FILES


def is_auto_loaded(path: Path) -> bool:
    """Frameworks load '.env' (and '.env.local', ...) automatically on start."""
    name = path.name.lower()
    return (name == ".env" or name.startswith(".env.")) and not is_example_file(path)


# ---------- finding secrets ----------

def _secret_part(rule: Rule, match: re.Match) -> tuple[str, int, int]:
    """Which part of the match is the secret: the named group, or all of it."""
    if "secret" in rule.pattern.groupindex and match.group("secret") is not None:
        return match.group("secret"), match.start("secret"), match.end("secret")
    return match.group(0), match.start(), match.end()


def _shown(rule: Rule, match: re.Match, secret: str, start: int, end: int) -> str:
    """The text we're allowed to show for this match (always masked)."""
    if rule.show == "match":
        whole = match.group(0)
        if not rule.has_secret_value:
            return whole                    # e.g. a private-key header line
        before = whole[: start - match.start()]
        # An "@" later on the line means we can't be sure where the password
        # ends, so show nothing after it rather than risk showing part of it.
        rest_of_line = match.string[match.end(): match.end() + 4096].split("\n", 1)[0]
        if "@" in rest_of_line:
            return before + "****"
        after = whole[end - match.start():]
        return before + mask(secret) + after
    return mask(secret)


def find_secrets(text: str, skip_generic: bool = False) -> list[SecretMatch]:
    """Run every rule over some text and return what they find, in order.

    Each rule searches the WHOLE text in one go. (Checking line by line
    was about 10x slower: millions of tiny searches instead of a few big ones.)
    """
    found: list[SecretMatch] = []
    taken: list[tuple[int, int]] = []       # parts of the text already claimed
    lowered = text.lower()                  # for the quick keyword pre-check

    for rule in RULES:
        if skip_generic and rule.id == "generic-secret":
            continue
        # Quick pre-check: skip the slow regex if none of its words are here.
        if rule.keywords and not any(word in lowered for word in rule.keywords):
            continue
        for match in rule.pattern.finditer(text):
            secret, start, end = _secret_part(rule, match)

            if rule.has_secret_value and is_placeholder(secret):
                continue
            if rule.min_entropy is not None and not looks_random(secret, rule.min_entropy):
                continue
            # A more specific rule (earlier in RULES) already found this spot.
            # (`taken` stays sorted and never overlaps, so only the two
            # neighbours can clash: checking them all froze on crafted files.)
            spot = bisect.bisect_left(taken, (start, end))
            if any(start < taken_end and taken_start < end for taken_start, taken_end in taken[max(spot - 1, 0): spot + 1]):
                continue

            taken.insert(spot, (start, end))
            found.append(SecretMatch(rule, secret, start, end, _shown(rule, match, secret, start, end)))

    found.sort(key=lambda match: match.start)
    return found


def find_secrets_in_line(line: str, skip_generic: bool = False) -> list[SecretMatch]:
    """Same as find_secrets(), for a single line or value."""
    return find_secrets(line, skip_generic=skip_generic)


def scan_text(
    text: str,
    display_path: str,
    *,
    in_project: bool = True,
    auto_loaded: bool = False,
    skip_generic: bool = False,
) -> list[Finding]:
    """Find secrets in some text and turn them into Findings."""
    path_live, path_safe = context_clues(display_path)

    # Where each line starts, so we can turn a position into a line number.
    line_starts = [0] + [newline.end() for newline in re.finditer("\n", text)]

    findings = []
    for match in find_secrets(text, skip_generic=skip_generic):
        # bisect finds which line the match is on (counting lines from 1).
        number = bisect.bisect_right(line_starts, match.start)
        line_start = line_starts[number - 1]
        line_end = line_starts[number] - 1 if number < len(line_starts) else len(text)

        # Look for clues on the same line, but NOT inside the secret itself.
        nearby = text[line_start: match.start] + text[match.end: line_end]
        live, safe = context_clues(nearby)
        rule = match.rule
        findings.append(
            Finding(
                rule_id=rule.id,
                title=rule.title,
                file_path=display_path,
                line_number=number,
                masked_value=match.shown,
                what_it_can_do=rule.what_it_can_do,
                fix=rule.fix,
                base_points=rule.base_points,
                looks_live=live or path_live,
                looks_safe=safe or path_safe,
                in_project=in_project,
                auto_loaded=auto_loaded,
                fingerprint=fingerprint(match.secret) if rule.has_secret_value else "",
            )
        )
    return findings


def scan_file(path: Path, root: Path) -> list[Finding]:
    """Read one project file and find the secrets in it."""
    text = read_text_safely(path)
    return [] if text is None else scan_project_text(text, path, root)


def scan_project_text(text: str, path: Path, root: Path) -> list[Finding]:
    """Find the secrets in the text of one project file."""
    return scan_text(
        text,
        path.relative_to(root).as_posix(),
        in_project=True,
        auto_loaded=is_auto_loaded(path),
        # Templates (.env.example) and docs (README.md): only report keys
        # with a known shape, not "possible secrets".
        skip_generic=is_example_file(path) or is_docs_file(path),
    )
