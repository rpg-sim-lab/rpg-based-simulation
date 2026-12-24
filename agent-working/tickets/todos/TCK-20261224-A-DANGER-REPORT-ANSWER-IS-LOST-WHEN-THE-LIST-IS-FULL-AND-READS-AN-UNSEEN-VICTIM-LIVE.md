---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-A-DANGER-REPORT-ANSWER-IS-LOST-WHEN-THE-LIST-IS-FULL-AND-READS-AN-UNSEEN-VICTIM-LIVE
phase: open
date: 2026-12-24
tags: [cognition]
---

# TCK-20261224-A-DANGER-REPORT-ANSWER-IS-LOST-WHEN-THE-LIST-IS-FULL-AND-READS-AN-UNSEEN-VICTIM-LIVE

## Title
A danger report being answered can be dropped when the list is full, and the answer follows a victim the body cannot see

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
files 5; src under 60 lines; layers 2

## Request Summary
Notes 1, 2, 3 and 5 of the independent review of #1284 (town defence step A), 2026-12-24. Read in the source at a97c2c8ff, not run.

## Scope
1. Eviction never drops the report the body's current project answers; another report goes instead.
2. The answer reads the victim's place as the report remembers it, unless the body perceives the victim now. The same for a victim or attacker that is gone: the body learns it by coming to look or by the report's own expiry.
3. When several bodies hit one victim in the same tick, none of them receives the report.
4. A test runs the concurrent executor with reports present and gets the same state as the sequential one.
5. A Limits line in chapter 04 for whatever is not fixed.

## Out of Scope
Fighting back beside the attacker (step B), fleeing on a cry, new tuning values.

## Acceptance Criteria
- One test per point 1 to 4, each failing on the code before the fix.
- One real-kernel scenario with default flags and a control: a guard answering the first of several cries still holds that answer when the list overflows.

## Related Tickets
- TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT (step A)
- TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None; the review is on #1284.

## Related Code Areas
- src/engine/danger_reports.py, src/core/danger_report_objective.py, src/core/update_models/combat.py

## Assumptions / Open Questions
- Starts after #1284 merges; before or with step B.
- Point 3's cause is that merging two hits keeps the last hit's attackers only. Check who else reads that set before changing it.

## Durable state, lifecycle and clocks
The existing DangerReport record; no new field expected.

## Problem
In a large fight a defender can drop its answer and restart it, and it can track a victim it neither sees nor hears.

## Approach
Small changes in the one writer and its scoring reads.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
