"""A first, tiny test that only checks the project is set up correctly."""

import keysniff


def test_package_can_be_imported():
    # If the setup is right, Python can find our package and its version.
    assert keysniff.__version__ == "0.0.1"
