---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261212-A-WOUNDED-STARVING-BODY-WILL-NOT-EAT-WHAT-IT-CARRIES-WHILE-AN-IDLE-ENEMY-IS-IN-SIGHT
artifact_type: test_plan
date: 2026-12-12
tags: []
---

*Written during implementation, after the source edit and before any test run.*

# Test plan

Failing first, both eating paths: wounded body at 95 and 100, idle hostile in view -> eats.
Controls: just under `STARVING_LINE` -> no meal; hostile acting on it -> no meal; felt hit past the line, in reach -> no meal, out of reach -> eats.
Added after the fresh-eyes review: a near (3 tiles) idle hostile past the line -> eats; the same through `evaluate_entity_intent` for a body with no profile.
Not edited: `test_a_real_meal_is_counted_and_scores_in_survival` (the proof on #1107).

## Proof Plan
- level: unit, through the two eating steps and `evaluate_entity_intent`
- proof kind: failing-first tests with controls
- oracle source: owner decision #1093 7651230714; divergence 2.207 for when a hit acts
- expected effect: a starving wounded body eats with an idle hostile in view
- selected commands: the gate script's pytest steps (ticket Test Summary)
