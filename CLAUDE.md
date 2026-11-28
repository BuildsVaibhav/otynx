# KeySniff – instructions for Claude

## Project
KeySniff is a read-only, offline Python CLI that scans a folder for secrets
and risky AI-agent settings an agent could reach, and ranks them by damage.
The full spec is in SPEC.md. Read it before starting any task.

## About me
I'm learning Python. I understand variables, data types and operators,
and I'm learning the rest by reading and changing real code.

## How to work with me
- Work on ONE task from the SPEC.md build plan at a time.
- Before writing code, explain the plan in 3-5 simple sentences.
- Keep each change small (one file or one function when possible).
- After writing code, explain new Python ideas in plain words
  (e.g. what a dataclass or a regex group is).
- Write or update a pytest test for every new behaviour, and run pytest.
- When I ask "quiz me", ask me 3 questions about the code we just wrote.

## Hard rules
- Never add network calls.
- Never print, log or store a full secret; always use masking.py.
- Never put a real-looking secret string in a file; build test secrets
  in code at runtime (e.g. "AKIA" + "TESTONLY" + "1234ABCD").
- Never read the contents of files under ~/.ssh.
- Don't add new dependencies without asking me first.

## Commands
- Run tests: pytest
- Run the tool: python -m keysniff scan <folder>
