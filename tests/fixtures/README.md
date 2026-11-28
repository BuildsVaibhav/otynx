# Test fixtures

Small fake projects that the tests scan, for example `leaky-app/`,
`clean-app/` and `placeholder-app/` (see "Testing plan" in SPEC.md).

Never put a real or real-looking secret in a file here. Tests build fake
secrets in code at runtime, e.g. `"AKIA" + "TESTONLY" + "1234ABCD"`.
