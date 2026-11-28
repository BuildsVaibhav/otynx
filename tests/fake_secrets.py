"""Fake secrets for tests.

They're glued together at runtime ("AKIA" + "TESTONLY" + ...) so no
real-looking key is ever written whole in a file. That keeps GitHub's
push protection happy and follows the rule in CLAUDE.md.
None of these are real keys.
"""

AWS_KEY = "AKIA" + "TESTONLY" + "1234ABCD"
AWS_KEY_2 = "AKIA" + "TESTONLY" + "5678WXYZ"
GITHUB_TOKEN = "ghp_" + "a1B2c3D4e5F6" * 3
OPENAI_KEY = "sk-" + "proj-" + "Ab3dE5fG7h" * 3
ANTHROPIC_KEY = "sk-" + "ant-" + "api03-" + "xY9zQ8wV7u" * 3
STRIPE_LIVE = "sk_" + "live_" + "Zq8wXc4vBn2m" * 2
STRIPE_TEST = "sk_" + "test_" + "Zq8wXc4vBn2m" * 2
SUPABASE_JWT = "eyJ" + "hbGciOiJIUzI1NiJ9" + ".eyJ" + "yb2xlIjoic2VydmljZV9yb2xlIn0" + ".c2ln" + "bmF0dXJlMTIz"
SLACK_TOKEN = "xoxb-" + "1234567890" + "-AbCdEfGhIjKl"
GOOGLE_KEY = "AIza" + "Sy" + "B7x9" * 8 + "Q"
NPM_TOKEN = "npm_" + "Ab12Cd34Ef" * 3 + "Gh56Ij"
PYPI_TOKEN = "pypi-" + "AgEIcHlwaS5vcmc" + "Xy7zW6v5" * 7
DB_PASSWORD = "S3cr3t" + "Pa55w0rd"
GENERIC_VALUE = "q8Zr2Lm9" + "Xv4Tn6Bp" + "1Kd7"
PRIVATE_KEY_HEADER = "-----BEGIN " + "RSA PRIVATE KEY" + "-----"

ALL_SECRETS = [
    AWS_KEY, AWS_KEY_2, GITHUB_TOKEN, OPENAI_KEY, ANTHROPIC_KEY, STRIPE_LIVE,
    STRIPE_TEST, SUPABASE_JWT, SLACK_TOKEN, GOOGLE_KEY, NPM_TOKEN, PYPI_TOKEN,
    DB_PASSWORD, GENERIC_VALUE,
]
