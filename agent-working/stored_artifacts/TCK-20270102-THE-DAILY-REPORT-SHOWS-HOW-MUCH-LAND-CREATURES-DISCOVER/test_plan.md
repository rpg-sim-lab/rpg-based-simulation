---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-DAILY-REPORT-SHOWS-HOW-MUCH-LAND-CREATURES-DISCOVER
artifact_type: test_plan
date: 2027-01-02
tags: [testing]
---

# Test plan

New: `tests/unit/tools/test_nightly_batch_explore.py`, `tests/unit/tools/test_daily_report_explore.py`. Small hand-made records, each test states the number it expects.

- The start square does not count, also when the body comes back; another body that walks into it does visit it.
- A body born during the run has its own start square. A dead body visits nothing more, and a body's death tick is not a visit.
- A square whose tiles have no terrain is not in `squares`; a visit to it counts nowhere.
- First entry: curious goal counts, any other goal and no goal do not; two bodies on one tick: the lower id wins.
- Curve: a visit on tick 300 counts for 3 hours, one on tick 301 does not; the numbers are cumulative and never fall; a short run has no later numbers.
- Places: on the tile and beside it count; diagonal does not; a body that only stands there from the start and never moves does not reach it.
- `per_body` has a 0 for a body that stayed in its start square.
- Explorers: changing only the two data files (copies under `tmp_path`) moves a kind between the groups; unreadable data leaves `explorers` out and keeps the rest.
- Report: shares over several runs, a kind missing from a world does not get that world's squares, runs without the block are counted, no block at all reads `not measured`.
- Existing tests of the activity block, the record and the report stay green.

The planner then recounts batch 53211483095 with the new module and compares it with the separate script (48 of 169 for `hero_guild_routing` seed 42, 240 of 299 for `frontier_marches` seed 42, all 24 runs).
