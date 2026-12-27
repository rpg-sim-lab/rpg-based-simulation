---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261226-THE-DAILY-REPORT-SHOWS-ONE-DANGER-COLUMN-BESIDE-THE-STABILITY-SCORE
artifact_type: plan
date: 2026-12-26
tags: [testing, observability]
---

# Plan

## Scope guards
- Change only the files named below. No change in `src/`, `data/`, `config/`, and none in `rpg_gate_run.py`, `rpg_gate_harness.py` or `kernel_pinning.py`.
- The stability score, its parts, colours, order of worlds and history row stay exactly as they are.
- No item in section 1, no alarm, no history column.

## Steps
1. `nightly_batch/daily_report_activity.yaml`: add a `danger` block with a comment that names this ticket: `span_ticks: 100`, `low_below: 2`, `too_much_from: 7`, `runs_out_below_share: 0.3333333333`. `Settings` gets the field `danger` as a frozen dataclass `Danger`, built in `load_settings`.
2. `nightly_batch_activity.py`: count per span. Span of tick t (t >= 1) is `(t - 1) // span_ticks`. In `feed`, a `mark` of kind `fight` with t >= 1 adds one blow to its span. In `_tick`, with t >= 1, the number of followed living bodies is added to the span's living ticks. `summary()` gets `"danger": {"span_ticks": 100, "spans": [[blows, living ticks], ...]}`, one pair per span up to `last_tick`, zeros included. Update the module docstring.
3. New module `daily_report_danger.py` (standard library only, no `src` import; the posting job imports it):
   - `cell_text(cells, settings) -> str` for one world, from all its cells in the summary, failed ones included.
   - Return `–` when there is no cell, a cell has `error`, or a cell has no `danger` block, no `ticks_per_day`, a day that is not a multiple of `span_ticks`, fewer than 2 full days, or a different number of full days than the world's other cells.
   - Days = `last_tick // ticks_per_day`; spans after the last full day are left out. Add blows and living ticks per day over the world's cells. Rate of a day = blows * ticks_per_day / living ticks, or none when nobody lived. The whole-run rate is the same over all days.
   - Nobody lived on any day: `–`. Word, first match: no blow on any day = `no fights`; whole rate < `low_below` = `low`; whole rate >= `too_much_from` = `too much`; last day has no rate, or its rate < `runs_out_below_share` * first day's rate = `runs out`; else `steady`. Compare unrounded values. A day-one rate of 0 or none cannot run out.
   - Text: `4.1 → 1.0, **runs out**`: one decimal, `–` for a day without a rate. `no fights` prints as `**no fights**` alone.
   - `sentence(settings) -> str`: "Danger is the number of blows per living creature per day, on the first day → on the last day of the run. Hits are counted, misses are not, and deaths from hazards are not danger from enemies. It does not change the score."
4. `daily_report_sections.py`: `_world_rows` gets a last column `Danger, first → last day`. The sentence goes after the colour line, as its own paragraph. Load the activity settings once per page.
5. `docs/testing/nightly_batch_runbook.md`: row 2 of the section table names the column; a short `### The danger column` after `### The stability score` gives the words, the limits' home, when `–` shows, and that with two runs per world a word can change by chance.
6. Tests as in `test_plan.md`.

## Acceptance criteria map
| AC | Step |
|---|---|
| 1, 2, 3 | 1 to 3, tests |
| 4, 5 | testing-planner, on the kept records, after the run; not the worker |
| 6 | testing-planner, first batch on main |
| 7 | 5 |

## Stop and report instead of deciding
- A test outside the named files goes red.
- A step needs a file that is not named here.
