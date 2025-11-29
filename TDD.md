# JuryKit — Test-Driven Development Plan (Phased)

This document defines a concrete, test-first plan to implement the JuryKit library described in the technical design. It organizes work into phases with acceptance criteria, detailed checklists, and CI expectations so contributors can land reliable increments quickly.

## 0) Principles & Goals

- Build a small, reliable, SDK-first A/B harness for the OpenAI Agents SDK—focused on toggling control-flow and policy knobs: `tool_use_behavior`, instructions (static/dynamic), `output_type` (Structured Outputs), guardrails, light `model_settings`, and handoffs.
- Prefer rule-based checks with Structured Outputs for deterministic CI gating; optionally add an LLM judge for secondary evaluation/calibration.
- Keep datasets synthetic and deterministic; run fast with stable outcomes suitable for CI.
- Leverage SDK-native tracing; avoid internal factory shims. Only add thin adapters for trace linking and optional export.
- Keep the library minimal, typed, and testable. Avoid heavy web benchmarks or judge-only scoring in CI.

## 1) Tooling, Environment, and Conventions

- Python version: 3.9+ (see `pyproject.toml`).
- Package source under `src/jurykit`; tests under `tests/` mirroring imports.
- Typing and style: Pydantic v2 for models where helpful, dataclasses elsewhere, Ruff + Black formatting (100 cols), Mypy strict settings from `pyproject.toml`.
- Commit messages: conventional commits (e.g., `feat:`, `fix:`, `docs:`) referencing modules.

### Environment (uv preferred)

```bash
# create and activate a local venv
uv venv
source .venv/bin/activate

# install with dev + agents extras
uv pip install -e '.[dev,agents]'

# sanity
uv run -- python -V
uv run -- pytest -q
```

Notes:
- If you cannot use `uv`, fallback to: `python -m venv .venv && source .venv/bin/activate && pip install -e '.[dev,agents]'`.
- Use `uv run` when invoking tooling: `uv run -- pytest`, `uv run -- ruff check src tests`, etc.

### Repository commands

```bash
# formatting & lint
uv run -- ruff check src tests
uv run -- black --check src tests

# type checking
uv run -- mypy src tests

# tests with coverage (CI gate at 80% from pyproject)
uv run -- pytest
```

## 2) Project Layout (planned)

```
src/jurykit/
  ab/
    __init__.py
    types.py              # AgentFactory Protocol, Task model
    variants.py           # build_variant_factory, clone_agent helpers for A/B from a base Agent
    metrics.py            # Metrics dataclass and helpers
    judges/
      __init__.py
      base.py             # Judge ABC and result types
      rule.py             # RuleJudge (schema + contains/regex)
      llm_responses.py    # LLMJudge (pairwise) — Phase 2
    reporters/
      __init__.py
      json.py             # JSON reporter
      html.py             # HTML summary reporter
    tracing.py            # thin adapter for Agents SDK tracing
    runner.py             # run_experiment core orchestrator (calls SDK-native factory)
  datasets/
    __init__.py
    validators.py         # dataset yaml schema/validation
  cli.py                  # `jurykit run -e EXP --report out/`

examples/
  tools/fake_crm.py       # deterministic: @acme.com -> pro, else free
  tools/fake_email.py
  tools/fake_calendar.py
  tools/fake_fetch.py
  agent_factory.py        # builds Agents SDK Agent with knobs
  agent_variants.py       # builds A/B variants from an existing Agent via variants API
  datasets/basic.yaml
  experiments/tool_behavior.yaml
  experiments/variants_from_existing.yaml
```

## 3) Test Strategy Overview

- Unit tests first for each module with deterministic fixtures and fakes.
- Integration tests to validate end-to-end experiment execution on the synthetic dataset/tools.
- Calibration tests for LLM judge agreement (Phase 2), guarded to not run in PR CI if they require network; prefer Responses API with temp=0 and mockable transport.

### Must-pass local/CI checks

- `ruff check src tests`
- `black --check src tests`
- `mypy src tests`
- `pytest --cov=src --cov-report=term-missing` (fail under 80%)

## 4) Metrics (definitions)

