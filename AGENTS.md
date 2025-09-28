# Repository Guidelines

## Project Structure & Module Organization
Source lives in `src/jurykit`, organized by concern: `adapters/` bridges external SDKs, `agent/` and `runner/` wrap orchestration primitives, while `council/`, `critique/`, `metrics/`, and `safety/` capture evaluation logic. The CLI entry point is `src/jurykit/cli.py`, surfaced as the `jurykit` console script. Tests mirror that layout in `tests/`, with JSON fixtures under `tests/data/` for deterministic evaluations. Packaging artifacts land in `dist/`; clean or ignore that directory before opening a pull request.

## Build, Test, and Development Commands
Set up a local dev environment with `pip install -e ".[dev]"`. Key commands:
- `pytest -q --cov=src --cov-report=term-missing`: run the full suite with coverage gates.
- `ruff check src tests` and `black src tests`: lint and format; both enforce the 100-character line length.
- `mypy src tests`: verify the strict type contract enforced by `pyproject.toml`.
- `jurykit run --dataset tests/data/refund_security.jsonl --mock-seed 11`: smoke-test CLI flows offline.

## Coding Style & Naming Conventions
Follow standard Python conventions with four-space indentation and explicit type hints on public APIs. Keep line length ≤100 characters; `black` and `ruff` share this boundary. Modules and functions use `snake_case`, classes stay in `PascalCase`, constants in `SCREAMING_SNAKE_CASE`, and names should surface the persona, policy, or adapter being exercised.

## Testing Guidelines
Test files should follow the `test_*.py` pattern and live alongside related modules in `tests/`. Use parametrized tests for persona and policy matrices, referencing shared data from `tests/data/` to keep fixtures reusable. Coverage must remain above the configured 80% threshold; add regression tests whenever you introduce a new council rule, safety policy, or adapter edge case.

## Commit & Pull Request Guidelines
Write commit subjects in the imperative mood ("add council timeout guard"), optionally prefixed by the touched area ("council:" or "safety:") for quick filtering. Keep bodies wrapped at 72 characters and note any follow-up tasks under a `Co-authored-by` or `Refs:` trailer as needed. Pull requests should summarize functional impact, list new commands or configs, and link to any tracked issues. Include screenshots or JSON snippets when behavior changes the CLI surface, and ensure CI (lint + tests) is green before requesting review.

## Security & Configuration Tips
Review `SECURITY.md` before adding third-party integrations. Never commit provider credentials; read them at runtime via environment variables such as `OPENAI_API_KEY`. When documenting new adapters, state the minimum secret scope required so downstream users can deploy safely.
