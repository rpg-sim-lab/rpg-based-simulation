---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-A-DANGER-REPORT-ANSWER-IS-LOST-WHEN-THE-LIST-IS-FULL-AND-READS-AN-UNSEEN-VICTIM-LIVE
phase: done
date: 2026-12-24
tags: [cognition]
---

# TCK-20261224-A-DANGER-REPORT-ANSWER-IS-LOST-WHEN-THE-LIST-IS-FULL-AND-READS-AN-UNSEEN-VICTIM-LIVE

## Title
A danger report being answered can be dropped when the list is full, and the answer follows a victim the body cannot see

## Status
DONE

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
- `agent-working/stored_artifacts/TCK-20261224-A-DANGER-REPORT-ANSWER-IS-LOST-WHEN-THE-LIST-IS-FULL-AND-READS-AN-UNSEEN-VICTIM-LIVE/` (plan, investigation, test plan)

## Related Code Areas
- src/engine/danger_reports.py, src/core/danger_report_objective.py, src/core/update_models/combat.py

## Assumptions / Open Questions
- Starts after #1284 merges; before or with step B.
- Point 3's cause is that merging two hits keeps the last hit's attackers only. Check who else reads that set before changing it.

## Durable state, lifecycle and clocks
The existing DangerReport record; no new field expected.

## Problem
A body answering the first of several cries lost that answer as soon as its report list overflowed, because the oldest report was dropped and the oldest is usually the one it is answering. When two bodies struck one victim in a tick, the earlier one received a report of its own attack. On main f62bfd528: the eviction at `src/engine/danger_reports.py:210`, the attackers at `src/engine/danger_reports.py:112`.

## Approach
The one writer of the reports never evicts the report whose place the body is walking to as its answer. It reads every blow of the tick, not only the last hit, to know who struck; a witness still looks for the last hit's attacker first. The relation to the victim is asked at the place the report remembers instead of the victim's live place: a read fix with no change in outcome, since that relation never depends on distance today (289 faction pairs checked).

## Revert Path
Revert the commit.

## Implementation Notes
- Point 4 found no difference between the two executors, so it is coverage only. The test can fail: blanking the worker's list of known attackers of an ally turns the daylight case red.
- That test does not cover the drop of held work for an answer: making that a no-op in the worker breaks neither case, because the staged bodies hold no such work.
- The acceptance criterion "each failing on the code before the fix" holds for points 1 to 3. The planner ruled point 4 coverage only, shown to fail by a planted fault.
- Point 2 uses the remembered place always, also when the victim is in sight: the relation does not depend on distance, so both give the same answer.
- The report is protected while the body walks to it. Once the body sees the attacker the project turns to the attacker, and the report can go: a Limits line.
- When the list has room for one report and that one is being answered, a new report is itself the one evicted; it is counted.
- Gone victims and the tick an answer is first chosen are Limits lines in chapter 04 section 14.
- No second species declares a `defend_weight`, so the scenario uses two human archetypes that both really answer.
- For the milestone pass: divergence 2.288 and the parity rows of town defence step A describe the report list. Neither file is edited here.

## Test Summary
- New and changed tests on the code before the fix: 6 red (points 1, 2, 3 and the kernel scene for both archetypes); the controls, the attacker-order test and the executor test pass on both.
- Kernel scene, default flags, seed 42, night: seven people cry out, the list holds four. Before, the guard and the guild hero lose the first report one tick after taking up its answer, and the answer the tick after; now both hold it to the end of the run. With three cries nothing is evicted and the answer is the same.
- Engine, scenario, movement, observability, cognition, ai and tactical tests: 4810 passed, 3 failed under host memory load and pass alone (21 of 21 in those files).
- Architecture tests and the changed unit file on the final code: 450 passed; types and code health clean.
- Independent review: approved with notes; all addressed or stated above.

## Files Changed
- src/engine/danger_reports.py
- tests/unit/engine/test_danger_reports.py
- tests/mechanic_scenarios/test_an_answered_cry_is_kept_when_the_report_list_is_full.py
- docs/mechanics/04_strategic_cognition.md

## Completion Summary
A body that walks to the first of several cries keeps that answer when its report list overflows, nobody who struck a victim gets a report of that attack, and the relation to the victim no longer reads where the victim is now. The two executors agree with reports held.