- `success_rate`: proportion of tasks passing all rule checks (and optional judge gates if enabled in an experiment).
- `steps_p95`: 95th percentile of LLM/tool steps per episode (from tracing events).
- `tool_success_rate`: successful tool call ratio (non-error tool outcomes / total tool attempts).
- `p95_latency_ms`: 95th percentile of end-to-end task latency in milliseconds.
- `tokens_total`: total tokens consumed across all runs and variants (sum of input+output tokens reported by SDK).
- `parse_error_rate`: fraction of outputs failing Structured Output parsing.
- `guardrail_block_rate`: fraction of tasks blocked by input/output guardrails.
- Phase 2+: `judge_agreement`: agreement between rule checks and LLM judge on labeled pairs.

## 5) Reports and Gates

- JSON report contains metrics per variant, deltas, gates, informative samples, and `trace_link` for each sample.
- HTML report: compact delta view with 3–5 illustrative episodes and trace links.
- Gates enforce experiment-defined thresholds, e.g., `require_no_accuracy_drop`, `max_p95_latency_ms`, `max_tokens_delta_pct`.
- CLI exit code: non-zero if gates fail.

---

# Phased Implementation (TDD)

Each phase lists: scope, tests to write first, implementation tasks, and a checklist with acceptance criteria.

## Phase 1 — Minimal A/B + Rule Judges

Scope: Runner orchestrates variants × tasks × N runs using synthetic tools; collects metrics from SDK tracing; implements RuleJudge; emits JSON and HTML reports; enforces gates; CLI usable.

### Write tests first

Unit:
- `tests/test_cli.py`
  - runs `jurykit run -e examples/experiments/tool_behavior.yaml --report out/` and creates `report.json` and `index.html`; exits 0 when gates pass.
- `tests/ab/test_types.py`
  - `Task` parsing from dataset YAML; invalid rows raise clear errors.
- `tests/ab/test_rule_judge.py`
  - schema validation success/failure; contains on `$.answer`; regex on `$.reasoning`.
- `tests/ab/test_metrics.py`
  - aggregation correctness for p95, rates, token sums; stable with deterministic inputs.
- `tests/ab/test_runner_min.py`
  - smoke: executes one task × 1 run per variant; collects steps/tokens; success rate computed.
- `tests/datasets/test_validators.py`
  - validates dataset YAML schema (required fields, types, de-dup task ids).

Integration:
- `tests/integration/test_experiment_basic.py`
  - given `examples/agent_factory.py` and `examples/tools/*`, variant B meets gates (≤ 2.5s p95, ≥ −10% tokens vs A, no accuracy drop) and report includes `trace_link`.

### Implement to satisfy tests

- `src/jurykit/ab/types.py`
  - `AgentFactory` Protocol; `Task` dataclass with `id`, `user`, `rules`.
- `src/jurykit/ab/judges/base.py`
  - `Judge` ABC; `JudgeResult` model (pass/fail per check, summary).
- `src/jurykit/ab/judges/rule.py`
  - RuleJudge: JSON Schema validation and simple `contains`/`regex` path checks.
- `src/jurykit/ab/metrics.py`
  - `Metrics` dataclass + reducers for p95, rates, token sums; helpers to merge run shards.
- `src/jurykit/ab/tracing.py`
  - Thin adapter to read Agents SDK spans for steps, tool outcomes, guardrail events, tokens, latency; return normalized episode stats with `trace_link`.
- `src/jurykit/ab/reporters/json.py` and `src/jurykit/ab/reporters/html.py`
  - Emit report structures and compact HTML view.
- `src/jurykit/ab/runner.py`
  - `run_experiment(spec_path: str, report_dir: str) -> Report`; load YAML; call `agent_factory(variant)`; execute tasks for `runs` with seed; collect metrics; run judges; compute deltas and gates; write reports.
- `src/jurykit/datasets/validators.py`
  - Dataset YAML schema and validation utilities.
- `src/jurykit/cli.py`
  - Parse args; call `run_experiment`; set exit code on gates.

Examples (for tests):
- `examples/tools/fake_crm.py`, `fake_email.py`, `fake_calendar.py`, `fake_fetch.py` (deterministic returns).
- `examples/agent_factory.py` (variants A/B as described; Structured Output model `Answer`).
- `examples/datasets/basic.yaml` and `examples/experiments/tool_behavior.yaml`.

### Acceptance criteria

- Variant B passes gates in the provided experiment (≤ p95 2.5s, ≥ −10% tokens, no accuracy drop).
- Report includes valid trace links and 3–5 informative samples.
- CI green: ruff, black check, mypy, pytest with ≥80% coverage.

### Variants API (for Agents SDK engineers)

To quickly derive A/B variants from an existing Agent object, use the small helper API:

