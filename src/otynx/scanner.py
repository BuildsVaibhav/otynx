"""Run the whole assembly line and collect the results.

walker.py -> detectors.py + agent_config.py (+ home.py) -> scoring.py
"""

from dataclasses import dataclass, field
from pathlib import Path

from otynx.agent_config import check_agent_configs
from otynx.detectors import scan_project_text
from otynx.finding import Finding
from otynx.home import check_home
from otynx.scoring import score_all
from otynx.walker import find_files, read_text_safely


@dataclass
class ScanResult:
    root: str                          # the folder as the user typed it
    files_scanned: int
    findings: list[Finding]
    home_locations: int | None = None  # None means --home wasn't used
    scanned_paths: list[str] = field(default_factory=list)

    def count(self, level: str) -> int:
        return sum(1 for finding in self.findings if finding.level == level)

    @property
    def exit_code(self) -> int:
        """1 when anything is CRITICAL (so CI or a hook can stop), else 0."""
        return 1 if self.count("CRITICAL") else 0


def remove_duplicates(findings: list[Finding]) -> list[Finding]:
    """Keep only the first finding for the same secret on the same line.

    (The MCP check and the line-by-line check can both spot one token;
    the MCP one comes first and has the more helpful fix.)
    """
    seen = set()
    unique = []
    for finding in findings:
        key = (finding.file_path, finding.line_number, finding.fingerprint or finding.rule_id)
        if key not in seen:
            seen.add(key)
            unique.append(finding)
    return unique


def run_scan(folder: Path, include_home: bool = False, home: Path | None = None) -> ScanResult:
    """Scan `folder` (and the home folder when include_home is True)."""
    root = folder.resolve()
    files = find_files(root)

    findings = check_agent_configs(root)
    scanned = []
    for path in files:
        text = read_text_safely(path)
        if text is None:
            continue      # private, binary or unreadable
        scanned.append(path)
        findings += scan_project_text(text, path, root)

    home_locations = None
    if include_home:
        home_findings, home_locations = check_home(home or Path.home())
        findings += home_findings

    findings = remove_duplicates(findings)
    score_all(findings)
    # Most dangerous first; then by file and line so the order is stable.
    findings.sort(key=lambda f: (-f.points, f.file_path, f.line_number or 0))

    return ScanResult(
        root=str(folder),
        files_scanned=len(scanned),
        findings=findings,
        home_locations=home_locations,
        scanned_paths=[path.relative_to(root).as_posix() for path in scanned],
    )
