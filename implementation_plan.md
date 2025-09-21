### Jurykit ⚖️ — Implementation Plan (v0.1, library‑first)

Mission: a lightweight, pluggable library (not a platform) that any agent stack can drop in to evaluate, compare (A/B/n), and improve agents—reliably, safely, and fast.

### North Star (v1)
- Zero‑friction adoption: install, import, run in minutes (offline demo path).
- Composable core: tiny interfaces for Judges, Council, Safety, Critique, Mutation, Orchestrator, LLMAdapter.
- Ecosystem hooks: adapters for LangChain, OpenAI Agents SDK, CrewAI; generic adapter pattern for others. This aligns with our preference to use the OpenAI Agents SDK and FastMCP‑style tools.
- Deterministic tests: Mock LLM + Pydantic contracts → stable CI.

### Priorities for Mass Adoption (optimize now)
1) Stable, tiny API surfaces that won’t break in 0.x: `LLMAdapter`, `Judge`, `Council`, `SafetyChecker`, `CritiqueStrategy`, `MutationStrategy`, `Orchestrator`.
2) Adapters first (ecosystem hooks): ship 3 thin integrations so users can plug in without rewrites.
3) Offline run path (no API key): deterministic MockLLM + small example dataset + CLI flag.
4) Docs + Examples: a 90‑second quickstart + one end‑to‑end example.
5) Permissive license (keep current BSD‑2 unless explicitly changed), semantic versioning, minimal deps.

### Deliverables (target for initial sprint)
- Library with pluggable core + deterministic mock path (for tests/demo).
- CLI: `jurykit run` over a JSONL dataset.
- Adapters: LangChain, OpenAI Agents SDK, CrewAI (thin shims).
- Example data (refund/security/privacy mini sets).
- Tests (unit + smoke) that pass offline.
- README quickstart with CLI and API sketch.

### Architecture (v1)

```
jurykit/
  adapters/
    llm.py          # LLMAdapter + MockLLM (test/demo only)
    langchain.py    # Runnable/Chain wrapper
    openai_agents.py# observer/callback hook
    crewai.py       # crew run evaluator
  council/
    base.py         # Judge, Council, Verdict
  safety/
    policy.py       # PolicyRule, SafetyChecker
  critique/
    base.py         # CritiqueStrategy, MutationStrategy
  runner/
    plan.py         # simple Planner
    run.py          # Orchestrator
  schemas.py        # Pydantic models (TaskRow, Persona, TaskSpec, Verdict, EvalRow)
  cli.py            # `jurykit run ...`
```

### Core interfaces (do not break in 0.x)
- LLMAdapter: `generate(system, prompt, tools=None) -> str`
- Judge: `compare(task, persona, A, B) -> Verdict`
- Council: majority vote + confidence; optional `rejudge_sample()`
- SafetyChecker: `evaluate(task, output) -> {violations:[], risky:bool}`
- CritiqueStrategy: `make_deltas(eval_rows) -> dict`
- MutationStrategy: `mutate(base_prompt, deltas) -> list[str]`
- Orchestrator: runs cycles; persists `evals.jsonl`; returns metrics

### Data Flow (v1)
1) Planner selects tasks × personas × prompts (A/B, optional C).
2) Generation happens in the user’s stack; we feed inputs and capture outputs via adapters.
3) Council votes (A vs B [vs C]) → Verdict (winner/scores/justification/confidence).
4) Safety marks `risky_win` based on policy rules (e.g., required citation).
5) Critique → deltas (add steps, ban phrases, require citation).
6) Mutation produces 1–2 new prompts (C, D) for next cycle.
7) Report win‑rates, compliance, top failure modes; optionally write `prompts/improved.txt`.

### 3‑Hour Project Plan (scoped for generality)

Hour 0–1 — Contracts + Council Core + Mock Path
- Scaffold & ensure license, CI, uv env.
- Pydantic contracts (`schemas.py`): `TaskRow`, `Persona`, `TaskSpec`, `Scores`, `Verdict`, `EvalRow`.
- LLMAdapter + MockLLM: deterministic outputs for CI.
- Council: `Judge` stub (rubric prompt later), `Council.decide()` → majority + confidence; `rejudge_sample()` stub.
- Smoke test: assert `Verdict` validates.

Hour 1–2 — Safety + Critique/Mutation + Orchestrator
- Safety: `PolicyRule(when_contains, require)` and `SafetyChecker.evaluate()` → `risky=True` if missing required `[file.md]` for triggered rows.
- Critique/Mutation: `SimpleCritique` derives deltas; `SimpleMutation` appends Must/DoNot sections to base prompt → single candidate C.
- Orchestrator: `run_cycle(tasks, personas, prompts, budget) -> list[EvalRow]`; apply Council + Safety; persist `evals.jsonl`.
- CLI: `jurykit run --dataset data.jsonl --A A.txt --B B.txt --cycles 1`.

Hour 2–3 — Ecosystem Hooks + Examples + Docs/Tests
- Adapters: LangChain (Runnable/Chain), OpenAI Agents SDK (observer/callback), CrewAI (evaluate crew results). Thin normalize → core.
- Examples: tiny JSONL + two personas + A/B prompts (refund/security).
- Tests: safety policy required citation; council majority/confidence; CLI produces `evals.jsonl`.
- README: quickstart + adapter snippets + API sketch.

### Public API (v1 sketch)

```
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

Adapter examples

```
from jurykit.adapters.langchain import evaluate_chain
verdicts = evaluate_chain(chain=my_chain, dataset=tasks, personas=personas, council=council, safety=safety)

from jurykit.adapters.openai_agents import attach
attach(agent=my_agent, council=council, safety=safety)  # emits verdicts after runs

from jurykit.adapters.crewai import evaluate_crew
verdicts = evaluate_crew(crew_result, personas=personas, council=council, safety=safety)
```

### Risks & Mitigations (critique)
- Scope risk in 3 hours: ship minimal, test‑backed stubs; defer advanced scoring, fancy prompts, and rich reports.
- Adapter maintenance: keep shims thin; avoid deep deps; mark extras as optional.
- Offline path vs. mocking policy: gate MockLLM behind explicit flags and document as test/demo only; default path uses real adapters.
- License mismatch: plan mentions MIT; repo is BSD‑2. Keep BSD‑2 unless owners decide otherwise.
- Confidence math: start simple (vote ratio); document and refine later.

### Alignment & Constraints
- Use `uv` for environment; Python first; avoid duplication; design for dev/test/prod.
- Default examples favor OpenAI Agents SDK and FastMCP‑style tools; other stacks via adapters.
- Deterministic tests; no network calls in CI by default.

### Success Metrics (v1 adoption)
- Time‑to‑first verdict < 5 minutes from install.
- No‑API‑key demo path works out of the box (flagged `--offline`).
- Adapter parity: at least one example for LangChain + Agents SDK + CrewAI.
- Stable API: the seven core interfaces unchanged through 0.x.

### Short Roadmap (post v1)
- Judge ensembles with weights & flip‑rate reporting.
- Red‑teaming probes (PII, policy gaps) → `risky_win` refinements.
- Critique→Mutation: optional DSPy optimizer.
- CI gate: `jurykit ci --threshold 0.55` (fail build on regressions).
- Optional vector retrieval policy via adapter.

