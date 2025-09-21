# Jurykit

Lightweight, pluggable evaluation for agents — compare (A/B/n), enforce safety, and iterate prompts fast. Works with OpenAI Agents SDK, LangChain, and CrewAI via thin adapters.

[![CI](https://github.com/your-org/jurykit/actions/workflows/ci.yml/badge.svg)](https://github.com/your-org/jurykit/actions/workflows/ci.yml)
[![License: BSD-2-Clause](https://img.shields.io/badge/License-BSD_2--Clause-blue.svg)](LICENSE)

## Install
```bash
pip install jurykit
```

Optional: set your API key when using real LLMs (not needed for offline demo):
```bash
export OPENAI_API_KEY=sk-...
```

## Quick start (CLI, offline)
```bash
jurykit run --dataset examples/data/refunds.jsonl \
  --A examples/prompts/A.txt --B examples/prompts/B.txt --cycles 1 --offline
```

This produces `runs/<timestamp>/evals.jsonl` and prints summary metrics.

## Quick start (API sketch)
```python
from jurykit.council import Council, Judge
from jurykit.safety.policy import SafetyChecker, PolicyRule
from jurykit.critique import SimpleCritique, SimpleMutation
from jurykit.runner.run import Orchestrator

council = Council([MyJudge(...), MyJudge(...)], referee=MyJudge(...))
safety  = SafetyChecker([PolicyRule(["refund"],["policy_lookup:refund_policy"])])
crit    = SimpleCritique()
mutate  = SimpleMutation()
orc     = Orchestrator(council, safety, crit, mutate)

rows = orc.run_cycle(tasks, personas, {"A": promptA, "B": promptB}, budget=100)
```

## Adapters
- OpenAI Agents SDK: observer/callback to capture outputs and pass to Council.
- LangChain: evaluate a `Runnable`/Chain over a dataset.
- CrewAI: evaluate crew task results.

Install extras as needed (planned):
```bash
pip install "jurykit[agents,langchain,crewai]"
```

## Development
- Python 3.9+
- Use uv for environment management:
  ```bash
  uv venv && source .venv/bin/activate
  uv pip install -e .[dev]
  ```
- Run checks:
  ```bash
  ruff check .
  black --check .
  mypy src
  pytest -q
  ```

## What is included (v0.1 plan)
- Pydantic contracts and Council core with deterministic offline path.
- Safety policy checker with citation requirement support.
- Orchestrator and CLI that produce `evals.jsonl`.
- Thin adapters for OpenAI Agents SDK, LangChain, CrewAI.

## License
BSD 2-Clause. See `LICENSE`.

## Contributing
See `CONTRIBUTING.md` and `CODE_OF_CONDUCT.md`.

## Security
See `SECURITY.md`.

## License
BSD 2-Clause. See `LICENSE`.
