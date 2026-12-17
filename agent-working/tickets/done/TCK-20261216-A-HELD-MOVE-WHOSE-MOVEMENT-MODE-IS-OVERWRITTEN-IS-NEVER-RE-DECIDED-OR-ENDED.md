---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261216-A-HELD-MOVE-WHOSE-MOVEMENT-MODE-IS-OVERWRITTEN-IS-NEVER-RE-DECIDED-OR-ENDED
phase: done
date: 2026-12-16
tags: [combat]
---

# TCK-20261216-A-HELD-MOVE-WHOSE-MOVEMENT-MODE-IS-OVERWRITTEN-IS-NEVER-RE-DECIDED-OR-ENDED

## Title
A held move whose movement mode is overwritten is never re-decided or ended

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

Milestone 1 hard item (owner decision #1093 7778639658).

## Route
R3

## Estimate
Planned: files about 8; src 3; layers 2. Actual: 4 src, 2 test, 4 doc files; the second rule (a named entity that is gone) and the move of the predicate to core came from q69 and q71.

## Request Summary
A body holding ENTITY_MOVE toward a target can have its movement_mode changed (PURSUE to WANDER or REGROUP) while the task stays. `MovementCandidateSelector.tracked_move_kind` then returns None, so the cadence wake for held pursuits does not fire and the dead-target completion does not run.

Observed in q68 snapshots (executed):
- hero_guild_routing s42 500t, head, body 10: mode WANDER by t101, target 21 dies at t108, body keeps the move on 21 to t499 (392 ticks). Wakes for body 10: t90 and t100 only.
- crowded_frontier s456 200t, merge of #1133, body 16: mode REGROUP at t116, target 20 dies at t128, 72 ticks on a dead target to the end of the run.
- urban_political s456 500t, anchor behaviour, body 17: 375 ticks of ENTITY_MOVE with a target in WANDER or REGROUP.

The mechanism is older than #1133 and #1139 (inferred: those arms have no cadence wake and still show it). The hero_guild instance is triggered by a #1139 cadence wake (see the trace).

## Scope
1. Trace which writer overwrites the movement mode of a held tracking move (code reading first; a probe run only with rpg-planner's slot).
2. No fix until rpg-planner has read the trace.
3. Fix (rpg-planner ruling and plan OK, 2026-12-16): the apply-path rule of the plan artifact, and a held move owns the direction against both town fallbacks (Q1 b).
4. (rpg-planner ruling after q71, fix A) a held move that names an entity ends when that entity is dead, inactive or gone, whatever its mode or reason; `holds_move` lives in `src/core/movement_modes.py` so `systems` does not import `engine` (q69 boundary red). Ending untracked holds on arrival is not in scope.

## Out of Scope
- A same-mode write over a held move (stated limit; the kit counts it).
- The SimQ pillar divisor.

## Acceptance Criteria
- Each writer that can change movement_mode while a tracking move is held is named, with file and line and an evidence label.
- The writer behind the three observed cases is named, or stated as untraced.

## Related Tickets
- TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN (#1139; its wake does not cover this)
- TCK-20261216-TRACE-THE-SIX-LARGEST-CORE-PILLAR-DROPS-IN-THE-BAND-REDS
- TCK-20261217-A-HELD-MOVE-WITH-NO-TARGET-AND-NO-ARRIVAL-RULE-NEVER-ENDS (the limit left open)

## Related Docs
- docs/guidelines/intentional_divergences.md (2.70, 2.89)
- docs/mechanics/02_combat_laws.md (section 7)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261216-A-HELD-MOVE-WHOSE-MOVEMENT-MODE-IS-OVERWRITTEN-IS-NEVER-RE-DECIDED-OR-ENDED/ (investigation, plan, test_plan)
- agent-working/stored_artifacts/TCK-20261216-TRACE-THE-SIX-LARGEST-CORE-PILLAR-DROPS-IN-THE-BAND-REDS/investigation.md

## Related Code Areas
- src/engine/candidate_selector.py, src/engine/scheduler.py

## Assumptions / Open Questions
- Limit (fresh-eyes review of #1151): `end_overwritten_move` (src/engine/candidate_selector.py) counts a task with `payload_set={}` and `work_kind_set=None` as deciding a task, while `TaskUpdate.is_noop` calls it a no-op. No writer produces that shape today.
- Limit (same review): `redirection.py:131-147` holds a third town-regroup fallback that is not wired (tests/unit/engine/test_propose_target_single_path.py:222). It must call `holds_move` if it is ever wired.
- Effect on any score: not measured.

## Durable state, lifecycle and clocks
The held task and `navigation.movement_mode` are separate durable fields on the body; the defect is that one can change without the other. To be detailed by the trace.

## Problem
A held move was never re-decided or ended when another writer replaced its movement mode, and an untracked move that named an entity kept going after that entity died (crowded_frontier s42: 846 ticks on a dead threat). Where it was: `tracked_move_kind` / `tracked_move_complete` in src/engine/candidate_selector.py:276 and the town fallbacks in src/systems/strategic_systems/intelligence.py, on fdc2e0de3.

## Approach
End the held move in the apply path when its mode is replaced; end any held move whose named entity is dead, inactive or gone; keep the town fallbacks quiet while a move is held.

## Revert Path
Revert the squash commit: it removes `end_overwritten_move` and its one caller in apply.py, restores the order of the dead-target test, moves `holds_move` out of src/core/movement_modes.py with its two call sites, and removes divergences 2.272 and 2.273 with COMB-369 and COMB-370. No durable field or saved format changes.

## Implementation Notes
Writer trace in the investigation artifact (code reading; the two observed writers are inferred by elimination). Plan approved; rule in the apply path (divergence 2.272, COMB-369).
q69: import boundary red (fixed by item 4); crowded_frontier body 12 held a `SEEK_COVER` move on a dead threat on both arms (q71 probe: created tick 238 by `tactical.py`, never overwritten, ends at 1148 on the need wake). Fix A (divergence 2.273, COMB-370) covers it.

## Test Summary
- q72 (head 6cec8cf6e, base fdc2e0de3): arch, unit/engine, unit/combat, mechanic_scenarios, integration (slow included, 63), tools remainder complete; contracts 17/0; mypy 0 new; one head-only red (the guard-move dispatcher expectation, reversed afterwards).
- Stuck body-ticks, base to head: crowded 847 to 13, frontier 899 to 14, urban 3 to 3. Twins deterministic. Hunger P1 PASS x3.
- After the last commit, locally: the two touched files 48 passed; tests/unit/core 442 passed; tests/unit/observability 1393 passed, 3 failed only in the full run (pass alone on head and base).

## Files Changed
- src/engine/candidate_selector.py, src/engine/apply.py, src/core/movement_modes.py, src/systems/strategic_systems/intelligence.py
- tests/unit/engine/test_held_move_mode_overwrite.py (new), tests/unit/engine/test_pursuit_completion.py
- docs/engine/kernel.md, docs/engine/contracts/tactical_contract.md, docs/guidelines/intentional_divergences.md (2.272, 2.273), docs/parity_ledger/combat_movement.yaml (COMB-369, COMB-370)

## Completion Summary
A held move is ended when its movement mode is replaced, or when the entity it names is dead, inactive or gone. Not covered: a held move with no target_id and no arrival rule (TCK-20261217-A-HELD-MOVE-WITH-NO-TARGET-AND-NO-ARRIVAL-RULE-NEVER-ENDS). The holding body-ticks rose in crowded_frontier; only 61 were suppressed town walks, the rest is attributed to trajectory drift (inferred).
