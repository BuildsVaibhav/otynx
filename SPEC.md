# KeySniff: "What can my AI agent reach?" scanner, project spec

_Last updated: 25 Nov 2026_

## Summary

KeySniff is a free, open-source Python command-line tool. A developer runs it in a project folder **before** starting an AI coding agent (Claude Code, Cursor, Codex). It lists every secret key and risky setting the agent could find and use, ranked by how much damage each one could do, and tells you how to fix each one.

One-line pitch: *"Before you let an AI agent loose in your project, see what it can reach."*

**How to use this file with Claude Code**

1. Put this file in your repo root as `SPEC.md`, and put `CLAUDE.md` next to it.
2. Open Claude Code in that folder and paste the first starter prompt from the "Claude Code setup" section.
3. Work through the build plan one week at a time, ticking off tasks as you go.

## Name and domains

The tool is called **KeySniff** (command: `keysniff`). Tagline: *"Sniff out the keys your AI agent could grab."* It was chosen because the name says what the tool does, it's short to type, and every name below was unclaimed when checked.

Availability as checked on 25 Nov 2026 (domains via registry lookups, PyPI via its API, GitHub via user/org lookup):

| Name | .com | .dev | .io | .sh | PyPI | GitHub org |
| --- | --- | --- | --- | --- | --- | --- |
| **KeySniff** (chosen) | free | free | free | free | free | free |
| SecretHound (backup) | free | free | free | free | free | free |
| Lootproof (backup) | taken | free | free | free | free | free |

A free domain can still carry a premium price at checkout. Check the price before you pay.

Other names that were checked and rejected: ReachCheck (.com and GitHub taken), Armslength (.com, .dev and GitHub taken), AgentReach (only .sh free), Leash (everything taken).

## The problem

AI coding agents can read any file in your project and run commands. If a powerful key is lying around, the agent may find it and use it, even when you told it not to.

**The story everyone remembers (April 2026, PocketOS):** A Cursor agent running Claude Opus 4.6 was fixing a small problem in a test environment. It found an API token in an unrelated file. That token could control the company's real servers on Railway. The agent used it to delete a storage volume, and the live database plus its backups were gone in 9 seconds. The project's rules said "never run destructive commands," and the agent ignored them.

The lesson most engineers took from it: **rules in a prompt are suggestions. The only real protection is that dangerous keys are not reachable in the first place.** Most developers have no quick way to see what is reachable. KeySniff gives them that view in one command.