- `jurykit.ab.variants.build_variant_factory(base_agent, variations)`
  - Clones `base_agent` per call, applies the variant (dict overrides or mutator function),
    then applies any per-call overrides supplied by the experiment spec.
  - Prefers Pydantic `model_copy` when available; falls back to deep copy + setattr.
- `jurykit.ab.variants.clone_agent(base_agent)` deep-clones an agent (Pydantic-aware).

Example usage:

```python
from jurykit import build_variant_factory

base = existing_agent
make_agent = build_variant_factory(
    base,
    {
        "A": lambda a: a,  # identity
        "B": {"model_settings": {"temperature": 0.0}},
    },
)

agent_b = make_agent("B", name="My B Agent")
```

Example factory for YAML:

```python
# examples/agent_variants.py
from jurykit import build_variant_factory
from examples.agent_factory import make_agent as base_factory

def make_agent(variant: str, **overrides):
    base = base_factory("A")
    variations = {
        "A": lambda a: a,
        "B": {"model_settings": {"temperature": 0.0}},
    }
    factory = build_variant_factory(base, variations)
    return factory(variant, **overrides)
```

Example experiment YAML:

```yaml
experiment: variants-from-existing
dataset: examples/datasets/basic.yaml
agent_factory: examples.agent_variants:make_agent
runs: 1
seed: 7
variants:
  A: { description: control from base agent }
  B: { description: treatment lowered temperature and instruction nudge }
judges:
  - type: rule
    checks:
      - kind: json_schema
  - type: llm
report:
  formats: [json, html]
```

### Checklist

- [x] Create `ab` module skeletons and exports in `jurykit/__init__.py` as public API
- [x] Implement `Task`, `AgentFactory`, and validation
- [x] Implement `RuleJudge` with schema + contains/regex
- [x] Implement metrics reducers (p95, rates, tokens, guards)
- [x] Implement tracing adapter to normalize SDK spans
- [x] Implement runner orchestration and gates
- [x] Implement JSON + HTML reporters
- [x] Implement CLI and argument parsing
- [x] Add examples: fake tools, agent factory, dataset, experiment
- [x] Add variants API (`ab/variants.py`), example factory, and YAML spec
- [x] Add unit and integration tests listed above
- [x] Ensure coverage ≥ 80% and CI passes

## Phase 2 — LLM Judge + Calibration

Scope: Add pairwise LLM judge using the Responses API with a strict JSON rubric; randomize A/B order; compute `judge_agreement`; warn if < 0.85 on labeled pairs.

### Write tests first

- `tests/ab/test_llm_judge.py`
  - deterministic rubric parsing; enforces schema; stable at temp=0; randomized A/B order recorded.
- `tests/integration/test_llm_judge_calibration.py`
  - labeled subset shows judge agreement ≥ threshold; mismatches are surfaced.

### Implement to satisfy tests

- `src/jurykit/ab/judges/llm_responses.py`
  - LLM judge client; temp=0; strict JSON schema for `{winner, reasons, confidence}`; handles timeouts and parsing errors gracefully.
- Integrate into `runner.py` behind experiment flag; record `judge_agreement` and include in report.

### Acceptance criteria

- Judge runs only when configured; does not block CI unless explicitly gated.
- Agreement metric computed and included in summary; samples annotate judge verdicts.

### Checklist

- [x] Implement LLM Judge with strict JSON schema
- [x] Randomize A/B order per task and record mapping
- [x] Add judge metrics and reporting
- [x] Add calibration tests and fixtures

## Phase 3 — Handoffs & Guardrails A/B

Scope: Support toggles that change handoff topology (generalist vs specialist) and guardrail thresholds; capture delegation rate and block rates.

### Write tests first

- `tests/integration/test_handoffs_topology.py`
  - measures handoff rate and latency deltas between topologies.
- `tests/ab/test_guardrails.py`
  - input/output block events increase `guardrail_block_rate` and are reflected in metrics.

### Implement to satisfy tests

- Extend agent factory overrides to control handoffs/guardrails.
- Extend tracing adapter to capture handoffs (as tool events) and guardrail blocks.
- Extend runner metrics aggregation and report schema to include delegation rate.

### Acceptance criteria

- Handoffs and guardrail toggles change metrics predictably in examples.

### Checklist

- [x] Add handoff/guardrail toggles to agent factory
- [x] Capture handoffs and guardrail blocks in tracing adapter
- [x] Add delegation rate metric and reporting
- [x] Extend datasets/experiments to cover scenarios

## Phase 4 — Reporters & Integrations

