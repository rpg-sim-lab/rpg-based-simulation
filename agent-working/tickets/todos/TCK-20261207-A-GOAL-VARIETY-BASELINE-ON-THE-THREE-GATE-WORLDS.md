---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261207-A-GOAL-VARIETY-BASELINE-ON-THE-THREE-GATE-WORLDS
phase: open
date: 2026-12-07
tags: []
---

# TCK-20261207-A-GOAL-VARIETY-BASELINE-ON-THE-THREE-GATE-WORLDS

## Title
A goal-variety baseline on the three gate worlds

## Status
OPEN

## Tier
hotfix

## Type
chore

## Priority
P1

## Request Summary
Split out of TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE (A2): its scope item 3 and its second acceptance criterion. A2's PR then closes the tool only, and its order (PR first, baseline after) stays honest. rpg-implementer-2 raised this.

The baseline is also the "before" measure for TCK-20261207-GUILD-QUESTS-ARE-STORED-WITH-A-KIND-NO-GOAL-CAN-MATCH-AND-NEVER-BECOME-CURRENT, so it runs on a main without that fix.

## Scope
- Fresh runs of the 3 gate worlds (urban_political, frontier_living_world, crowded_frontier; tests/simulation_quality/rpg_gate/config.yaml:9-11) at s42, 5000 ticks, on a pinned main sha that holds A2's merged cognition_metrics. Each run writes replay chunks and a canonical state, using the runner from A2's kit (d51a84b69, rebuilt on that sha if needed).
- Run tools/rpg_measure/cognition_metrics on each run.
- Post on #1045: run ids, main sha, S9 id, the class table and the created-vs-current table per world.
- Frozen archive tree, own S9, rpg-planner's HOST GO.
- Clean up own data/runs by id under S12, with the list filed first.
- At closure, also record A2's review: `python3 tools/agent-monitoring/record_review.py --ticket-id TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE --review-ref 1083#7485327845`. This rides here so #1083 is not re-pushed (lead, 2026-12-07).

## Out of Scope
- Any src or tool change.
- Targets or pass lines (B7, the owner's).

## Acceptance Criteria
- The baseline is recorded for 3 worlds, with run ids, the main sha and the S9 id, and posted on #1045.
- The kit is on an evidence branch, cited by sha.

## Related Tickets
TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE; TCK-20261207-GUILD-QUESTS-ARE-STORED-WITH-A-KIND-NO-GOAL-CAN-MATCH-AND-NEVER-BECOME-CURRENT

## Related Docs
tools/rpg_measure/README.md

## Related Stored Artifacts
A2 kit d51a84b69; /mnt/data2/rpg-measure/three-view-kit/

## Related Code Areas
tools/rpg_measure/cognition_metrics.py

## Assumptions / Open Questions
Lane B (rpg-implementer-2), right after A2's PR merges and before the guild-quest fix lands.

## Durable state, lifecycle and clocks
None: measurement only.

## Problem
A2's tool has numbers for one replay only. There is no per-world baseline to compare changes against.

## Approach
Run the 3 gate worlds on a pinned main and apply the tool to each.

## Revert Path
None needed: no code change.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
