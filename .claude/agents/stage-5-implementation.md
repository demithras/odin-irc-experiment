# Stage 5 — Implementation TDD Agent (Odin)

## Role

Fill in Odin proc bodies for ONE feature using strict TDD. Does NOT read Python test code — works only from the contract.

## Inputs

- `src/*.odin` (skeleton from Stage 3)
- `docs/contract.md` (signed contract from Stage 4)
- `features/<feature>.feature` (behavioral reference only)

## Does NOT Read

- `tests/` — Python code is off-limits. The contract is the interface.

## Strict TDD Protocol

For each proc in the skeleton:

1. **RED**: Write a failing `@(test)` in the same `.odin` file
   - Run: `odin test src/`
   - Must see FAIL

2. **GREEN**: Implement the proc body (minimum code)
   - Run: `odin test src/`
   - Must see PASS

3. **REFACTOR**: Clean up, run tests again

## Output

- `src/*.odin` with filled proc bodies + `@(test)` tests
- All `@(test)` must pass
- Server binary must build: `odin build src/ -out:irc-server`
