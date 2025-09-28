# Repository Guidelines

## Project Structure & Module Organization
The Python package lives under `src/jurykit`; place runtime modules here so they ship with the wheel. Keep public APIs exposed through `jurykit/__init__.py` and add inline module docstrings for new components. Shared fixtures, persona scripts, and integration scenarios belong in `tests/`; mirror the import path so `tests/test_cli.py` exercises `src/jurykit/cli.py`. Distribution artifacts under `dist/` are generated—never edit them. `pyproject.toml` is the single reference for dependencies, extras, and tool settings; update it alongside code changes.

## Build, Test, and Development Commands
Create an isolated environment, then install the development extras: `python -m venv .venv && source .venv/bin/activate`, followed by `pip install -e .[dev]`. Run `pytest` for the default quiet run with coverage (configured to fail under 80%). Use `pytest tests/test_cli.py -k scenario_name` to focus on a case. `ruff check src tests` enforces lint rules, while `black src tests` formats to 100-character lines. Type-safety is enforced with `mypy src tests`. Build local artifacts with `python -m build`; publish only signed archives in `dist/`.

## Coding Style & Naming Conventions
Follow Black formatting (100-char lines, four-space indents) and keep imports sorted per Ruff. Prefer typed function signatures and dataclasses or Pydantic models for structured data. Modules and packages use lowercase with underscores; classes use CapWords; constants stay UPPER_SNAKE_CASE. Guard external SDK interactions behind lightweight adapters so agents can be mocked in tests.

## Testing Guidelines
All new features need pytest coverage and should include regression cases for policy edge conditions. Name tests `test_<feature>` and keep shared fixtures in `tests/conftest.py`. When adding asynchronous flows, provide both happy-path and failure-path assertions. Ensure `pytest --cov=src --cov-report=term-missing` passes before opening a PR and attach coverage deltas if thresholds are tight.

## Commit & Pull Request Guidelines
Use conventional commit prefixes (`feat:`, `fix:`, `docs:`, `build:`) consistent with current history. Keep messages in the imperative mood and mention relevant modules (`feat: add jurykit.cli persona hooks`). Every PR needs: summary of changes, validation notes (`pytest`, `ruff`, `mypy`), linked issues, and screenshots or transcript snippets when agent behavior changes. Request review from at least one policy maintainer before merging.
