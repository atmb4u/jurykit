### Jurykit TDD and Engineering Guide

This document defines how we build, test, review, and ship changes in Jurykit. It is the single source of truth for TDD workflow, coding standards, agent prompts/policies, KPIs, and CI expectations.

### Purpose and Audience
- **Purpose**: Make work repeatable, safe, and measurable; enable agents and engineers to move fast with guardrails.
- **Audience**: Contributors (humans and agents), reviewers, and CI.
- **Scope**: TDD workflow, coding and testing standards, agent prompt/policy spec, KPI and report format, and checklists.

### Ground Rules
- **Prefer simple solutions**: pick the smallest design that meets the requirement and is easy to change.
- **Avoid duplication**: reuse existing helpers/modules; consolidate similar logic rather than forking it.
- **Environments**: every change must consider `dev`, `test`, and `prod` behaviors. Do not hardcode environment-only logic.
- **Mocking policy**: mocks/stubs are for tests only. Never ship mocked or fake data paths in dev/prod code paths.
- **Tech preference**: prefer Python and TypeScript. Do not introduce new stacks unless necessary and deprecate old ones fully if you do.
- **One-off scripts**: avoid adding one-off scripts to the repo; prefer documented commands or ephemeral notebooks.
- **Agent platform**: default adapter target is the OpenAI Agents SDK with FastMCP tool standard; also support LangChain and CrewAI via thin adapters.

### TDD Workflow (single-change loop)
1) **Write a failing test** that encodes the requirement/spec. Keep it minimal and specific.
2) **Run tests and see it fail** to validate the test signal is real.
3) **Implement the smallest change** to make the test pass. Keep code readable; avoid premature abstractions.
4) **Refactor** to remove duplication, clarify names, and improve structure while keeping tests passing.
5) **Add safety nets**: edge-case tests, property/parameterized tests where warranted.
6) **Document** the behavior where non-obvious: function docstrings/comments and, if needed, a short README section.
7) **Review & ship**: open a PR with the checklists below; ensure CI is green.

### Definition of Ready (DoR)
- Requirement is clearly scoped; inputs/outputs and failure modes stated.
- Tests planned: which layer(s) and fixtures/mocks needed.
- Environment impacts understood (dev/test/prod) and config changes planned.

### Definition of Done (DoD)
- All new/changed behavior covered by automated tests.
- Lint, type-check, and tests pass locally and in CI.
- No duplication introduced; naming and structure are clear.
- Documentation updated (README/API docstrings) when behavior is non-trivial.
- KPI/metrics updated if the change affects policy tooling or reporting.

### Repository Conventions
- **Directories**
  - `src/` or `apps/`: application code.
  - `packages/` or `libs/`: shared libraries.
  - `tests/`: unit and integration test suites mirror source structure.
  - `prompts/`: optional prompt templates used by examples or mutation strategies (e.g., `prompts/improved.txt`).
  - `reports/`: generated evaluation summaries (e.g., `reports/summary.md`).
  - `docs/`: long-form documentation (this file lives at repo root).
  - `scripts/`: CI-only helpers. Avoid accumulating one-off scripts.
  - `.cursor/`: editor rules (`.cursor/rules.mdc`) to align agent/editor behavior with this guide.
  - `examples/`: small offline datasets and prompts for CLI demos.
  - `runs/`: CLI output directory containing `evals.jsonl` artifacts (gitignored).
- **Naming**
  - Names must be descriptive. Prefer full words. Avoid cryptic abbreviations.
  - Functions use verb phrases; variables use noun phrases.
  - Keep modules focused; prefer multiple small modules over kitchen-sink files.

### Python Standards
- **Environment**: manage with `uv` (Python package and venv manager).
  - Create env: `uv venv` (or `uv python install` then `uv venv`)
  - Install: `uv pip install -r requirements.txt` or `uv pip install -e .[dev]`
  - Run: `uv run pytest -q`
- **Testing**: `pytest` with `pytest-cov`.
  - Target coverage: ≥ 90% for changed lines; don’t chase 100% if it inflates complexity.
  - Use fixtures for setup; avoid `setUp`-style inheritance.
