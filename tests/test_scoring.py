import pytest

from keysniff.finding import Finding
from keysniff.scoring import level_for, score, score_all


def make(**fields) -> Finding:
    """A Finding with boring defaults, so each test only sets what matters."""
    defaults = dict(
        rule_id="test-rule", title="Test", file_path="app.env", line_number=1,
        masked_value="****", what_it_can_do="", fix="",
    )
    defaults.update(fields)
    return Finding(**defaults)


@pytest.mark.parametrize(
    "points, level",
    [(60, "CRITICAL"), (45, "CRITICAL"), (44, "HIGH"), (30, "HIGH"), (29, "MEDIUM"), (20, "MEDIUM"), (19, "LOW"), (0, "LOW")],
)
def test_levels(points, level):
    assert level_for(points) == level


def test_production_database_in_dot_env_is_critical():
    # 40 base + 10 live + 5 project + 5 auto-loaded = 60
    finding = make(base_points=40, looks_live=True, in_project=True, auto_loaded=True)
    score(finding)
    assert (finding.points, finding.level) == (60, "CRITICAL")


def test_stripe_test_key_is_low():
    # 10 base - 10 safe + 5 project = 5
    finding = make(base_points=10, looks_safe=True, in_project=True)
    score(finding)
    assert (finding.points, finding.level) == (5, "LOW")


def test_github_token_in_mcp_config_is_high():
    # 30 base + 5 project = 35
    finding = make(base_points=30, in_project=True)
    score(finding)
    assert finding.level == "HIGH"


def test_home_file_gets_no_project_bonus():
    finding = make(base_points=40, in_project=False)
    score(finding)
    assert finding.points == 40


def test_same_secret_in_two_files_gets_bonus():
    a = make(base_points=20, file_path="a.env", fingerprint="same")
    b = make(base_points=20, file_path="b.env", fingerprint="same")
    c = make(base_points=20, file_path="c.env", fingerprint="other")
    score_all([a, b, c])
    assert (a.points, b.points, c.points) == (30, 30, 25)


def test_permission_findings_are_always_medium():
    finding = make(base_points=40, looks_live=True, is_permission=True)
    score(finding)
    assert finding.level == "MEDIUM"
