---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261123-AN-EXHAUSTED-BODY-WITH-NO-BED-SLEEPS-ONLY-BY-COLLAPSE
phase: done
date: 2026-11-23
tags: []
---

# TCK-20261123-AN-EXHAUSTED-BODY-WITH-NO-BED-SLEEPS-ONLY-BY-COLLAPSE

## Title
An exhausted body with no bed way never chooses to sleep; it sleeps only by collapsing

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Found by rpg-designer's h3 trace read (freemeal_pre/trace_h3_designer_read/READ.md, kit v7, 13844fee8 urban_political s42; executed reads):
- Human 3's fatigue ranks first in utility from t17798 to t18658, at 130-190, but never wins. It has no target and no affordable bed.
- The body sleeps only by the tactical collapse at fatigue 100: 421 ticks, 18638-19058. That collapse made up most of #995's 619-tick P2 over-line.

## Scope
1. Read why the fatigue goal has no target without a bed way. Candidates: the goal's target rule, the bed admission, or whether sleeping in place exists as a typed way.
2. rpg-designer rules a fix, kind-neutral and from properties. For example: a typed way to rest where the body stands, with its own risk. Mechanic-scenario tests plus a failing control.
3. Measure the effect on the collapse count and the over-line time against the base.

## Out of Scope
- The maintenance slot contest (T1: TCK-20261123-A-SECOND-WORKER-STARTS-A-MAINTENANCE-SHIFT-ANOTHER-ALREADY-HOLDS-AND-LOSES-IT-UNPAID).
- Bed prices.

## Acceptance Criteria
1. The cause is named (inspected or executed).
2. The fix and its tests land. A tired body with no bed way rests by choice before the collapse line, or the designer records why it must not.
3. The measured collapses and over-line time are reported.

## Related Tickets
- TCK-20261123-A-SECOND-WORKER-STARTS-A-MAINTENANCE-SHIFT-ANOTHER-ALREADY-HOLDS-AND-LOSES-IT-UNPAID; #995
- TCK-20261103-A-CREATURE-WITH-BOTH-NEEDS-PRESSING-NEITHER-SLEEPS-NOR-FEEDS-ENOUGH (OPEN; the same collapse-instead-of-sleep shape, seen in a wild creature: check for one cause before scoping; merge if it is the same)
- TCK-20261030-SLEEP-WINS-OVER-STARVING-HUNGER-WHEN-NO-BED (OPEN; the opposite arbitration, sleep holding over hunger with no bed: the fix must not reopen it)

## Related Docs
- docs/world_rules/life-body/survival-needs.md; docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/freemeal_pre/trace_h3_designer_read/

- agent-working/stored_artifacts/TCK-20261123-AN-EXHAUSTED-BODY-WITH-NO-BED-SLEEPS-ONLY-BY-COLLAPSE/

## Related Code Areas
- src/ai/goals/ (the fatigue goal); the tactical collapse sleep; the bed admission

## Assumptions / Open Questions
- Order: in the same landing as TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE, never alone: with today's +30 night bias, food never beats sleep at night from debt 80, so this fix alone would widen TCK-20261030 (rpg-designer's sheet, section 8; rpg-planner, 2026-12-12; was: the backlog, after T1). Fix shape: sleep proposed at the body's own tile under a constant target id, with today's recovery. Raised from P2 to P1 for that reason.

## Durable state, lifecycle and clocks
No new persisted state type: the sleep record is an existing project and objective; `rest_here` is a new objective target string (`REST_HERE_TARGET_ID`), re-pointed to a bed once one is open. Clocks: a new sleep starts from a debt of 20 and ends below 5.

## Implementation Notes
- 2026-12-12, cause (rpg-designer; rpg-planner read the same lines on origin/main eb424007a): `SleepScorer` (src/ai/goals/scorers.py) returns no target when no payable bed is in reach, and the goal competition (src/systems/strategic_systems/intelligence.py) skips every candidate with neither a target id nor a position. So no fatigue project is made, and `rest_in_place_update` (src/engine/tactical_rest.py) needs one. Bible 04 and SURV-06 say such a body rests where it stands, so this is a code defect. Trace at da38ebb3 (frontier_living_world s42, 2000 ticks, read by rpg-designer): a sleep goal with no target ranked first 513 times in 3175 choices, on 29 bodies, and won 0 times; all 78 sleep wins had a bed.
- The day/night score factor (TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE) has almost no effect on bodies without a payable bed until this is fixed, so the two land together. The prediction sheet shows the factor with and without the fix.

- 2026-12-14 (close): With no bed to offer, the sleep goal targets the body's own tile and the body rests there, so it competes like any goal; an opened bed takes over the same record.

## Test Summary
check_v5 on 91f09c1e4: mypy 0; code health OK (2 new, 2 worse, report-only); import contracts 17 kept, 0 broken; 23 test files naming actions.py or touched: 228 passed, 1 xfail; access audit 78; architecture 273. check_v4 on 5c16f75fe: unit engine 2063, core 442, strategic 1122, tactical 124, ai 212, observability 1391 passed, scenarios 240, guards 549; four DuckDB / pattern-mining tests fail in the full chunk and pass alone on head and main.

## Files Changed
`src/ai/goals/scorers.py` (`SleepScorer`, `_bed_is_a_way`), `src/core/strategic.py` (`REST_HERE_TARGET_ID`), `src/engine/tactical_rest.py`; ch04, divergence 2.267.

## Completion Summary
- With no bed to offer, the sleep goal targets the body's own tile and the body rests there, so it competes like any goal; an opened bed takes over the same record.
- Human collapses, two long worlds days 3-7: 1083 -> 760 (all three worlds days 3-4: 536 -> 420). Gate-world run (day_night_v5, seeds 43-46, base f737a204d, head 5c16f75fe): human sleep inside the night window, days 5-7: frontier_living_world 40.7% -> 54.5%, urban_political 41.4% -> 51.1%; crowded_frontier days 3-4: 47.9% -> 62.1%. The 60% bar is NOT met in the two long worlds. Villages with no humans left: 1 of 12 -> 3 of 12 (TCK-20261214-RESTED-ORCS-WIPE-OUT-THE-CROWDED-VILLAGE-IN-DAYLIGHT).
- Criterion 3 is PARTLY met: collapses are reported; time spent over the collapse line was not measured.
- Known limit: a starving body in its active hours does not choose sleep, it collapses.
