---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261129-A-BODY-KILLED-EARLIER-IN-THE-ACTIONS-PASS-TAKES-NO-TURN
phase: open
date: 2026-11-29
tags: [combat, lifecycle]
---

# TCK-20261129-A-BODY-KILLED-EARLIER-IN-THE-ACTIONS-PASS-TAKES-NO-TURN

## Title
A body killed earlier in the actions pass takes no turn and records no rejection

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Filed by rpg-planner on 2026-11-29 from rpg-designer's Q2 ruling (drafts/rpg-designer-kill-final-within-tick-ruling.md, 18ce869c): "no turn for a dead body". SKIPPABLE. Queued after the movement fix.
- Today (after #1025, inspected): src/engine/pipeline_phases/actions.py:238 guards on the tick-start snapshot, so a body killed by a lower-id actor still gets its turn and is rejected TARGET_INVALID.
- The outcome is correct since 2.230, but the rejection is counted, and that pollutes the rejection and dispatch-failure measures (the K2 family).

## Scope
1. Skip the actor before legality when it's dead in the sliding state (working_entities), and don't record a rejection.
2. Optionally, add a separate skipped_dead_this_tick counter, typed and visible, not a reason string.
3. Tests: no rejection event or count for a body killed earlier in the pass, the kill still lands, and a living actor's rejection is still recorded.
4. Bible ch02 and parity next to 2.230.

## Out of Scope
- Turn order.
- Other phases (the movement ticket's Q1 list).

## Acceptance Criteria
- The tests above. The S10 states that rejection counts move and by how much, on one gate cell or the characterization fixture. A pin move is an owner ask.

## Related Code Areas
- src/engine/pipeline_phases/actions.py (:236-:290)

## Assumptions / Open Questions
- Whether the skipped counter is wanted. The designer says it's optional.

## Related Tickets
- TCK-20261129-A-BODY-KILLED-IN-THE-ACTIONS-PHASE-STILL-MOVES-AND-IS-KILLED-AGAIN (the movement fix, owner X1 #715 7256876041)
- TCK-20261129-A-KILL-IS-LOST-WHEN-THE-VICTIM-ALSO-ACTS-IN-THE-SAME-TICK (#1025, divergence 2.230)
- overlap scan: search_docs and graphify on the same-tick kill family (see the movement ticket). Nothing open covers it.

## Related Docs
- docs/mechanics/02_combat_laws.md (A Kill Is Final Within The Tick), docs/guidelines/intentional_divergences.md 2.230
- .claude/handover/drafts/rpg-designer-kill-final-within-tick-ruling.md (sha 18ce869c)

## Related Stored Artifacts
- /mnt/data2/rpg-measure/perc02b_merge2/probe_xp*.py, probe_c.py (lane A, executed)

## Durable state, lifecycle and clocks
- To be stated at plan time.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
