---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS
phase: inprogress
date: 2026-12-14
tags: []
---

# TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS

## Title
A SimQ pillar stops flipping between a score and no score on two versus three events (rethink the min_events=3 no-data line)

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 4; src 0-60; layers 1

## Request Summary
Owner ruling #1093 7690021739 (2026-12-14): file now, work it only after the combat-disappearance ticket and the FACTION dead-rules fix land.
The FACTION trace (lane A; /mnt/data2/rpg-measure/faction-trace/held_trace.out 5f28dc01, script 6d5cca7c) found that all 24 held score/no-score flips after #1123 are a pillar's record count crossing min_events=3 (src/simulation_quality quality_report.py:141). Several cells score in only some of 9 offsets (FACTION urban_political s42_1000t 3/9, COMBAT sandbox_world + unit_faction_tension s42_1000t 3/9, COGNITION urban s42_1000t 6/9 and s123_1000t 2/9, generated s42_1000t 2/9), so whatever anchor is chosen flips between runs.

- Owner ruling #1093 7691408432 (amends 7690021739): all 103 held SimQ rows (81 FACTION + 22 score/no-score flips) stay at their committed anchors until this ticket AND TCK-20261214-SIMQ-RUNTIME-SEED-OFFSETS-GIVE-FEWER-DISTINCT-TRAJECTORIES-THAN-OFFSETS land; then ONE re-anchor of those keys. This ticket's result must say how the held cells are to be scored in that re-anchor.

## Scope
1. Measure how often each pillar sits at 1-4 records across the 81 anchor keys (kept outputs first).
2. Propose a no-data rule that does not flip on one event: for example, a lower-confidence grade for few records, a per-pillar minimum, or pooling offsets. Owner picks among options with their effect on the gate.
3. Implement the chosen rule with tests at the boundary, then re-anchor the affected keys once.

## Out of Scope
- The combat-disappearance and FACTION dead-rules tickets, which come first.
- Re-scoring pillars for any other reason.

## Acceptance Criteria
- A measured table of pillar record counts near the line.
- An owner ruling on the new rule (via the lead), cited.
- Boundary tests (2, 3 and 4 records) and a re-anchor of the affected keys; the PR names its SimQ coverage.

## Related Tickets
- TCK-20261214-THE-FACTION-PILLAR-GIVES-NO-SCORE-IN-URBAN-POLITICAL-AFTER-THE-DAY-NIGHT-CHANGE
- TCK-20261214-COMBAT-VANISHES-FROM-SANDBOX-AND-FACTION-TENSION-WORLDS-AFTER-THE-DAY-NIGHT-CHANGE
- TCK-20261214-SIMQ-ANCHORS-ARE-RE-MEASURED-AFTER-THE-DAY-NIGHT-CHANGE-AND-THE-NO-SCORE-FLIPS-STAY-HELD (#1125)

## Related Docs
- docs/simulation_quality/

## Related Stored Artifacts
- /mnt/data2/rpg-measure/faction-trace/held_trace.out

## Related Code Areas
- src/simulation_quality/

## Assumptions / Open Questions
- The rule choice is a design call for the owner.
- Offsets are fewer real samples than they look (combat-vanishes trace, lane B, analyse_offsets.out a8aa117b): in sandbox_world and unit_faction_tension s42_1000t, end-state hashes differ for every offset, but body movement and combat are identical across offsets up to t600, and identical throughout for groups of offsets (before {1},{2,3,5,6},{4},{7}; after {1},{2,3,4,5,6},{7}). A "scored in N of 9 offsets" count there rests on 3-4 trajectories. Measure distinct trajectories per key in step 1 and weigh them in the rule.

## Durable state, lifecycle and clocks
N/A (a scoring rule over run outputs; nothing persists in the world).

## Problem
One event more or less turns a pillar's grade into "no score", so anchors on low-activity cells are unstable.

## Approach
Measure first, then offer rule options to the owner, then implement and re-anchor once.

## Revert Path
One commit restores min_events=3 and the old anchors.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
