---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261227-THE-DAILY-REPORT-SHOWS-COLLAPSES-LEVEL-UPS-EMPTY-PURSES-AND-BLOCKED-INNS
artifact_type: plan
date: 2026-12-27
tags: [testing, observability]
---

# Plan

## Scope guards
- Change only the files named below. No change in `src/`, `data/`, `config/`, and none in `rpg_gate_run.py`, `rpg_gate_harness.py` or `kernel_pinning.py`.
- The stability score, the Danger column, the order of worlds and the history row stay exactly as they are.
- No item in section 1, no alarm.

## Steps
1. New module `nightly_batch_town.py` (standard library only at import, no `src` import): a class `TownSum(inns, bed_price, span_ticks)`, where `inns` are the positions of the buildings of kind `inn`.
   - `tick(tick, living)` is called once per living tick (tick >= 1). `living` gives per body: species, fields (`position`, `lodged_in`, `gold`, `faction_id`).
   - Span of tick t is `(t - 1) // span_ticks`, as in the danger sum.
   - Per span it keeps four numbers: `[poor, townspeople, held, inn_ticks]`. `poor` and `townspeople` are the counts at the span's LAST tick (`t % span_ticks == 0`): a townsperson is a living human whose `faction_id` is not `cause_tally.OUTSIDE_CULTURE`; poor means `gold` below the bed price. `held` adds 1 per tick and inn when each of the four tiles beside the inn (not the diagonal ones) holds a living body that is not lodged (`lodged_in` null); `inn_ticks` adds 1 per tick and inn.
   - `summary()` gives `{"span_ticks": n, "bed_price": p, "spans": [...]}`, one row per full span.
2. `nightly_batch_activity.py`: `Activity` takes an optional `bed_price`. When it is given, the header row's buildings make the `TownSum`, `_tick` feeds it the followed living bodies, and `summary()` gets the key `town`. Without a bed price there is no key `town`. Update the module docstring.
3. `nightly_batch_record.py`: `_new_sum` reads `REST_PRICE_GOLD` from `src.engine.service_prices` with an import inside the function and passes it. When the import fails, the sum is made without a bed price, so the rest of the block is still kept.
4. New module `daily_report_town.py` (no `src` import; the posting job imports it): `lines(side, old) -> List[str]` gives the sub-section `### Rest, levels, money and inns`, over the runs both days have.
   - First table, columns `| | Last → now |`: `Collapsed from tiredness, per 100 living days` (event `body_collapsed`) and `Level-ups, per 100 living days` (event `level_up`). Rate = 100 * events / living days; the living days of a run are the sum of all numbers in `activity["ticks"]` divided by `ticks_per_day`. An event that is not in `events` counts 0. A side with a run that has no `events` or no `activity` shows `–`.
   - Second table, columns `| | Day 1 | Day 2 | ... |`, each cell `last → now` in percent: `Townspeople with less coin than a bed costs (10), at the end of the day` (the price comes from the block) and `All four tiles beside an inn held, share of the day`. The runs are added together before the share is taken. A share with nothing to divide by, or a side with a run without `town`, shows `–`. A day that is not a multiple of `span_ticks`, or runs of different length, shows `–` in both columns of that side. Only full days get a column.
   - One line under the tables: "Collapses and level-ups count every kind of creature. Bandits are not townspeople. An inn built during the run is not counted."
   - Numbers: one decimal below 10, else whole; percent whole, `<1%` between 0 and 0.5.
5. `daily_report_sections.py`: the sub-section goes after "What creatures do". In "Not measured yet" the line "Level-ups and where experience came from" becomes "Where experience came from".
6. `docs/testing/nightly_batch_runbook.md`: row 3 of the section table names the new sub-section; a short `### Rest, levels, money and inns` explains the four rows, the source of the bed price and when `–` shows.
7. Tests as in `test_plan.md`.

## Acceptance criteria map
| AC | Step |
|---|---|
| 1, 2, 3 | 1 to 4, tests |
| 4 | testing-planner, on the kept records; not the worker |
| 5 | testing-planner, on the rendered page |

## Stop and report instead of deciding
- A test outside the named files goes red.
- A step needs a file that is not named here.
