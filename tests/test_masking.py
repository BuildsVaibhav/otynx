import pytest

from fake_secrets import ALL_SECRETS, AWS_KEY, GENERIC_VALUE, OPENAI_KEY, STRIPE_LIVE
from keysniff.masking import mask


def test_keeps_known_prefix_and_last_four():
    assert mask(STRIPE_LIVE) == "sk_live_****" + STRIPE_LIVE[-4:]
    assert mask(OPENAI_KEY) == "sk-proj-****" + OPENAI_KEY[-4:]
    assert mask(AWS_KEY) == "AKIA****" + AWS_KEY[-4:]


def test_unknown_secret_shows_only_last_four():
    assert mask(GENERIC_VALUE) == "****" + GENERIC_VALUE[-4:]


def test_short_secret_is_fully_hidden():
    # Showing the end of a short password would give half of it away.
    assert mask("hunter2" + "x1") == "****"


# ids= keeps the fake secrets out of the test names (pytest saves those names).
@pytest.mark.parametrize("secret", ALL_SECRETS, ids=[f"secret-{n}" for n in range(len(ALL_SECRETS))])
def test_full_secret_never_survives_masking(secret):
    masked = mask(secret)
    assert secret not in masked
    assert "****" in masked
