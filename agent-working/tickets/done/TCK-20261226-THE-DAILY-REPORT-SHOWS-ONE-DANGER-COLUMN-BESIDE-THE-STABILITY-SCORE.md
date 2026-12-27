---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261226-THE-DAILY-REPORT-SHOWS-ONE-DANGER-COLUMN-BESIDE-THE-STABILITY-SCORE
phase: done
date: 2026-12-26
tags: [testing, observability]
---

# TCK-20261226-THE-DAILY-REPORT-SHOWS-ONE-DANGER-COLUMN-BESIDE-THE-STABILITY-SCORE

## Title
The daily report shows one danger column beside the stability score

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 7; src none; layers 1

## Request Summary
Source: the owner, 2026-12-26 (#1093 8086726105). Status: open, starts after the first report with #1416 is checked.

A world without any threat scores very well on stability, and the owner does not want that: "threat should be balance, not excluded". He wants a simple danger score beside the stability score.

## Scope
1. One column "Danger" in the per-world table of section 2 of the daily report: the blow rate on day 1, an arrow, the rate on day 3, and one word.
2. The rate is blows per living creature per day: the blows of that day in both runs, divided by the creature-days lived on it. Raw blows would fall by themselves, because fewer creatures are alive on day 3.
3. A blow is one `fight` mark of the review record. The count is added to the `activity` sum that already reads the record, with the living ticks per day.
4. The word comes from this order, with the limits in the settings file:

   | Word | Rule |
   |---|---|
   | no fights | no blow on any day |
   | low | fewer than 2 blows per creature per day over the whole run |
   | too much | 7 or more over the whole run |
   | runs out | the rate of day 3 is below a third of the rate of day 1 |
   | steady | everything else |

5. One sentence under the table: what the numbers are, that hits are counted and misses are not, and that deaths from hazards are not danger from enemies.

## Out of Scope
- Any change to the stability score, its parts or its colours. A second world score (dropped by the owner: it would copy a SimQ pillar).
- New recording, and any change in src/, data/ or config/.
- An alarm, an item in section 1 or a history column for danger.
- `rpg_gate_run.py`, `rpg_gate_harness.py` and `kernel_pinning.py`.
- Threats that renew themselves (not decided).

## Acceptance Criteria
1. Tests with built records: each of the five words, a value exactly on each limit, a day on which nobody lives, and a creature born on day 2.
2. A world with a run whose record is missing, cut or not complete shows "–" and no word. "–" and "no fights" never stand for each other, and a test checks it.
3. The settings file holds the limits. A test changes one limit and sees the word change.
4. On the kept records of batch 51892200015 the column gives, before rounding differences: `highland_traverse` no fights; `sandbox_world` and `urban_political` low; `crowded_frontier` and `frontier_marches` too much; `frontier_extended`, `frontier_living_world` and `swamp_border_world` runs out; the other four steady.
5. The stability score of that batch is the same as before the change.
6. The first batch on main shows the column for all 12 worlds, and testing-planner's own count from the cause records agrees.
7. The runbook explains the column.

## Related Tickets
- TCK-20261225-THE-DAILY-REPORT-SHOWS-A-STABILITY-SCORE-AND-THE-WORLD-AT-A-GLANCE
- TCK-20261225-THE-DAILY-REPORT-SHOWS-WHAT-CREATURES-SPEND-THEIR-TIME-ON

## Related Docs
- `docs/testing/nightly_batch_runbook.md`
- `docs/observability/review_record.md`

## Related Stored Artifacts
- `agent-working/stored_artifacts/TCK-20261225-THE-DAILY-REPORT-SHOWS-WHAT-CREATURES-SPEND-THEIR-TIME-ON/`

## Related Code Areas
- `tools/test_architecture/nightly_batch_activity.py`
- `tools/test_architecture/daily_report_score.py`
- `tools/test_architecture/daily_report_sections.py`
- `tools/test_architecture/nightly_batch/daily_report_activity.yaml`
- `tests/unit/tools/test_nightly_batch_activity.py`

## Assumptions / Open Questions
- The limits were set by testing-planner from the two batches 51853933233 and 51892200015. With two runs per world the word of a world can change from day to day by chance; three worlds changed between those batches (`frontier_extended`, `hero_guild_routing`, `swamp_border_world`).
- The owner's example word "no enemies" became "no fights": the records show that nobody fought, not that no enemy was there.
- A victim hit by several attackers in one tick counts as one blow, as in the review record.

## Durable state, lifecycle and clocks
None. The numbers are computed after a run, from its records.

## Problem
The stability score is highest for a world in which nothing threatens anyone, and nothing in the report says so.

## Approach
Count blows and living time per day in the sum that already reads each record, and show the two rates with one word next to the score.

## Revert Path
Revert the commit. The table has one column less.

## Implementation Notes
- Each run's record summary now holds blows and living ticks per 100 ticks; the page adds a world's runs together and takes the rates per day.
- Beyond the plan: a world whose runs have different day lengths also shows a dash, and the activity settings are read once per page and handed to both users.
- Built by background worker run r20261227032159-2582c6 (6 minutes, 1.00 USD). It stopped when it tried to open the test log, which its rules forbid; testing-planner committed its runbook text, added one annotation and closed the ticket. No repair to the code.

## Test Summary
- Host job q921 on 90cdbf759: 74 passed in the four files that name the changed modules, mypy clean on the three changed modules.
- AC4: the column computed from the kept records of batch 51892200015 gives the 12 words of the criterion. The same check on batch 52007441323 agrees with testing-planner's separate count in 12 of 12 worlds.
- AC5: the report of both batches was rendered with the code before and after the change. Every score, part, colour and order is the same; only the column and its sentence are new.
- Known gap: AC6 (the first batch on main shows the column) can only be read after the merge; testing-planner reads it there.

## Files Changed
- `tools/test_architecture/daily_report_danger.py` (new), `nightly_batch_activity.py`, `daily_report_sections.py`, `nightly_batch/daily_report_activity.yaml`
- `tests/unit/tools/test_daily_report_danger.py` (new), `test_daily_report_score.py`, `test_nightly_batch_activity.py`
- `docs/testing/nightly_batch_runbook.md`

## Completion Summary
The world table of the daily report shows how much the creatures of a world fight on the first and on the last day, with one word: no fights, low, steady, too much or runs out. The stability score is unchanged.
