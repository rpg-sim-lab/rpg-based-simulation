---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261231-THE-DAILY-REPORT-SHOWS-THE-POWER-SCORE
phase: open
date: 2026-12-31
tags: []
---

# TCK-20261231-THE-DAILY-REPORT-SHOWS-THE-POWER-SCORE

## Title
The daily world report shows the power score

## Status
INPROGRESS

## Tier
standard

## Type
observability

## Priority
P2

## Route
R1

## Estimate
Small. Owner's wish: a little effort, then it rests.

## Request Summary
Three small tables that give insight, then the work on the score rests until more large fight features exist (rpg-private#2 8250222825). Text by rpg-designer, v1. No new arena run.

## Scope
1. **Do creatures judge fights well?** Fights by who began them: the stronger, about equal (within a fifth), the weaker, one less than half as strong. By kind. Watch line: the kind that most often begins a fight against something more than twice as strong.
2. **Does the stronger win?** One against one only: how often the weaker won, at gaps under a fifth, a fifth to double, more than double. A weaker winner is no fault: wounds, tiredness, skills and flight decide too.
3. **Do creatures of one kind grow apart?** By kind: lowest, middle and highest score at the end, and the same for bodies of one level.

- Score: the product formula with the weights in `tools/rpg_measure/power_score/first_test_result.yaml`, a level-1 human is 100. Final stats only.
- Table 3 at full health. Tables 1 and 2 at the start of the fight, with current health in place of the largest. The arena did not test this second use: the report says so.
- "Began" means struck the first blow. Fights with helpers on either side are counted apart and stay out of table 2.
- One line under the tables: melee test, no skills, magic or special gear effects; the date and commit of the weights.
- If one table costs much more than the others, leave it out and tell rpg-designer.

## Out of Scope
Pass or fail, an alarm, a share of the stability score, a change of stats or decisions, a new arena run.

## Acceptance Criteria
- The three tables stand in one daily report.
- A check on a made-up record gives the counts worked out by hand.
- rpg-designer has read them once. A table that says nothing after three reports is dropped.

## Related Tickets
- TCK-20261231-A-FIGHTS-START-NAMES-BOTH-BODIES-QUICKNESS-AND-GRAZE (first: the record lacks two stats)
- TCK-20261231-A-POWER-SCORE-OF-A-CREATURE-IS-TRIED-IN-ARENA-FIGHTS
- TCK-20261228-A-FIGHT-RECORDS-WHY-IT-STARTED-AND-HOW-IT-ENDED

## Related Docs
None.

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261231-THE-DAILY-REPORT-SHOWS-THE-POWER-SCORE/

## Related Code Areas
`tools/test_architecture/daily_report_*.py` (testing), `tools/rpg_measure/power_score` (rpg)

## Assumptions / Open Questions
- The report belongs to testing-planner, who decides who builds it and when.
- Settled in the plan: the end stats come from the run's final state; a fight's end and its helpers are read from the cause record's blows and deaths.
- The start event exists only for a first hit on a body at full health.

## Problem
See the summary.

## Approach
Side work, behind the planned changes of the game.

## Revert Path
Revert the pull request.

## Implementation Notes
- Numbers per run: `nightly_batch_power.py`, filled into the cell's `power` key by `nightly_batch_metrics.power`. Page: `daily_report_power.py`.
- The start event's tick is the blow row's tick (both the state after apply), so only an event on a fight's first tick is used.
- Of two first blows in one tick, the first row of the record is taken as "began".
- A helper whose every blow lands on the same tick as a partner's is not seen: the record keeps one attacker per struck body and tick.
- Smaller choices are in plan.md, "Changes made while building". Not yet tried on a real run.

## Test Summary
Queued check not yet run.

## Files Changed
- `tools/test_architecture/nightly_batch_power.py`, `daily_report_power.py` (new)
- `tools/test_architecture/nightly_batch_metrics.py`, `nightly_batch_activity.py`, `daily_report_sections.py`, `daily_report_growth.py`
- `tools/test_architecture/nightly_batch/daily_report_activity.yaml`
- `tests/unit/tools/test_nightly_batch_power.py`, `test_daily_report_power.py` (new), `test_daily_report_growth.py`
- `docs/testing/nightly_batch_runbook.md`

## Completion Summary
Not started.