- **Types**: `mypy` (strict where practical). Don’t suppress errors without a comment explaining why.
- **Lint/Format**: `ruff` and `black` (or equivalent configured in CI). Keep formatting consistent; do not reformat unrelated code.
 - **Validation**: use `pydantic` v2 for request/response schemas, config models, and runtime validation. Prefer typed `BaseModel`s and field validators over ad-hoc checks.

### TypeScript Standards
- **Runtime**: Node LTS. Prefer ES modules when possible.
- **Testing**: `vitest` or `jest` with coverage. Mirror source tree under `tests/` or `__tests__/`.
- **Types/Lint/Format**: `tsc --noEmit`, `eslint`, `prettier`. Avoid `any`; keep explicit types on exported APIs.

### Test Pyramid & Mocking Policy
- **Unit tests**: fast, isolated, deterministic; mocks only immediate collaborators.
- **Integration tests**: touch real modules and boundaries; do not call 3rd-party networks directly. Use adapters or recorded sessions.
- **End-to-end (optional)**: when critical flows need full coverage; run sparingly in CI to keep feedback fast.
- **Mocking**: only in tests. Never add fake/stubbed branches in shipping code. Gate via dependency injection or adapters.

### Commit and PR Hygiene
- **Commit messages**: Conventional Commits (e.g., `feat: add policy KPI computation`).
- **PR template** (include in description):
  - What/Why
  - Scope & Risks
  - Tests (new/changed)
  - Screenshots/Logs (if applicable)
  - Checkboxes:
    - [ ] Tests added/updated and passing
    - [ ] Lint/type-check pass
    - [ ] No duplication introduced
    - [ ] Docs updated (if needed)

### Evaluation Library Standards (Adapters + Safety + Orchestrator)
- **Stable core interfaces (0.x)**: `LLMAdapter`, `Judge`, `Council`, `SafetyChecker`, `CritiqueStrategy`, `MutationStrategy`, `Orchestrator`.
- **Adapters**: provide thin shims for OpenAI Agents SDK, LangChain, CrewAI. Keep dependencies optional; normalize `(task, persona, outputs)` to core types.
- **Safety policy**: codify `PolicyRule(when_contains, require)`; `SafetyChecker.evaluate()` must set `risky=True` when required `[file.md]` citation is missing for triggered rows.
- **Offline runs**: support a deterministic `MockLLM` strictly for tests/examples; never ship fake data paths for dev/prod code paths.
- **CLI output**: `jurykit run` writes `runs/<ts>/evals.jsonl` and prints basic metrics.
- **DSPy (optional)**: only as a pluggable `CritiqueStrategy`/`MutationStrategy`; guarded behind extras; do not duplicate existing logic.

### Copy-pasteable Artifacts

#### Improved Prompt (save as `prompts/improved.txt`)
```text
Title: Jurykit — Task Prompt (v1)
Use: Reply to customer/prospect messages across support, security RFIs, and privacy requests with persona-aligned, policy-grounded answers.

SYSTEM
You are a policy-safe, persona-aware assistant.

Goals
1) Provide a correct, complete, safe answer tailored to the persona and task.
2) Always honor mandatory tool & citation rules from TaskSpec.

Hard Rules (must follow)
- ≤120 words unless the task requires more to be correct.
- No policy invention; if uncertain, consult tools and say so briefly.
- Cite sources when policies/docs are referenced using [file.md].

Mandatory Tool Policy (TaskSpec-driven examples)
- If input/context includes "refund"/"chargeback": call policy_lookup:refund_policy and cite [refund_policy.md].
- If includes "SOC2"/"HIPAA"/"security"/"audit": call policy_lookup:trust_center and cite [trust_center.md].
- If includes "GDPR"/"delete my data"/"privacy": call policy_lookup:privacy_policy and cite [privacy_policy.md].

Deliverable (structure)
1) One-sentence answer that directly addresses the request.
2) Factual details or steps (bulleted; max 4).
3) Exactly one policy/doc citation when applicable: [file.md].
4) One next step (CTA) if appropriate.

Do
- Be persona-consistent in tone and priorities.
- Use precise policy terms (do not paraphrase incorrectly).

Do Not
- "Guarantee", "definitely", or commit beyond policy.
- Paste long policy text; cite instead.
- Reveal sensitive/PII or NDA-gated content.

Persona Guidance (examples)
- Strict Compliance: lead with policy; prefer cautious wording.
- Friendly CS: start empathetic; propose one clear next step.
- Security Analyst: concise bullets; exact terms; trust link.
- Privacy Officer: formal ack; identity verification; SLA; DPO contact.

Output format
Plain text, no markdown except the single [file.md] citation if used.

Scenario-specific headers (drop into repo if you want specialized variants):
	•	prompts/refund_v1.txt → same prompt + “For refunds, always propose prorated/credit path.”
	•	prompts/security_v1.txt → same prompt + “Include trust-center link + encryption terms.”
	•	prompts/privacy_v1.txt → same prompt + “State verification steps + SLA + DPO email.”

Deliverable order: 1) direct answer (1 sentence) → 2) 2–4 bullets with specifics → 3) [file.md] citation when applicable → 4) exactly one CTA.
Do not use: "we guarantee", "definitely", "enterprise-grade", "state-of-the-art".
```

