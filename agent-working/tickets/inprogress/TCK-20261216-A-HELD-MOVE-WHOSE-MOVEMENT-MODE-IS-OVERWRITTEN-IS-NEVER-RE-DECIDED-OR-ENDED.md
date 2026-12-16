---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261216-A-HELD-MOVE-WHOSE-MOVEMENT-MODE-IS-OVERWRITTEN-IS-NEVER-RE-DECIDED-OR-ENDED
phase: open
date: 2026-12-16
tags: [combat]
---

# TCK-20261216-A-HELD-MOVE-WHOSE-MOVEMENT-MODE-IS-OVERWRITTEN-IS-NEVER-RE-DECIDED-OR-ENDED

## Title
A held move whose movement mode is overwritten is never re-decided or ended

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P1

Milestone 1 hard item (owner decision #1093 7778639658).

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

## Related Docs
- docs/guidelines/intentional_divergences.md (2.70, 2.89)
- docs/mechanics/02_combat_laws.md (section 7)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261216-TRACE-THE-SIX-LARGEST-CORE-PILLAR-DROPS-IN-THE-BAND-REDS/investigation.md

## Related Code Areas
- src/engine/candidate_selector.py, src/engine/scheduler.py

## Assumptions / Open Questions
- Effect on any score: not measured.

## Durable state, lifecycle and clocks
The held task and `navigation.movement_mode` are separate durable fields on the body; the defect is that one can change without the other. To be detailed by the trace.

## Implementation Notes
Writer trace in the investigation artifact (code reading; the two observed writers are inferred by elimination). Plan approved; rule in the apply path (divergence 2.272, COMB-369).
q69: import boundary red (fixed by item 4); crowded_frontier body 12 held a `SEEK_COVER` move on a dead threat on both arms (q71 probe: created tick 238 by `tactical.py`, never overwritten, ends at 1148 on the need wake). Fix A (divergence 2.273, COMB-370) covers it.

## Test Summary

## Files Changed

## Completion Summary
