# Stage 6 — Integration Agent

## Role

Run the full BDD suite for ONE feature against the real Odin server.

## Inputs

- Built Odin server binary
- `features/<feature>.feature`
- `tests/steps/<feature>_steps.py`
- `tests/conftest.py` (server lifecycle fixture)

## Process

1. Build server: `odin build src/ -out:irc-server`
2. Start server via conftest fixture
3. Run: `.venv/bin/python -m pytest tests/ -v -k <feature>`
4. Report results

## On Failure

- Analyze which scenario failed and why
- Determine if fix is needed in Odin code or Python test expectations
- Propose fix (do not apply without human approval)