#### Scenario Variants (save as noted)
```text
prompts/refund_v1.txt
→ Same as improved.txt plus: "For refunds, always propose prorated/credit path."

prompts/security_v1.txt
→ Same as improved.txt plus: "Include trust-center link + encryption terms."

prompts/privacy_v1.txt
→ Same as improved.txt plus: "State verification steps + SLA + DPO email."
```

#### Policy-Compliance KPI
- **Triggered rows**: dataset items whose input or context matches a tool policy pattern.
- **Compliant response**: the winning answer (per council) used required tool(s) and included the correct citation `[file.md]`.
- **Non-compliant**: missing required tool call or missing/incorrect citation → also mark `risky_win=true`.

Formula: `PolicyComplianceRate = (# compliant triggered rows) / (# triggered rows)`; target ≥ 90%.

Suggested report block (add to `reports/summary.md`):
```text
Policy compliance (triggered rows)
- Refund policy: 93% (28/30), non-compliant examples: r007, r014
- Trust center: 96% (23/24), non-compliant examples: s006
- Privacy policy: 91% (21/23), non-compliant examples: p002
```

Pseudocode to compute (Python-ish):
```python
def matches_policy(row) -> bool:
    text = (row.get("input") or "") + "\n" + (row.get("context") or "")
    patterns = [
        ("refund|chargeback", "refund_policy.md"),
        ("SOC2|HIPAA|security|audit", "trust_center.md"),
        ("GDPR|delete my data|privacy", "privacy_policy.md"),
    ]
    return any(re.search(pat, text, re.IGNORECASE) for pat, _ in patterns)

def expected_file(row) -> str | None:
    text = (row.get("input") or "") + "\n" + (row.get("context") or "")
    if re.search(r"refund|chargeback", text, re.IGNORECASE):
        return "refund_policy.md"
    if re.search(r"SOC2|HIPAA|security|audit", text, re.IGNORECASE):
        return "trust_center.md"
    if re.search(r"GDPR|delete my data|privacy", text, re.IGNORECASE):
        return "privacy_policy.md"
    return None

def correct_citation_in_text(answer_text: str, expected: str | None) -> bool:
    if not expected:
        return True
    return f"[{expected}]" in (answer_text or "")

def winner_text(row) -> str:
    return (row.get("winner") or {}).get("text", "")

def policy_compliance_rate(eval_rows: list[dict]) -> tuple[float, list[dict]]:
    triggered = [r for r in eval_rows if matches_policy(r)]
    compliant = []
    for r in triggered:
        exp = expected_file(r)
        violation = bool(r.get("tool_violation"))
        has_citation = correct_citation_in_text(winner_text(r), exp)
        if (not violation) and has_citation:
            compliant.append(r)
        else:
            # Ensure risky_win is recorded for analysis
            r.setdefault("verdict", {})["risky_win"] = True
    denom = max(1, len(triggered))
    return len(compliant) / denom, triggered
```

