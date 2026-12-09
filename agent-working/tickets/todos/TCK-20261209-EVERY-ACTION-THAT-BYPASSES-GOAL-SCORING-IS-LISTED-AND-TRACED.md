---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED
phase: open
date: 2026-12-09
tags: [cognition]
---

# TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED

## Title
Every action path that bypasses goal scoring is listed, and each reflex firing is traced with its reason (no behaviour change)

## Status
OPEN

## Tier
standard

## Type
chore

## Priority
P1

## Request Summary
Owner direction, 2026-12-09 (#1045 7548260204, exact words): "every action from any entity must come from a reasonable thinking center (basically their brain), so that we can balancing out things in the future, imagine a scenario where an entity have extreme dangerous place, they must flee first although they are very hungry".

Owner timing answer (#1045 7548291017): "Inventory now, rework in cognition". This ticket is the NOW part, in M1, with no behaviour change. The rework is TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA, in the cognition milestone.

The trigger, inspected by rpg-planner on origin/main dbc85699c: TacticalDecisionSystem.evaluate_entity_intent (src/engine/tactical.py) runs a fixed order before the goal path, the same for every kind:
- panic flee (about l.273);
- leash return (l.288-289);
- safety retreat (about l.313);
- avoid-what-can-eat-me (l.328-329);
- in_place_survival_update (l.331; src/engine/tactical_rest.py:142): rest in place (REST_MIN_SLEEP_DEBT 20.0, l.35), then eat carried food (EAT_CARRIED_MIN_HUNGER 40.0, l.91), then eat at a corpse (the same constant).
These are code constants, not data. The #1084 decision trace does not record these firings.

Filed by rpg-planner on 2026-12-09 at the owner's direction, relayed by lead-planner-u24. Not blocking S2a.

## Scope
1. **Inventory.** Every action path in src/ that sets an entity's movement, task or action without passing through goal scoring (src/ai/goals scorers to the strategic project). One row per path:
   - file:line and function;
   - the action;
   - its fixed position in the order (what runs before and after it);
   - its gate conditions and every constant it reads, with whether that constant is a code constant or data;
   - whether it is the same for every kind or differs per kind;
   - whether the decision trace records it today.
   Built from search_docs, graphify and grep. Each row is labelled inspected. At least: everything in evaluate_entity_intent before the goal path, tactical_rest, tactical_avoid, flight_weighs_free_swing sites, the leash return, the combat engage and retreat reflexes, and any system that writes a task directly (pipeline phases). It also covers the tactical paths for need arrival (what a body does on reaching a need's target) and for objective pursuit, wherever they choose an action outside scoring (lead addition 2026-12-09). The aim is the full list, not only the survival hook.
2. **Trace.** Each reflex firing writes a decision-trace record: the reflex id (a typed enum, not a free string), the inputs that gated it (for example hunger 62 ≥ 40), and the goal it pre-empted if known. It uses the existing trace path (src/observability/cognition/decision_trace_writer.py and/or the #1084 goal-choice trace; plan.md picks one and says why). The trace is observability only. It must not change any decision or the proof digest.
3. Tests:
   - one per reflex id: the scene fires it, and the trace records it with its reason;
   - a test that the trace is on/off-neutral: the same final state hash with tracing on and off.
4. The inventory table is stored with the ticket and linked from Bible 04 (a "reflex paths" limits section that cites this ticket). Parity ledger rows are added for the trace records.

## Out of Scope
- Changing any reflex, its order or its constants (the cognition rework).
- Moving constants to data (that is the rework too, unless plan.md finds a constant with no behaviour risk; even then it is listed, not moved).

## Acceptance Criteria
- The inventory covers every path that sets an action outside goal scoring. A grep or graphify check named in plan.md is re-run at close and shows no path missing from the table.
- Every listed reflex writes a typed trace record with its reason (tests).
- No behaviour change: the gate worlds' proof digests are equal before and after (an S9 equality run).
- The table is linked from Bible 04 and from the rework ticket.

## Related Tickets
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA (the rework, cognition milestone)
- TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1
- TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP (the #1084 trace)
- TCK-20261209-COGNITION-FIRST-A-VERDICT-PASS-ON-DORMANT-FLAGS-AND-DEAD-PATHS

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/guidelines/intentional_divergences.md (2.114, panic)

## Related Stored Artifacts
- none yet

## Related Code Areas
- src/engine/tactical.py, src/engine/tactical_rest.py, src/engine/tactical_avoid.py, src/observability/cognition/decision_trace_writer.py, src/observability/cognition/goal_choice_trace_writer.py, src/core/active_goal_choice_trace.py

## Assumptions / Open Questions
- Line numbers are from origin/main dbc85699c (inspected 2026-12-09). Re-check them at plan time; S2a may land first.
- Runs need an S9 and pushes an S10. A trace record added to a pinned fixture (for example the extractor characterization) is an owner ask.

## Durable state, lifecycle and clocks
None: trace records are observability output, not durable sim state.

## Problem
Some actions bypass the brain in a fixed order with code constants, are the same for every kind, and are invisible to the decision trace.

## Approach
List them, then trace them, with no behaviour change. The rework follows in cognition.

## Revert Path
Revert the trace commit. The inventory is a document.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
