# Jurykit

Lightweight, pluggable evaluation for agents — compare (A/B/n), enforce safety, and iterate prompts fast. Works with OpenAI Agents SDK, LangChain, and CrewAI via thin adapters.

[![CI](https://github.com/your-org/jurykit/actions/workflows/ci.yml/badge.svg)](https://github.com/your-org/jurykit/actions/workflows/ci.yml)
[![License: BSD-2-Clause](https://img.shields.io/badge/License-BSD_2--Clause-blue.svg)](LICENSE)

## Install
```bash
pip install jurykit
```

Optional extras bundle ecosystems:
```bash
pip install "jurykit[agents,langchain,crewai,llms]"
```
Offline path uses the built-in MockLLM—no API key required. For real providers, set environment variables as needed, for example:
```bash
export OPENAI_API_KEY=sk-...
```

## Quick start (CLI, offline)
```bash
jurykit run \
  --dataset tests/data/refund_security.jsonl \
  --prompt A examples/prompts/A.txt \
  --prompt B examples/prompts/B.txt \
  --persona ByTheBook --persona Empathetic \
  --mock-seed 11
```

This prints JSONL rows to stdout. Pass `--output runs/evals.jsonl` to persist results.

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

Install extras as needed:
```bash
pip install "jurykit[agents,langchain,crewai,llms]"
```

Offline usage (no API keys) installs without extras.

### LLM providers (via LiteLLM)

Jurykit uses the LiteLLM Python SDK to call multiple providers with a single, OpenAI-compatible API. Install the extra and set the provider API key environment variable(s) for the model you intend to use.

```bash
pip install "jurykit[llms]"
```

- **Usage in code**:
```python
from jurykit.llm import LLMAdapter, LiteLLM

adapter = LLMAdapter(
    llm=LiteLLM(model="gpt-4o-mini", temperature=0.2)
)
text = adapter.generate("Say hi", system="You are helpful")
```

- **Common providers and env vars** (see the LiteLLM docs for the full matrix):

| Provider | Example model string | Required env vars |
| --- | --- | --- |
| OpenAI | `gpt-4o-mini` | `OPENAI_API_KEY` |
| Anthropic | `claude-3-5-sonnet-20240620` | `ANTHROPIC_API_KEY` |
| Mistral | `mistral-large-latest` | `MISTRAL_API_KEY` |
| Cohere | `command-r` | `COHERE_API_KEY` |
| Groq | `llama-3.1-70b` | `GROQ_API_KEY` |
| Together AI | provider-specific model (see docs) | `TOGETHERAI_API_KEY` |
| Azure OpenAI | `azure/<deployment_name>` | `AZURE_API_KEY`, `AZURE_API_BASE`, `AZURE_API_VERSION` |

- **Notes**:
  - Model strings are provider-specific; consult the LiteLLM docs for exact names and additional configuration like regions, organization IDs, or custom endpoints.
  - Azure OpenAI often uses `model="azure/<deployment_name>"` with `AZURE_API_BASE` and `AZURE_API_VERSION`; see the Azure section in the LiteLLM docs.
  - LiteLLM ensures text is available at `response["choices"][0]["message"]["content"]` and normalizes exceptions to OpenAI-style errors.
  - Docs: [LiteLLM Getting Started](https://docs.litellm.ai/docs/tutorials/installation)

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
