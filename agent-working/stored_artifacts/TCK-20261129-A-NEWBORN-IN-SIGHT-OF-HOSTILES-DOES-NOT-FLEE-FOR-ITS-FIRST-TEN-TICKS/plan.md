---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261129-A-NEWBORN-IN-SIGHT-OF-HOSTILES-DOES-NOT-FLEE-FOR-ITS-FIRST-TEN-TICKS
artifact_type: plan
tags: []
---

# Plan: a born body makes its first decision on the first tick it exists (R2 only)

Source: designer ruling drafts/rpg-designer-newborn-flee-ruling.md (sha256 7b668cf8, checked). Branch rpg-newborn-woken-at-first-tick off main 6cfa69591, worktree /mnt/data2/rpg-wt/newborn-flee.

## Cause (ruling, inspected)
No ten-tick exception exists. `DeterministicScheduler._throttled` (src/engine/scheduler.py) lets an idle body decide only when (tick + id) % 10 == 0, so a newborn waits 0..9 ticks for its first decision. AGENCY-07 stays (R1): no flee on sight, no life-stage, species or person test.

## Change (src/engine/scheduler.py only)
1. New static `_is_first_decision_of_a_born_body(ent, state, work_kind)`: True when `state.tick == ent.lifecycle.birth_tick + 1`, `ent.lifecycle.parent_a_entity_id is not None`, and the body holds no action (not an ENTITY_ACT or ENTITY_MOVE with a payload, same exemption as `_is_woken`: an action holder is not interrupted). World-generated bodies have birth_tick 0 and no parents, so they are never matched (tick 1 does not wake the world start).
2. In `_critical_item`: `woken = ... or self._is_first_decision_of_a_born_body(...)`. A woken body skips `_throttled`; readiness is not asked for a brain item. Nothing else changes: the decision then runs unchanged. It changes WHEN, not WHAT. No tuning constant, stateless, reads two typed lifecycle fields that exist.
3. Cost: one extra brain call per birth.

## Docs and records
- docs/mechanics/04_strategic_cognition.md: the law "A body born into the world makes its first decision on the first tick it exists; from then on it decides on its cadence." plus one limits line: risen, raid and spawned bodies have the same wait (no typed birth tick on the body); SKIPPABLE ticket filed for it (I draft it; the planner files).
- docs/guidelines/intentional_divergences.md: next free number after 2.250 (re-check at write time), Bug Fix, with Verification.
- docs/parity_ledger/strategic_cognition.yaml: one new row after the current last STRAT id (re-check across the ledger).
- docs/engine: the scheduler contract line if docs_search names one at close.

## Tests (unrun until the planner gives the slot)
Ruling tests 1 to 5 plus the mutant (see test_plan.md). New file tests/unit/engine/test_born_body_decides_on_its_first_tick.py (scheduler unit, 1 and 2) and a kernel file for 3 and 4; test 5 is a read of newborn 40's first decision tick in the existing controlled-natural-path scenario (no edit to that test; its survival leg and hostile-free SETUP stay).

## Not in this ticket
R3 (held safety retreat makes no distance) is split: TCK-20261130-A-HELD-SAFETY-RETREAT-MAKES-NO-DISTANCE-UNDER-HITS. The wider wake for a perceived threat stays in TCK-20261020-A-PURSUING-HOSTILE-WAKES-ITS-TARGET. The #1020 SETUP is not relaxed.

## Expected red and STOP rules
Any pinned kernel hash of a world with births moves; repin only after a stated per-world reason and as an owner ask. A hash change in a world with NO births is a STOP. S10: tests/unit, integration, architecture, mechanic_scenarios, plus mypy and health.

## First executed step (needs the slot)
On main after 3b: newborn 40's present_threat_terms on its first state. Read script written before the slot, not run. If the terms are empty, staying is the law and test 3 needs a scenario with a term.