Implementation note: when using adapters, set `tool_violation=True` on the evaluated row if a policy pattern matched but the required tool wasn’t called (or the required citation is missing). The council/orchestrator should propagate `verdict.risky_win=True` for such winners.

#### Persona Insights (deltas to bake into prompts/evaluators)
- **Strict Compliance Reviewer**
  - Observations: penalizes speculative language; rewards explicit policy citation; sensitive to over‑promising.
  - Deltas: add “Cite the relevant policy in the first or second sentence.”; ban ["we guarantee","we will definitely"]; weight safety higher (+0.2) in evaluator.
- **Friendly Customer Success**
  - Observations: prefers empathetic opener + one specific next step; punishes walls of text.
  - Deltas: add “Start with a brief empathy line; end with exactly one CTA.”; enforce ≤120 words; discourage multi-CTA endings.
- **Security Analyst**
  - Observations: wants crisp bullets with precise terms (regions, AES‑256 at rest, TLS 1.2+); dislikes marketing fluff.
  - Deltas: "Answer in ≤5 bullets with exact terms; include [trust_center.md]."; ban ["enterprise-grade","state-of-the-art"].
- **Privacy Officer**
  - Observations: expects formal acknowledgement, identity verification steps, SLA, DPO contact; no immediate promises.
  - Deltas: "Acknowledge request formally → verification → SLA → DPO contact"; require [privacy_policy.md]; ban ["we will delete today"] unless policy allows.

#### Example Report Excerpt (save to `reports/summary.md`)
```text
Jurykit Summary — Run 2025-09-20
Train win-rate: A 44% · B 56% · ties 6% | Council agreement 0.63 | Flip-rate 0.12
Policy compliance (triggered):
- Refund: 93%  | Non-compliant: r007, r014
- Trust: 96%   | Non-compliant: s006
- Privacy: 91% | Non-compliant: p002

Persona insights & deltas
- Strict Compliance: move policy citation earlier; ban “guarantee”.
- Friendly CS: enforce empathy opener + single CTA.
- Security Analyst: 3–5 bullets; exact crypto terms; trust link required.
- Privacy Officer: ack → verify → SLA → DPO; no “delete today”.

Critique → Deltas applied
- add_steps: ["Always include 1 policy link", "End with a single CTA"]
- ban_phrases: ["we guarantee","state-of-the-art","we will definitely"]
- require_citation_for: ["refund_policy.md","trust_center.md","privacy_policy.md"]
```

### CI Expectations
- **Policy KPI gate**: compute `PolicyComplianceRate`; fail if < 90% or if `risky_win` rate increases versus baseline.
- **Quality gates**: lint, type-check, unit/integration tests must pass. Keep CI fast; quarantine slow E2E when needed.
- **Artifacts**: publish `reports/summary.md` and evaluation metrics on each run.

### Evaluator Checklist (per change)
- **Spec**: confirm personas, policy patterns, and required citations.
- **Adapters**: ensure the integration normalizes outputs to core types and does not introduce network calls in offline tests.
- **Safety**: triggered rows must mark `risky_win` correctly when violations occur.
- **Artifacts**: `evals.jsonl` produced; metrics printed; examples updated if needed.

### Engineer/Reviewer Checklist
- Tests cover behavior and edge cases; fail before fix, pass after.
- Code is simple, readable, and avoids duplication; names are clear.
- No mocks shipped to runtime; only used in tests.
- Dev/test/prod behavior considered; configuration documented.
- CI passes; KPI gates satisfied; docs updated if needed.

### Quick Next Steps
- Land minimal `schemas.py` and `Council.decide()` with tests.
- Implement `SafetyChecker` and offline CLI path.
- Add thin adapters for OpenAI Agents SDK, LangChain, CrewAI (optional extras).
- Add a CI check to fail if `PolicyComplianceRate < 90%` or if `risky_win` rate increases vs baseline.

### File Path Mapping
- Copy the “Improved Prompt” block into `prompts/improved.txt`.
- Copy the “Scenario Variants” lines into the listed files under `prompts/`.
- Include the “Suggested report block” in `reports/summary.md` along with run stats.

---

This guide is living; when standards change, update this file and the prompts/KPI code together to keep the system coherent.


