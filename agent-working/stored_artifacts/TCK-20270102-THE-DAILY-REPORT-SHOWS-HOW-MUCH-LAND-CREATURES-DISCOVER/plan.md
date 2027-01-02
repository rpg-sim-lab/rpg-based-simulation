---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-DAILY-REPORT-SHOWS-HOW-MUCH-LAND-CREATURES-DISCOVER
artifact_type: plan
date: 2027-01-02
tags: [testing]
---

# Plan

One worker run. No change under `src/` or `data/`, no change of a check, an alarm or the stability score.

1. **`tools/test_architecture/nightly_batch_explore.py`** (new, no `src` import): `ExploreSum(world, square_tiles, day_ticks, curious_goal)`, built from the header's `world`.
   - Squares: `(x // square_tiles, y // square_tiles)` over the tiles whose terrain index is 0 or more.
   - Fed once per tick, tick 0 included, with every followed living body as `(body id, species, goal name or None, position)`. The first position ever seen of a body gives its start square. That square never counts for that body, also when it comes back.
   - From tick 1 on, a living body that stands in another square has visited it. A square is *first entered* by the first body that visits it; on one tick the lower body id wins. It counts as curious when that body's goal on that tick is the curious goal.
   - Named places: every building and node of the header. One is reached when a living body, on a tick in which its position changed, stands on its tile or on one of the four tiles beside it.
   - `summary()`: `{"squares": n, "visited_by_day": [..., cumulative, one number per day], "curious_first": n, "places": n, "reached": n, "kinds": {species: {"visited": n, "per_body": [squares of each body, sorted]}}}`. `per_body` holds every body that ever lived, a body that visited nothing with 0.
2. **`nightly_batch_activity.py`**: settings block `explore` (`square_tiles: 10`, `day_ticks: 2400`, `curious_goal: curiosity`), made from the header row the same way as `town`, fed in `_tick`, written as the `explore` key of the summary. A record without a header leaves the key out. Tick 0 and a body born during the run must both give a start square.
   - `explorers`: the sorted species whose drive profile holds a `curiosity` drive, read from the two data files with yaml in `nightly_batch_record._new_sum` (own `try`, like the bed price) and passed in; written into the block. When it cannot be read, the key is left out and the report shows one list of kinds.
3. **`tools/test_architecture/daily_report_explore.py`** (new, standard library only, no yaml): the text, called in `glance_section` right after the long stands. Title `### Exploring and making`.
   - Sentence: all creatures together visited X% of the land (day 1, day 2, day 3 cumulative), all runs added together; of the squares entered for the first time, N (P%) were entered out of curiosity; M of K named places were reached.
   - Table, one row per shown kind: `Kind | Land visited | Squares per creature, middle | highest`. Share: squares visited by the kind in all runs / squares of the runs in which the kind lived. First the kinds that explore, then a row heading `moved about` for the others, each group by share, falling.
   - Table, one row per world: `World | Land visited`, lowest first.
   - Foot line: a square is 10 x 10 tiles; the square where a creature began does not count for it; it is information, no score.
   - Runs without the block are left out and counted in one line; with none, the section says `not measured`.
4. **Docs**: `docs/testing/nightly_batch_runbook.md`, a section like "Who stands still for long?" and the entry in the table of report sections.
5. Ticket: Implementation Notes, Test Summary, Files Changed. Do not close the ticket; the planner does it.

## Changed on 2027-01-02, goes before the steps above (rpg-private#2 8298089276, rpg-designer)

- The land is shown as a curve over the run: share visited after 3 hours, 12 hours, 1, 2 and 3 days (ticks 300, 1,200, 2,400, 4,800, 7,200). `visited_by_day` becomes `visited_at`: `[[tick, squares], ...]`, the ticks in the settings (`curve_ticks`) in place of `day_ticks`. A run that ends earlier has no number for the later ticks.
- "Exploring and making" is a section of its own, not a table under "World at a glance". It stays apart from the stability score: no score, no limit.
- Cross-check, all runs together: 26, 44, 48, 52, 53% of the land on batch 53211483095 (rpg-designer's script); compare its definitions with these before a difference is called an error.
- Named places reached are a curve too, at the same ticks: `reached` becomes `reached_at`, `[[tick, places], ...]` (first version approved: rpg-private#2 8298142992).

## As built (testing-implementer-2)

- The summary also holds `visited` (squares visited by the end of the run: the kind and world tables need it for runs longer or shorter than the curve ticks) and `square_tiles` (for the foot line). There is no `reached`.
- The section is `## Exploring and making`, without a number, between sections 3 and 4, so the numbered sections keep their numbers. Its text comes from `daily_report_sections.explore_section`.
- `explorers_of(directory)` is in `nightly_batch_record.py`; the settings block is read by `nightly_batch_activity.Explore`.
- The curve is a table (land, named places), with the sentence on curiosity above it. A later column counts only the runs that lasted to its tick, and a line says so.
