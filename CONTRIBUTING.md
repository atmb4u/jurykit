# Contributing to Jurykit

Thanks for your interest in contributing!

## Getting started
- Install Python 3.9+
- Create env with uv and install dev deps:
  ```bash
  uv venv && source .venv/bin/activate
  uv pip install -e .[dev]
  ```
- Run tests/lint/type-check:
  ```bash
  pytest -q
  ruff check . && black --check . && mypy src
  ```

## TDD workflow
1. Write a failing test under `tests/`.
2. Implement the smallest change in `src/` to pass the test.
3. Refactor and keep coverage healthy.

## Commit/PR
- Use Conventional Commits (e.g., `feat: add agent respond()`)
- Open PRs to `main`. CI must pass.
- Update docs when behavior is non-trivial.

## Code style
- Python: type hints (mypy), ruff, black; keep functions small and names descriptive.
- Avoid duplication; prefer simple solutions.

## Security
- Do not include secrets in code or tests.
- See `SECURITY.md` for reporting vulnerabilities.
