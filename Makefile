.PHONY: build test run clean test-unit test-bdd test-odin setup

# Odin targets
build:
	odin build src/ -out:irc-server

run: build
	./irc-server

test-odin:
	odin test src/

check:
	odin check src/

# Python targets
setup:
	python -m venv .venv
	.venv/bin/pip install -e ".[dev]"

test-unit:
	.venv/bin/python -m pytest tests/unit/ -v

test-bdd: build
	.venv/bin/python -m pytest tests/ -v --ignore=tests/unit

# Combined targets
test: test-odin test-unit test-bdd

clean:
	rm -f irc-server
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
