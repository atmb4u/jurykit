# JuryKit Usage Guide (Preview)

This document explains how to exercise the completed JuryKit project using the
synthetic tools and datasets that live under `examples/`.  The guide mirrors the
Test-Driven Development plan so contributors can validate the end-to-end flow
once Phase 1 lands.

## 1. Environment Setup

1. Create and activate a virtual environment.
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```
2. Install JuryKit with development extras so the CLI and tooling are available.
   ```bash
   pip install -e '.[dev,agents]'
   ```
3. Run the quick health check to ensure dependencies resolve.
   ```bash
   pytest -q
   ```

You can swap `pip` with `uv` if preferred (`uv pip install -e '.[dev,agents]'`).

## 2. Example Assets

The repository bundles a deterministic sandbox that mirrors the TDD plan.

- `examples/tools/` implements fake CRM, email, calendar, and HTTP fetch tools
  that never perform network calls.  They provide predictable responses for
  domains such as `acme.com` and `example.com` so CI remains stable.
- `examples/agent_factory.py` exposes `make_agent(variant=...)` which builds the
  payload handed to the OpenAI Agents SDK.  Variant **A** uses the default
  `auto` tool behaviour while Variant **B** aggressively calls tools and exposes
  extra functions such as `send_email` and `schedule_meeting`.
- `examples/datasets/basic.yaml` captures four synthetic customer-support tasks
  along with rule-based assertions that the Structured Output needs to satisfy.
- `examples/experiments/tool_behavior.yaml` is the primary experiment spec used
  in the Phase 1 test plan.  It wires the dataset, agent factory, metrics, and
  gate configuration together.

These assets are designed so that `pytest` can run the CLI end-to-end without
needing network access.

## 3. Running an Experiment

After installing the project, invoke the CLI against the bundled experiment:

```bash
jurykit run -e examples/experiments/tool_behavior.yaml --report out/
```

This command will:

- Load the dataset from `examples/datasets/basic.yaml` and fan out tasks across
  the declared variants (`A` and `B`).
- Instantiate each variant using `examples.agent_factory:make_agent`.
- Execute the synthetic runs, collect tracing statistics, and evaluate rule
  judges against the Structured Output produced by each episode.
- Emit a JSON summary alongside a compact HTML dashboard into `out/`.

A zero exit code signals that the configured gates passed.  If a gate fails,
`jurykit` exits with a non-zero status and the report details which metric fell
outside of the allowed delta.

## 4. Inspecting Reports

The runner produces two artefacts by default:

- `out/report.json` — machine-readable metrics, gates, sample transcripts, and
  trace links for each variant.
- `out/index.html` — an interactive summary that highlights deltas and embeds
  three to five illustrative episodes.

Open the HTML report in a browser to inspect per-task behaviour.  The trace
links are placeholders in the synthetic environment; once tracing adapters are
wired to Langfuse/Arize they will resolve to the external observability system.

## 5. Customising Variants

You can tweak the experiment without editing the runner code by adjusting the
YAML:

- Modify `variants.B.model_settings.temperature` to explore different policy
  knobs.
- Add or remove tools under `variants.B` to emulate product changes.
- Adjust `metrics.gates` to reflect stricter thresholds (e.g., latency limits).

Re-run the CLI after each change to validate how metrics shift between variants.

## 6. Next Steps

The Phase 2 roadmap introduces an LLM-based judge.  Once implemented, you can
extend `examples/experiments/tool_behavior.yaml` with an additional `llm` judge
block and the runner will incorporate `judge_agreement` into the metrics
payload.

For further details on implementation milestones, refer to `TDD.md`.
