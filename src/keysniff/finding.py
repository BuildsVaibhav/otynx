"""The Finding: one thing KeySniff found that an AI agent could misuse.

Every check in KeySniff returns Findings. Everything else just builds,
scores or prints them.
"""

from dataclasses import dataclass


# @dataclass writes the boring parts of a class for us (like __init__),
# so we only list the fields and their types.
@dataclass
class Finding:
    # --- What was found ---
    rule_id: str              # which rule found it, e.g. "aws-key"
    title: str                # short description, e.g. "AWS access key"
    file_path: str            # where, as shown to the user, e.g. ".env"
    line_number: int | None   # None when there's no single line (a key file)
    masked_value: str         # e.g. "AKIA****ABCD" - NEVER the full secret
    what_it_can_do: str       # the damage an agent could do with it
    fix: str                  # how to fix it

    # --- Clues used for scoring (see scoring.py) ---
    base_points: int = 10
    looks_live: bool = False      # "prod", "production", "live" nearby
    looks_safe: bool = False      # "localhost", "test", "dev", "sandbox" nearby
    in_project: bool = True       # inside the project folder (not ~/...)
    auto_loaded: bool = False     # tools pick it up automatically (.env, default profile)
    is_permission: bool = False   # a loose agent setting, not a secret
    fingerprint: str = ""         # a one-way hash of the secret, to spot copies

    # --- Filled in later by scoring.py ---
    points: int = 0
    level: str = ""

    @property
    def location(self) -> str:
        """'file:line', or just 'file' when there's no line number."""
        if self.line_number is None:
            return self.file_path
        return f"{self.file_path}:{self.line_number}"

    def to_dict(self) -> dict:
        """The fields we show in --json output (no fingerprint, no clues)."""
        return {
            "rule_id": self.rule_id,
            "title": self.title,
            "level": self.level,
            "points": self.points,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "masked_value": self.masked_value,
            "what_it_can_do": self.what_it_can_do,
            "fix": self.fix,
        }
