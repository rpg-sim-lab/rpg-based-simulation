---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20270101-THE-DAILY-REPORT-LISTS-CREATURES-THAT-STAND-ON-ONE-TILE-FOR-LONG
artifact_type: test_plan
date: 2027-01-01
tags: [testing]
---

# Test plan

New `tests/unit/tools/test_nightly_batch_stand.py` and `tests/unit/tools/test_daily_report_stand.py`, modelled on `test_nightly_batch_town.py` and `test_daily_report_power.py`. Every expected number is worked out by hand in the test, with a small limit.

Sum:
- a stand of exactly the limit is not counted, one tick more is;
- a body at rest, lodged, without a goal: none; each of these in the middle parts one stand into two;
- a hit on attacker and victim closes both; the tick of the hit starts the new stand;
- a step, death, a `gone` mark and absence from a key row close it; a stand open at the end is counted;
- two goals in one stand: the longer one names it, on a tie the first; two goals that are both rest: none;
- night: exactly half is not "mostly", one tick more is;
- groups: two bodies of one kind and goal are one row, the longest names tick and body, and the tie rule holds;
- without `is_night` there is no `stands` key and every other number is unchanged; `_new_sum()` passes the game's own `is_night`.

Report:
- two runs added together, order of rows, blanks for underscores, `rows_shown` and its line, hours from `ticks_per_day`;
- no run, some runs and no stand at all each give their sentence;
- the section shows the part right after "How strong are they?".

Also run: every test that names `nightly_batch_activity`, `nightly_batch_record` or `daily_report_sections`, `tests/static`, mypy on the changed modules.

Left to testing-planner: the numbers on the stored records of batch 53050047176 (acceptance criterion 2).
