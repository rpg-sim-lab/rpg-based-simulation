---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-A-DEFENDER-THAT-IS-WINNING-DROPS-THE-FIGHT-WHEN-ITS-REPORT-RUNS-OUT
phase: open
date: 2026-12-24
tags: [combat, cognition]
---

# TCK-20261224-A-DEFENDER-THAT-IS-WINNING-DROPS-THE-FIGHT-WHEN-ITS-REPORT-RUNS-OUT

## Title
A guard that is winning drops the fight 300 ticks after the last known bite on its side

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
files 3; src 0-50; layers 1

## Request Summary
Filed with TCK-20261224-A-GUARD-THAT-CAN-WIN-REACHES-THE-ATTACKER-AND-WALKS-AWAY-WITHOUT-STRIKING, for slice 2 of the scored brain (rpg-planner takes it into that plan). Read in the code, not measured.

A body fights a wild creature for its own side while it holds a report of the attack. The report ends 300 ticks after the last attack on that side which the body saw or heard. The body's own blows do not refresh it, so the reason ends in the middle of a fight that the body is winning.

## Scope
1. QUESTION FOR THE OWNER before any code: may a hit between the two keep the reason alive? This is the proposal. It changes what his 300 ticks count from: "at most 300 ticks after its last known strike" (#1093 8030563932).
2. A possible gap, named separately: a bite that the defender takes itself does not count, although the defender belongs to its own side. The victim of an attack gets no report about it. Not checked beyond the code.

## Out of Scope
- The length of the memory (300 ticks).
- Weighing a fight against leaving (slice 2 itself).

## Acceptance Criteria
- The owner's answer is recorded here before code starts.
- If the answer is yes: a real-kernel scenario where the fight lasts longer than the memory and the defender keeps its target, with at least two kinds; control: with no hit between the two, the reason still ends on time.
- The limit line in chapter 04 section 14 that cites this ticket is removed by the same change.

## Related Tickets
- TCK-20261224-A-GUARD-THAT-CAN-WIN-REACHES-THE-ATTACKER-AND-WALKS-AWAY-WITHOUT-STRIKING
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA

## Related Docs
- docs/mechanics/04_strategic_cognition.md (section 14)
- docs/world_rules/capability-progression/conflict-combat.md (CONFLICT-03)

## Related Stored Artifacts
None.

## Related Code Areas
- src/engine/danger_reports.py
- src/engine/side_defence.py

## Assumptions / Open Questions
- How often a fight lasts this long is not known.
- After the reason ends, the pair keeps permission from recent hits, so a body may still strike back while it is being hit.

## Durable state, lifecycle and clocks
None new expected: `DangerReport.last_tick` already dates the news.

## Problem
`src/engine/danger_reports.py:175` ends a report by the age of its last attack on the victim. `src/engine/danger_reports.py:126` onward writes news only from attacks on other bodies, so neither the defender's blows nor its wounds count.

## Approach
To be planned after the owner's answer.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary

## Ruling 2026-12-25
Each hit in the fight counts as the last known strike, so a defender still landing hits fights on past 300 ticks. This changes what the 300 ticks of #1093 8030563932 count from. (Owner, #1093 8067514804.)
Built in TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK, which holds rpg-designer's wording and the tests; this ticket closes with it.
