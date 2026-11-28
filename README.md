# KeySniff

*Sniff out the keys your AI agent could grab.*

Before you let an AI coding agent loose in your project, see what it can reach.
KeySniff scans a folder for secret keys and risky agent settings, ranks them by
how much damage they could do, and tells you how to fix each one. It works
offline and never sends anything over the internet.

> Status: early development (v0.0.1). See [SPEC.md](SPEC.md) for the plan.

## Developer setup

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -e ".[dev]"
pytest
```

Only scan projects and computers you own or are allowed to check.
