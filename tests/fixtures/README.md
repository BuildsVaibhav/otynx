# Test fixtures

Small fake projects that the tests scan (see "Testing plan" in SPEC.md):

- `clean-app/`: has no secrets at all. KeySniff must find nothing.
- `placeholder-app/`: only placeholder values like `your-key-here`.
  KeySniff must find nothing.
- `leaky-app/`: has fake secrets, so it is **not stored here**. It's
  built at runtime by the `leaky_app` fixture in `tests/conftest.py`.

Never put a real or real-looking secret in a file here. Tests build fake
secrets in code at runtime (see `tests/fake_secrets.py`), e.g.
`"AKIA" + "TESTONLY" + "1234ABCD"`.
