PYTHON ?= python
NODE ?= node

.PHONY: run test test-audio test-cov lint ruff format format-check types dotenv security check

run:
	$(PYTHON) -m uvicorn guitar_preset.api:app --host 127.0.0.1 --port 8731 --env-file .env --reload

test:
	$(PYTHON) -m pytest

test-audio:
	$(NODE) --test tests/js/*.mjs

test-cov:
	$(PYTHON) -m pytest --cov=guitar_preset --cov-report=term-missing --cov-report=xml --cov-fail-under=80

lint:
	$(PYTHON) -m ruff check src tests

ruff: lint

format:
	$(PYTHON) -m ruff format src tests

format-check:
	$(PYTHON) -m ruff format --check src tests

types:
	$(PYTHON) -m mypy src

dotenv:
	$(PYTHON) -c 'from dotenv_linter.cli import cli; cli()' .env.example

security:
	$(PYTHON) -m bandit -r src
	$(PYTHON) -m pip_audit --skip-editable

check: lint format-check types test-cov test-audio dotenv security
