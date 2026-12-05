---
status: active
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION
artifact_type: test_plan
tags: []
---

# Test plan: caravan-guard losses investigation

This is an investigation only: no behaviour changes, so no unit test is added or changed.
- **Evidence checks:** Step A's output is valid only when it is non-empty, has all 15 cell sections, and names its head and input.
- **Pre-registered readings** (G1, G2 and G3, plus the t3 line) are in plan.md, fixed before the run.
- **If a fix ticket follows** (C2, C3 or C4): it carries its own works/doesn't signal, which is guards alive at t60 and their HP curve, and a revert path.

## Outcome (written at close, 2026-12-05)
The text above was written for the investigation stage. The fix (F1-a, bandit_road hazard 0) then landed in this same ticket, so tests did change:
- **Changed tests:**
  - `tests/mechanic_scenarios/test_entity_death_authority_boundary.py`: CORPUS_SEED 44 → 45, from measured cells by rpg-designer's rule (owner #1045 7417469589).
  - `tests/integration/observability/test_a_dead_body_is_not_a_perceived_threat_through_the_real_kernel.py`: the escorts left the fixture first. Then the fixture was isolated (`KEPT = {27, *PINNED}`, owner #1045 7439011294 and 7440330873), checked first by the kit v6 isolate read (log sha256 25890a1a, PASS on main and branch). The assertions are unchanged.
- **Scope run:** chain v5 on 6add61362, plus chain v4's slow and extra_slow sets on the byte-identical src/data head. Results are in the ticket's Test Summary.
- **Works/doesn't signal:** escorts alive at t60 on bandit_road tiles. Escorts on overlap tiles stay a known limit (1.7).
