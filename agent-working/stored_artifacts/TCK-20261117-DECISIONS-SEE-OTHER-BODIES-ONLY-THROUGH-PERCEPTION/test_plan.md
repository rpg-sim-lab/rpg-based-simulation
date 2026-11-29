---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION
artifact_type: test_plan
tags: []
---

# Test plan (PERC-02b). Nothing is run in the plan phase.

- Unit, `perceived_neighbours`: radius pre-filter; sense gate (a body no sense reaches is absent however close); lodged subject -> []; gate error -> absent and ERROR logged; saliency top-k over perceived only; deterministic order; night lowers vision two levels unless night vision.
- Static P1: the allowlist test (plan section 4); a negative test proves it fails on a planted `get_neighbor_view` call in a decision function.
- P4 static + unit (plan section 5).
- Per moved group (plan section 2): a before/after unit on one site each: D3 (gate applied before saliency), D9-D11 (intent not read), D13 (a threat out of sense does not hold a lock), D21 (hold ends when the target leaves perception).
- Regression: the touched domains' existing tests (tests/unit/engine tactical/appraisal/hostility/legality, tests/unit/ai/goals, tests/unit/systems/strategic, tests/unit/observability run_ledger), `tests/architecture`, mypy, code-health gate, import contracts. A red existing test is reported, not edited.
- Own-job (designer-defined, after the plan is read): P1 and P4 counts on 3 gate worlds x s42, spied plus twin; wall time per tick base vs fix from the run's own timings, reported as a FLAG input. Host: only with rpg-planner's slot; no pytest during a measurement.