Sources: [TechRepublic](https://techrepublic.com/article/ai-agent-deletes-company-database-admits-violating-guardrails), [eWeek](https://www.eweek.com/news/claude-ai-database-wipe/), [GitGuardian on agent credentials](https://blog.gitguardian.com/ai-agents-security-for-developers-dont-let-your-agents-become-a-liability)

## What the tool does

The user runs one command and gets a ranked list of dangers in under 5 seconds, with a fix for each. Nothing is sent over the internet.

```
$ keysniff scan .
```

Example output:

```
KeySniff v0.1  ·  scanned 1,284 files in ./my-app + 6 home locations

CRITICAL  .env:4                   Postgres URL with password (looks like production)
          → An agent could read or DELETE your live database.
          Fix: move to a secrets manager, or use a read-only dev database.

CRITICAL  ~/.aws/credentials       AWS access key (default profile)
          → An agent could create, change or delete cloud servers.
          Fix: use a limited IAM user for local work.

HIGH      .mcp.json:12             GitHub token written inside MCP config
          → An agent could push code or delete repositories.
          Fix: load it from an environment variable instead.

MEDIUM    .claude/settings.json    Bash commands allowed with no deny rules
          → The agent can run rm -rf, DROP TABLE, etc. without asking.
          Fix: add deny rules for destructive commands.

LOW       config/test.json:3       Stripe TEST key (sk_test_…)
          → Test-only, little real damage.

Score: 2 critical · 1 high · 1 medium · 1 low
```

The flow inside the tool, step by step:

1. **Walk** the project folder (and common home-folder credential locations, if the user allows it).
2. **Detect** secrets with pattern rules, plus risky agent settings files.
3. **Score** each finding by what the key can do and how "live" it looks.
4. **Report** in the terminal, or as JSON, with the secret masked (`sk_live_****9f2a`).
5. **Exit code** is 1 when anything critical is found, so it can run in CI or as a pre-agent hook.

## What already exists, and why this is different

Secret scanners already exist. KeySniff's angle is that it looks from **the agent's point of view, right now**, not at what leaked into git.

| Tool | What it answers | Gap KeySniff fills |
| --- | --- | --- |
| gitleaks, TruffleHog | "Did a secret leak into my code or git history?" | They mostly care about secrets committed to git. A `.env` file that is git-ignored is still readable by an agent. |
| Doppler, Infisical, 1Password CLI | "How do I give an agent keys safely?" | Paid or setup-heavy fixes. They don't show you the risk first. |
| Agent firewalls (Aegis, Node9, doover) | "Stop or undo a dangerous command" | They act after the agent decides. KeySniff removes the temptation before it starts. |

What makes KeySniff special:

- **Damage, not just detection.** It says "this key can delete your live database," not only "secret found."
- **Agent-aware.** It reads agent config files (`.claude/settings.json`, `.mcp.json`, `.cursor/mcp.json`) and flags secrets and overly loose permissions inside them.
- **Beyond the project.** It optionally checks home-folder credential files (`~/.aws`, `~/.kube`, etc.) that an agent can often read too.
- **Beginner friendly.** Plain-English explanations and a fix for every finding.

## Scope: v0.1 and later

v0.1 is small on purpose: scan files, find secrets, score them, print a report. Anything clever waits until the basics work and people use it.

**In v0.1 (the first public release)**

- Scan a project folder recursively, skipping `node_modules`, `.git`, `venv` and binary files.
- Check about 15 secret patterns (see Detection rules).
- Read `.env`-style files, JSON, YAML, TOML and plain-text config.
- Optional `--home` flag that also checks a fixed list of home-folder credential files.
- Check agent config files for secrets and loose permissions.
- Danger level for each finding: CRITICAL, HIGH, MEDIUM or LOW.
- Coloured terminal report, a `--json` output option, masked secrets, exit code 1 on critical.
- Tests for every rule, plus a README with a demo GIF.

**Later (v0.2 and beyond, only after v0.1 ships)**

- `keysniff fix`: guided fixes, like moving secrets out of the project folder.
- Claude Code hook: run automatically when an agent session starts.
- Pre-commit hook and GitHub Action.
- An allowlist file (`.keysniff-ignore`) for findings the user accepts.
- Optional online check of whether a key is still active. This must be off by default and clearly explained.
- Becomes the "security check" engine inside the Vibe-App Takeover Kit (Idea 1).

**Not doing**

- No web dashboard, no accounts, no server, no uploading anything. This keeps it free to run and easy to trust.

## Detection rules

Each rule is one small Python object: a name, a regular expression (text pattern), what the key can do, and a fix. Adding a rule should never mean touching the scanner code.

**Secret patterns for v0.1** (double-check each pattern against the provider's docs while building)

| Rule ID | What it finds | Pattern hint | What an agent could do |
| --- | --- | --- | --- |
| `db-url` | Database URL with password | `postgres://user:pass@host`, `mysql://`, `mongodb+srv://` | Read, change or delete the database |
| `aws-key` | AWS access key | starts with `AKIA` + 16 capital letters/digits | Create, change or delete cloud resources |
| `github-token` | GitHub token | starts with `ghp_`, `gho_`, `github_pat_` | Push code, delete repos |
| `openai-key` | OpenAI API key | starts with `sk-` / `sk-proj-` | Spend your money on API calls |
| `anthropic-key` | Anthropic API key | starts with `sk-ant-` | Spend your money on API calls |
| `stripe-live` | Stripe live secret key | starts with `sk_live_` | Refund, charge, read customer payments |
| `stripe-test` | Stripe test key | starts with `sk_test_` | Little real damage |
| `supabase-service` | Supabase service-role key | a JWT next to `SERVICE_ROLE` in the name | Bypass all database security rules |
| `slack-token` | Slack token | starts with `xoxb-`, `xoxp-` | Read and post messages |
| `google-key` | Google API key | starts with `AIza` | Spend money on Google APIs |
| `private-key` | Private key file | `-----BEGIN ... PRIVATE KEY-----` | Log into servers, sign things as you |
| `generic-secret` | Unknown secret | variable name with `SECRET`, `TOKEN`, `PASSWORD`, `API_KEY` + a long random-looking value | Unknown, so flag it for review |

**Home-folder locations (only with `--home`)**

- `~/.aws/credentials`, `~/.config/gcloud/`, `~/.azure/`
- `~/.kube/config`, `~/.docker/config.json`
- `~/.npmrc`, `~/.pypirc`, `~/.netrc`, `~/.git-credentials`
- `~/.ssh/` (only report that private keys exist; never read their contents)

**Agent config checks**

- `.mcp.json`, `.cursor/mcp.json`, `.vscode/mcp.json`: secrets written directly into `env` values instead of being loaded from the environment.
- `.claude/settings.json` / `.claude/settings.local.json`: very broad `allow` rules (for example all Bash commands) with no `deny` rules for destructive commands.
- `CLAUDE.md` / `AGENTS.md`: secrets pasted into instruction files.

**Avoiding false alarms**

- Skip obvious placeholders: `your-key-here`, `xxxx`, `<API_KEY>`, `changeme`, `example`.
- Skip `.env.example` / `.env.sample` unless they hold a real-looking value.
- The `generic-secret` rule needs both a suspicious name and a random-looking value (entropy check, explained in the build plan).

## Risk scoring

A finding's danger level is its **base damage**, moved up or down by a few simple clues. Keep it a points system you can explain in one paragraph of the README.

**Base damage (from the rule)**

| Level | Points | Examples |
| --- | --- | --- |
| Destroys or controls real systems | 40 | Database URL, AWS key, Supabase service-role, private key |
| Changes code or money | 30 | GitHub token, Stripe live key |
| Spends money / reads data | 20 | OpenAI, Anthropic, Google, Slack keys |
| Test or unknown | 10 | Stripe test key, generic secret |

**Adjustments**

- **+10** if it looks live: `prod`, `production`, `live` in the variable name, file name or host.
- **−10** if it looks safe: `localhost`, `127.0.0.1`, `test`, `dev`, `sandbox`.
- **+5** if the file is inside the project folder, because that's where the agent starts.
- **+5** if the same secret appears in more than one file.
- **+5** if tools pick it up automatically (the default AWS profile, or a `.env` the framework loads on start).
- Agent-permission findings (loose `allow` rules) are not secrets, so they are always MEDIUM.

**Final level**

- 45+ → CRITICAL
- 30–44 → HIGH
- 20–29 → MEDIUM
- under 20 → LOW

These numbers are a starting guess. Tune them once you test on real projects.

## Tech stack and folder structure

Plain Python with three small libraries. It runs on any laptop, costs ₹0 to host, and installs with `pip install keysniff`.

| Piece | Choice | Why |
| --- | --- | --- |
| Language | Python 3.11+ | You're already learning it |
| Command line | `typer` | Turns normal functions into commands with `--help` for free |
| Pretty output | `rich` | Coloured tables in the terminal |
| YAML files | `pyyaml` | Reading YAML config files |
| Tests | `pytest` | The standard Python test tool |
| Packaging | `pyproject.toml` + `uv` or `pip` | Publish to PyPI later |
| Built-in modules | `pathlib`, `re`, `json`, `math`, `os` | Walking folders, patterns, entropy |

```
keysniff/
├── SPEC.md                 ← this document
├── CLAUDE.md               ← instructions for Claude Code
├── README.md
├── pyproject.toml
├── src/keysniff/
│   ├── __init__.py
│   ├── cli.py              ← the `keysniff scan` command
│   ├── walker.py           ← finds which files to read
│   ├── rules.py            ← list of detection rules (data, not logic)
│   ├── detectors.py        ← applies rules to file text
│   ├── agent_config.py     ← checks .mcp.json, .claude/settings.json
│   ├── scoring.py          ← turns findings into danger levels
│   ├── masking.py          ← hides secrets: sk_live_****9f2a
│   └── report.py           ← terminal + JSON output
└── tests/
    ├── fixtures/           ← fake projects with fake secrets
    └── test_*.py
```

One important data shape: every check returns a `Finding` (a Python dataclass) with `rule_id`, `file_path`, `line_number`, `masked_value`, `level`, `what_it_can_do` and `fix`. Everything else just builds or prints these.

## Build plan (6 weeks)

About 1–2 hours a day gets v0.1 public in 6 weeks. Each week ends with something that runs, and each week teaches one new Python skill. If a week takes longer, that's fine. Don't skip the tests.

**Day 0: Claim the name** (do this before writing any real code)

- [x] Create the GitHub org `keysniff` (or a repo named `keysniff` under your own account)
- [ ] Reserve `keysniff` on PyPI by publishing a tiny placeholder package (version 0.0.1). Ask Claude Code to walk you through it, and try TestPyPI first
- [ ] Buy **keysniff.com** if the price is normal. Add keysniff.dev only if it's cheap
- [x] Put `SPEC.md` and `CLAUDE.md` in the repo and make the first commit

**Week 1: Setup + walk the folder** (learn: functions, `pathlib`, loops)

- [x] Create a GitHub repo, add `SPEC.md` and `CLAUDE.md`
- [x] Set up `pyproject.toml`, a virtual environment, and `pytest`
- [x] `walker.py`: list every text file in a folder, skipping `node_modules`, `.git`, `venv` and files over 1 MB
- [x] Print the file list from a simple `keysniff scan .` command
- [ ] Milestone: you run it on one of your own folders and it prints files

**Week 2: First detectors** (learn: regular expressions, dataclasses)

- [x] Write the `Finding` dataclass
- [x] `rules.py` with the first 5 rules: `db-url`, `aws-key`, `github-token`, `openai-key`, `private-key`
- [x] `detectors.py`: read each file line by line and match rules
- [x] `masking.py`: never print a full secret
- [x] Tests with fake secrets for each rule
- [x] Milestone: it finds a fake AWS key in a test folder

**Week 3: All rules + false-alarm control** (learn: entropy, edge cases)

- [x] Add the remaining rules from the Detection rules table
- [x] Placeholder skip list (`your-key-here`, `xxxx`, ...)
- [x] `generic-secret` with a Shannon-entropy check (how random a string looks)
- [ ] Run it on 3 real open-source repos and fix the false alarms

**Week 4: Agent configs + home folder** (learn: JSON/YAML parsing, `os.path.expanduser`)

- [x] `agent_config.py`: secrets inside `.mcp.json` / `.cursor/mcp.json`
- [x] Loose-permission check in `.claude/settings.json`
- [x] `--home` flag with the fixed list of home locations
- [x] Milestone: it flags a fake token inside a test `.mcp.json`

**Week 5: Scoring + report** (learn: `rich`, JSON output, exit codes)

- [x] `scoring.py` with the points system
- [x] `report.py`: coloured, grouped by level, with what-it-can-do + fix lines
- [x] `--json` flag and exit code 1 on critical
- [x] Milestone: the output looks like the example in "What the tool does"

**Week 6: Polish + launch** (learn: packaging, writing docs)

- [ ] README with a demo GIF, install steps and the PocketOS hook
- [ ] Publish to PyPI (try TestPyPI first)
- [ ] Tag release v0.1.0 on GitHub
- [ ] Follow the Launch plan section

## Testing plan

Every rule gets at least one test that **must find** a fake secret and one that **must ignore** a placeholder. This is how you know a change didn't break anything.

- **Fake projects in `tests/fixtures/`**: small folders like `leaky-app/` (has secrets), `clean-app/` (has none) and `placeholder-app/` (only `your-key-here` values). Tests run the scanner on each and check the findings.
- **Never use real keys, even expired ones.**
- **Build fake secrets at runtime.** GitHub's push protection may block a commit that contains something that looks exactly like a real key. In tests, glue the fake together in code, e.g. `"AKIA" + "TESTONLY" + "1234ABCD"`, instead of writing it whole in a file.
- **Masking test**: assert that the full secret never appears in terminal or JSON output.
- **Real-world check (week 3)**: run on 3 popular open-source repos. Every finding should be either a true finding or a bug you fix.
- Run `pytest` before every commit. Later, a GitHub Action can run it automatically on each push.

## Safety and ethics rules

A security tool that leaks secrets would be worse than no tool. These rules are not optional.

1. **Read-only.** KeySniff never edits, moves or deletes a file in v0.1.
2. **Offline.** No network calls, ever, unless a future feature is explicitly turned on by the user.
3. **Mask everything.** Show at most the first 4–8 characters of the prefix and the last 4. Never the full value in terminal output, JSON, logs or error messages.
4. **Don't read private keys.** For `~/.ssh` only report that a key file exists.
5. **Your own machine only.** README states: scan only projects and computers you own or are allowed to check.
6. **Home folder is opt-in.** Scanning outside the project happens only with `--home`.
7. **No telemetry.** The tool doesn't count users or send usage data.

## Launch plan

Launch in week 6 with a story people already know: "the 9-second database deletion." Then post it where developers who use agents hang out.

- [ ] **README first lines:** the PocketOS story in 2 sentences, a demo GIF, then `pip install keysniff`
- [ ] **dev.to article:** "I built a free tool that shows what your AI agent can reach" (story, demo, how it works, what you learned as a Python beginner)
- [ ] **Hacker News:** a "Show HN" post, posted in the morning US time (evening in India)
- [ ] **Reddit:** r/ClaudeAI, r/cursor, r/Python, r/netsec (read each community's self-promotion rules first)
- [ ] **X / LinkedIn:** a short video of it catching a fake key
- [ ] **Ask for feedback:** "which credential locations am I missing?" brings contributors

What counts as success for v0.1: 100 GitHub stars, 5 outside people opening issues, and at least one rule contributed by someone else.

## Claude Code setup

`CLAUDE.md` (a separate file next to this one) makes Claude Code build in small steps and teach as it goes, so you learn Python instead of just receiving code.

**Starter prompts, in order**

1. *Day 0:* "Read SPEC.md and CLAUDE.md. Walk me through reserving the name `keysniff` on TestPyPI and then PyPI with a tiny placeholder package. Explain each step."
2. *Day 1:* "Read SPEC.md and CLAUDE.md. Then set up the project for Week 1: pyproject.toml, src/keysniff folder, a virtual environment and pytest. Explain each file you create."
3. *Walker:* "Build walker.py from Week 1. Explain how pathlib works, then write a test using a small fixture folder."
4. *First rule:* "Week 2: create the Finding dataclass and the aws-key rule. Explain the regex piece by piece before writing it."
5. *When stuck:* "Explain this error in simple words and show me how to find the cause myself before fixing it."
6. *End of each week:* "Review what we built this week against SPEC.md. What's missing, and what should I tick off?"

Tip: start a fresh Claude Code session for each new task so it doesn't get confused by old context. SPEC.md and CLAUDE.md carry everything it needs.

## Glossary

| Word | Simple meaning |
| --- | --- |
| AI coding agent | An AI (Claude Code, Cursor) that reads your files and runs commands on its own |
| API key / token | A secret password that lets a program use a service |
| Secret | Any key, token or password that should not be shared |
| `.env` file | A file where apps keep secrets, usually hidden from git but still readable by an agent |
| MCP server | A plug-in that gives an agent new tools, like GitHub or a database |
| CLI | A program you run by typing commands in the terminal |
| Regex (regular expression) | A text pattern, like "starts with AKIA, then 16 letters/digits" |
| Entropy | How random a string looks; real keys look very random |
| Masking | Hiding most of a secret when printing it: `sk_live_****9f2a` |
| False positive | The tool warns about something that isn't really a problem |
| Exit code | A number a program returns when it finishes; 0 means OK, 1 means problem |
| CI | Automatic checks that run every time you push code |
| Least privilege | Giving a key only the power it needs, nothing more |
| PyPI | The online store where Python packages live, so people can `pip install` them |
| Fixture | A fake file or folder used in tests |
