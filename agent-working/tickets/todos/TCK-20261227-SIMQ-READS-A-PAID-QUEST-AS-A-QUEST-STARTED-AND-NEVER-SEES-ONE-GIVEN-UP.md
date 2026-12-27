---
status: active
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261227-SIMQ-READS-A-PAID-QUEST-AS-A-QUEST-STARTED-AND-NEVER-SEES-ONE-GIVEN-UP
phase: open
date: 2026-12-27
tags: []
---

# TCK-20261227-SIMQ-READS-A-PAID-QUEST-AS-A-QUEST-STARTED-AND-NEVER-SEES-ONE-GIVEN-UP

## Title
SimQ reads a paid quest as a quest started, and never sees one given up

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 7; src S; layers 2

## Request Summary
Owner decision #1093 8110827018: SimQ must be able to follow the new logic. Found by rpg-implementer while writing the SimQ line of #1443 (bodies pursue the quests they hold). All read in the code, nothing run.

1. `quality_hub._translate_quest_event` turns every quest status other than `completed` and `failed` into `quest_started`. So a quest waiting for its reward, and one that is paid, each count as a quest start and lift the NARRATIVE score (confirmed by rpg-planner on main c9100ff92).
2. Nothing emits the status `failed`, so `quest_failed` never scores. A quest given up or expired changes no quest status and writes no quest event; `commitment_abandoned` may fire, and the agency scorer gives it nothing.
3. If a quest is completed and paid on the same tick, `quest_completed` may never be seen. Not checked.
4. With #1443: a held quest chosen as the goal writes no quest event. A hero short of coin that works before it joins a guild shows only in the goal-choice trace, which is off by default.

## Scope
1. One typed event per change of a quest's life: offered, taken, pursued (chosen as the goal for the first time), completed, paid, given up or expired with its reason. SimQ reads each as what it is; an unknown status is refused or counted as unknown, never as a start.
2. A quest completed and paid on one tick gives both events.
3. Quests taken and guilds joined, by the coin the body held (short of its reserve or not), as a count in the run output.
4. The change of the NARRATIVE score is stated, and re-pins go in the same PR (planner decision).

## Out of Scope
- The counts of quests created, taken and finished in the daily batch: TCK-20261225-THE-DAILY-BATCH-COUNTS-QUESTS-CREATED-TAKEN-AND-FINISHED.
- Weights beyond what the corrected events need. A new pillar.
- The coin reserve on its own (not worth measuring alone).

## Acceptance Criteria
- A quest that is taken, completed and paid gives one start, one completion and one payment; control: a quest that is given up gives one start and one end with its reason, and no completion.
- No status falls through to `quest_started`.
- Each new event has a weight row, or is report-only on purpose, and an event-ledger entry.

## Related Tickets
- TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD (#1443)
- TCK-20261225-THE-DAILY-BATCH-COUNTS-QUESTS-CREATED-TAKEN-AND-FINISHED
- TCK-20261224-A-PILLARS-SCORE-HANGS-ON-THE-TICK-OF-ITS-LAST-EVENT-AND-SOLO-IS-LABELLED-COOPERATION

## Related Docs
- docs/simulation_quality/, docs/event_ledger/

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/simulation_quality/quality_hub.py, src/simulation_quality/scorers/narrative.py, src/simulation_quality/scorers/agency.py
- src/observability/shapers/narrative.py, src/observability/extraction/quests.py

## Assumptions / Open Questions
- WAITS (owner decision #1093 8110926466): no SimQ building now; SimQ is rebalanced once, first looked at after the cognition and actions work.
- After #1443. Until this is done, a rise of NARRATIVE after #1443 may be paid quests read as starts.

## Durable state, lifecycle and clocks
No new engine state is expected; the events are read from the quest records.

## Problem
A paid quest scores as a new one, and a quest given up is not seen at all.

## Approach
To be planned.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
