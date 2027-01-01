---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261231-THE-DAILY-REPORT-SHOWS-THE-POWER-SCORE
phase: done
date: 2026-12-31
tags: [testing]
---

# TCK-20261231-THE-DAILY-REPORT-SHOWS-THE-POWER-SCORE

## Title
The daily world report shows the power score

## Status
DONE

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

## Durable state, lifecycle and clocks
N/A: nothing durable changes in the game; the numbers live in one run's summary file.

## Revert Path
Revert the pull request.

## Implementation Notes
- Numbers per run: `nightly_batch_power.py`, filled into the cell's `power` key by `nightly_batch_metrics.power`. Page: `daily_report_power.py`.
- The start event's tick is the blow row's tick (both the state after apply), so only an event on a fight's first tick is used.
- Of two first blows in one tick, the first row of the record is taken as "began".
- A helper whose every blow lands on the same tick as a partner's is not seen: the record keeps one attacker per struck body and tick.
- Smaller choices are in plan.md, "Changes made while building". Tried on a real run: see Test Summary.

## Test Summary
- Queued check q1413 on fde21e613: 431 passed, mypy clean. (q1401 before it: the formula test failed because it compared today's bodies with scores of the arena fights; the level-up rules changed after those fights. It now uses the stats recorded in them; all 30 recorded bodies give their written scores, at most 1 point off.)
- Trial run of the daily batch on this branch, run 53094063520 (24 runs, game of f5b617053): every game number equals batch 53050047176; only `power`, run times and the size of the review records differ. It took no noticeable extra time (819 s against 807 s for all numbers of all runs).
- Separate count from the raw records of batch 53050047176: 778 fights, the same as the new block.
- The tables: 351 of 778 fights judged; the stronger won 108 of 108 at more than double, 20 of 21 between a fifth and double, 5 of 7 under a fifth.
- Known limit: the weights come from fights before the level-up changes of #1509, #1512, #1514 and #1515. The page names their date and commit.

## Files Changed
- `tools/test_architecture/nightly_batch_power.py`, `daily_report_power.py` (new)
- `tools/test_architecture/nightly_batch_metrics.py`, `nightly_batch_activity.py`, `daily_report_sections.py`, `daily_report_growth.py`
- `tools/test_architecture/nightly_batch/daily_report_activity.yaml`
- `tests/unit/tools/test_nightly_batch_power.py`, `test_daily_report_power.py` (new), `test_daily_report_growth.py`
- `docs/testing/nightly_batch_runbook.md`

## Completion Summary
The daily report has the part "How strong are they?" with the three tables. Trial page read by rpg-designer on 2027-01-01: fine, with one change, made here: a kind is named in the line "Most often against one more than twice as strong" only with 20 judged fights or more (was 10). The first daily batch after the merge prints the tables in the real report. A table that says nothing after three reports is dropped (rpg-designer).