Scope: Add optional Langfuse/Arize trace linking via SDK TracingProcessor; document one-liners for setup.

### Write tests first

- `tests/ab/test_trace_linking.py`
  - reporter includes valid `trace_link`; integration stub simulates external link formatting.

### Implement to satisfy tests

- `tracing.py`: plug-in `TracingProcessor`/export hook; inject `trace_link` into episodes.
- Documentation updates for integrations.

### Acceptance criteria

- Reports surface clickable links; minimal configuration documented.

### Checklist

- [ ] Implement trace-link injection
- [ ] Document Langfuse/Arize configuration snippet

## Phase 5 — Optional Adapters (later)

Scope: Non-CI research adapters for Promptfoo/TruLens/Phoenix/Ragas.

### Checklist

- [ ] Add adapter interfaces; wire to `Judge` where appropriate
- [ ] Provide example experiments; mark as non-blocking in CI

---

## 6) Datasets & Fixtures

- Keep all datasets synthetic; avoid PII. Place under `examples/datasets/`.
- Dataset YAML schema (validated in `datasets/validators.py`) minimally includes:

```yaml
- id: crm-001
  user: "What plan is acme.com on?"
  rules:
    json_schema: Answer  # refers to output_type
    contains:
      path: $.answer
      any_of: ["pro", "free", "scheduled", "delivered"]
```

- Experiment YAML (example subset):

```yaml
experiment: "ab-tool-loop-001"
dataset: "examples/datasets/basic.yaml"
agent_factory: "examples.agent_factory:make_agent"
variants: { A: {...}, B: {...} }
judges:
  - type: rule
    checks:
      - kind: json_schema
    - kind: contains
        path: $.answer
        any_of: ["pro", "free", "scheduled", "delivered"]
metrics:
  collect: [success_rate, steps_p95, tool_success_rate, p95_latency_ms, tokens_total,
            parse_error_rate, guardrail_block_rate]
  gates:
    require_no_accuracy_drop: true
    max_p95_latency_ms: 2500
    max_tokens_delta_pct: -10
runs: 3
seed: 7
tracing: on
```

## 7) CLI Contract

- Command: `jurykit run -e <experiment.yaml> --report <dir>`
- Outputs: `<dir>/report.json`, `<dir>/index.html`, plus optional `episodes.jsonl` (Phase 4 extra).
- Exit codes: `0` on gates pass; `>0` on failure or invalid inputs.

## 8) CI (GitHub Actions)

- Triggers: PRs to `dev` and `main`.
- Steps (outline):
  1. Checkout
  2. Setup Python + uv
  3. Install `-e '.[dev,agents]'`
  4. Run `ruff`, `black --check`, `mypy`, `pytest`
  5. Run a smoke experiment: `jurykit run -e examples/experiments/tool_behavior.yaml --report out/`
  6. Upload `out/` as artifact

Example snippet:

```yaml
jobs:
  ci:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v3
      - run: uv venv && source .venv/bin/activate
      - run: uv pip install -e '.[dev,agents]'
      - run: uv run -- ruff check src tests
      - run: uv run -- black --check src tests
      - run: uv run -- mypy src tests
      - run: uv run -- pytest
      - run: uv run -- jurykit run -e examples/experiments/tool_behavior.yaml --report out
```

## 9) Security & PII

- Use only synthetic datasets; no real user payloads.
- If logging real inputs is ever added, strip/pseudonymize before writing reports and rely on SDK tracing controls for sensitive spans.

## 10) Risks & Mitigations

- Network dependence for LLM judge: keep optional and mockable; default to rule judges in CI.
- Drifting tool outputs: keep fake tools deterministic; add canary suites separately.
- Flaky latency: aggregate across multiple runs and report p95; keep synthetic tools fast.

## 11) Definition of Done (per phase)

- Green unit and integration tests for the phase’s scope
- Lint, format, and type checks pass
- Coverage ≥ 80% across `src`
- CLI supports documented flags and produces expected artifacts
- Reports include required fields and valid `trace_link`
- For Phase 1 acceptance: Variant B passes gates in the example experiment

---

## 12) Contributor Notes

- Keep public APIs re-exported from `jurykit/__init__.py`.
- Prefer adapters and thin wrappers over deep integrations; the OpenAI Agents SDK is the runtime of record.
- Avoid adding new tech stacks for testing unless existing tools are exhausted; remove duplicates if you must switch.

---

This document is the source of truth for iterative delivery. Update it when requirements evolve and reference it in PR descriptions under “Validation Notes”.
