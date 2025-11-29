# JuryKit

A minimal, typed A/B harness around the OpenAI Agents SDK. It focuses on toggling agent knobs (tool_use_behavior, instructions, output schemas), collecting deterministic metrics, enforcing simple gates, and producing compact JSON/HTML reports suitable for CI.

## Install

We recommend uv for environment management.

```bash
uv venv
source .venv/bin/activate
uv pip install -e '.[dev,agents]'
```

Sanity checks:

```bash
uv run -- python -V
uv run -- pytest -q
```

## Quick start (Agents SDK engineers)

You already have an Agent object and want fast A/B variants. Use the variants builder to derive multiple configurations from a single base Agent.

```python
from jurykit import build_variant_factory

base_agent = my_existing_agent  # your concrete Agents SDK Agent

make_agent = build_variant_factory(
    base_agent,
    {
        "A": lambda a: a,  # identity/control
        "B": {"model_settings": {"temperature": 0.0}},  # override example
    },
)

agent_a = make_agent("A")
agent_b = make_agent("B", name="My Treatment Agent")
```

Wire it into an experiment YAML and run:

```yaml
experiment: variants-from-existing
dataset: examples/datasets/basic.yaml
agent_factory: examples.agent_variants:make_agent
variants:
  A: { description: control from base agent }
  B: { description: treatment lowered temperature and instruction nudge }
judges:
  - type: rule
    checks:
      - kind: json_schema
report:
  formats: [json, html]
```

```bash
uv run -- jurykit run -e examples/experiments/variants_from_existing.yaml --report out
```

Artifacts:
- `out/report.json`: machine-readable summary (metrics, samples, gates)
- `out/index.html`: compact dashboard with metrics table and sample episodes

## What you get

- Rule judges (schema, contains, regex)
- Optional pairwise LLM judge (deterministic local rubric) with agreement metric
- Metrics: success_rate, steps_p95, tool_success_rate, p95_latency_ms, tokens_total,
  parse_error_rate, guardrail_block_rate, delegation_rate
- Gates: require_no_accuracy_drop, max_p95_latency_ms, max_tokens_delta_pct
- Trace links per episode in reports for easy cross-referencing (`trace://…`)

## Concepts

- Dataset Task: `id`, `user`, `rules`, optional `metadata` to influence synthetic flows
- Variants: A/B entries that tweak agent behavior via `examples.agent_factory:make_agent` or a variants builder from an existing Agent
- Judges: rule checks by default; LLM-style judge for calibration (no network)
- Tracing: synthetic adapter captures tool calls, tokens, latency, guardrail blocks, delegations

## CLI

```bash
jurykit run -e <experiment.yaml> --report <dir>
```

Exit codes:
- 0 when all gates pass
- 1 when gates fail or inputs are invalid

## Experiment YAML (excerpt)

```yaml
experiment: ab-tool-loop-001
dataset: examples/datasets/basic.yaml
agent_factory: examples.agent_factory:make_agent
variants:
  A:
    description: Baseline auto tool selection.
  B:
    description: Prefers tools and enables cold email automation.
judges:
  - type: rule
    checks:
      - kind: json_schema
      - kind: contains
        path: $.answer
        any_of: ["pro", "free", "scheduled", "delivered"]
      - kind: regex
        path: $.reasoning
        pattern: "(lookup|pricing|calendar|email)"
metrics:
  collect:
    - success_rate
    - steps_p95
    - tool_success_rate
    - p95_latency_ms
    - tokens_total
    - parse_error_rate
    - guardrail_block_rate
    - delegation_rate
  gates:
    require_no_accuracy_drop: true
    max_p95_latency_ms: 2500
    max_tokens_delta_pct: -10
report:
  formats: [json, html]
  samples:
    include: 4
```

## Programmatic API

```python
from jurykit import run_experiment

result = run_experiment("examples/experiments/tool_behavior.yaml", "out")
assert result.passed()
```

Exports in `jurykit/__init__.py`: `run_experiment`, `ExperimentResult`, `Task`, `AgentFactory`,
plus variants helpers `build_variant_factory`, `clone_agent`, and types.

## Development

Setup:
```bash
uv venv && source .venv/bin/activate
uv pip install -e '.[dev,agents]'
```

Common tasks:
```bash
uv run -- ruff check src tests
uv run -- black --check src tests
uv run -- mypy src tests
uv run -- pytest
```

Coverage gate is 80%+ (see `pyproject.toml`).

## Tests and Phases

This repo implements TDD phases described in `TDD.md`.

- Phase 1: Minimal A/B + Rule Judges (runner, metrics, reporters, CLI)
- Phase 2: LLM judge + calibration (local deterministic rubric)
- Phase 3: Handoffs & Guardrails A/B
  - Delegation inferred from tool use behavior and call count
  - Guardrail blocks simulated via task metadata (`metadata.guardrail_block: true`)
  - Metrics include `delegation_rate` and `guardrail_block_rate`
- Phase 4: Reporters & Integrations
  - Trace links emitted and surfaced in JSON/HTML

See tests under `tests/` for contract coverage:
- `tests/integration/test_experiment_basic.py`
- `tests/integration/test_handoffs_topology.py`
- `tests/ab/test_guardrails.py`
- `tests/ab/test_trace_linking.py`
- `tests/ab/test_runner_min.py`, `tests/ab/test_types.py`, etc.

## Examples

- Tools: `examples/tools/` implement deterministic CRM, email, calendar, and fetch fakes.
- Agent factory: `examples/agent_factory.py` builds SDK-native `Agent` objects with structured outputs and tool behavior toggles.
- Variants from an existing Agent: `examples/agent_variants.py` and `examples/experiments/variants_from_existing.yaml`.

## CI guidance

Typical CI steps:
```yaml
- uses: astral-sh/setup-uv@v3
- run: uv venv && source .venv/bin/activate
- run: uv pip install -e '.[dev,agents]'
- run: uv run -- ruff check src tests
- run: uv run -- black --check src tests
- run: uv run -- mypy src tests
- run: uv run -- pytest
- run: uv run -- jurykit run -e examples/experiments/tool_behavior.yaml --report out
```

## Notes

- The OpenAI Agents SDK is the runtime of record; this library stays thin and testable.
- Datasets are synthetic and deterministic; do not include PII.
- Public APIs are re-exported through `jurykit/__init__.py`.
