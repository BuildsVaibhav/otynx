"""Turn findings into danger levels: CRITICAL, HIGH, MEDIUM or LOW.

The points system (from SPEC.md, "Risk scoring"):
  start with the rule's base damage (40 / 30 / 20 / 10), then
  +10 if it looks live (prod, production, live)
  -10 if it looks safe (localhost, 127.0.0.1, test, dev, sandbox)
   +5 if it's inside the project folder (where the agent starts)
   +5 if the same secret is in more than one file
   +5 if tools load it automatically (.env, the default AWS profile)
  Final level: 45+ CRITICAL, 30-44 HIGH, 20-29 MEDIUM, under 20 LOW.
  Loose agent permissions aren't secrets, so they're always MEDIUM.
"""

from collections import defaultdict

from keysniff.finding import Finding

LIVE_BONUS = 10
SAFE_PENALTY = 10
PROJECT_BONUS = 5
DUPLICATE_BONUS = 5
AUTO_LOADED_BONUS = 5
PERMISSION_POINTS = 25   # sits inside the MEDIUM range

# (lowest points for this level, level name), highest level first.
LEVELS = [(45, "CRITICAL"), (30, "HIGH"), (20, "MEDIUM")]
LEVEL_ORDER = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]


def level_for(points: int) -> str:
    for minimum, level in LEVELS:
        if points >= minimum:
            return level
    return "LOW"


def score(finding: Finding, duplicated: bool = False) -> None:
    """Work out finding.points and finding.level (changes the finding in place)."""
    if finding.is_permission:
        finding.points = PERMISSION_POINTS
        finding.level = "MEDIUM"
        return

    points = finding.base_points
    if finding.looks_live:
        points += LIVE_BONUS
    if finding.looks_safe:
        points -= SAFE_PENALTY
    if finding.in_project:
        points += PROJECT_BONUS
    if duplicated:
        points += DUPLICATE_BONUS
    if finding.auto_loaded:
        points += AUTO_LOADED_BONUS

    finding.points = points
    finding.level = level_for(points)


def score_all(findings: list[Finding]) -> None:
    """Score every finding, spotting secrets that appear in several files."""
    # defaultdict(set) gives an empty set for any key we haven't seen yet.
    files_with_secret = defaultdict(set)
    for finding in findings:
        if finding.fingerprint:
            files_with_secret[finding.fingerprint].add(finding.file_path)

    for finding in findings:
        duplicated = len(files_with_secret.get(finding.fingerprint, ())) > 1
        score(finding, duplicated=duplicated)
