---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-DAILY-REPORT-SHOWS-HOW-MUCH-LAND-CREATURES-DISCOVER
phase: done
date: 2027-01-02
tags: [testing, observability]
---

# TCK-20270102-THE-DAILY-REPORT-SHOWS-HOW-MUCH-LAND-CREATURES-DISCOVER

## Title
The daily report shows how much land creatures discover

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R1

## Estimate
files 6; src none; layers 1

## Request Summary
Source: owner decision rpg-private#2 8298051562; definitions by rpg-designer. Status: done. The daily world report gets a block "Exploring and making"; this ticket is its first half.

## Scope
- Cut each map into squares of 10 x 10 tiles that hold at least one walkable tile. A square is visited when a living creature stood in it; the square where a creature began or was born does not count for that creature.
- All creatures together: share of the squares visited, per day and at the end.
- Per kind: the same share, and squares per creature (middle and highest). Kinds whose drive profile holds a curiosity drive stand apart from the others ("moved about"); this is read from data, never from a list of names.
- How many squares were entered for the first time by a creature that held a curiosity goal.
- Share of named places (buildings, food and material places) that somebody ever stood on or next to.

## Out of Scope
- A score, a limit or a red result. New state or events in the game. What is harvested or made (TCK-20270102-THE-DAILY-REPORT-SHOWS-WHAT-CREATURES-HARVEST-CRAFT-FIND-AND-BUY).

## Acceptance Criteria
- A test with a small hand-made record gives the expected squares, including the starting square, a creature born during the run, a dead creature and a square without walkable tiles.
- A kind is moved between the two groups by changing its data only (test).
- A run without the block, or a damaged record, leaves the block out and breaks nothing.
- The numbers of one real run from batch 53211483095 are recounted by a separate script and agree.

## Related Tickets
- TCK-20270102-THE-DAILY-REPORT-SHOWS-WHAT-CREATURES-HARVEST-CRAFT-FIND-AND-BUY (second half)

## Related Docs
- docs/observability/review_record.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20270102-THE-DAILY-REPORT-SHOWS-HOW-MUCH-LAND-CREATURES-DISCOVER/

## Related Code Areas
- tools/test_architecture/ (the nightly_batch and daily_report modules)

## Assumptions / Open Questions
- Settled by rpg-designer: 10 x 10 squares; no score.
- Checked: every tile of the 12 worlds can be walked on (investigation.md).

## Durable state, lifecycle and clocks
None in the game. The run summary that the daily batch uploads gains one block; older summaries do not have it.

## Problem
The report says how far creatures walk, but not whether they see anything new.

## Approach
Count from the review record, which already holds every change of position with the goal held at that time, and the map, buildings and resource nodes in its header (checked on batch 53211483095: 76,571 position changes in one run). No new observer and no game change.

## Revert Path
Revert the commit. The report then leaves the block out; no game state or stored run depends on it.

## Implementation Notes
Built as plan.md says, with the changes of 2027-01-02 (curves, a section of its own) and the points under "As built" there. No change under `src/` or `data/`.

## Test Summary
New tests in `tests/unit/tools/test_nightly_batch_explore.py` and `test_daily_report_explore.py`. The queued host check was withdrawn before it ran (game work had the queue), so CI on the PR is the first full run of these and of the older report tests. Code health and import checks passed.

Recount of batch 53211483095 by the planner, with a script written apart from the module: all 24 runs agree (48 of 169 squares for `hero_guild_routing` seed 42, 240 of 299 for `frontier_marches` seed 42). The curve over all runs is 26, 44, 48, 52 and 53%, the same as rpg-designer's own count.

## Files Changed
- `tools/test_architecture/nightly_batch_explore.py`, `daily_report_explore.py` (new)
- `tools/test_architecture/nightly_batch_activity.py`, `nightly_batch_record.py`, `daily_report_sections.py`, `daily_report_text.py`
- `tools/test_architecture/nightly_batch/daily_report_activity.yaml`
- `tests/unit/tools/test_nightly_batch_explore.py`, `test_daily_report_explore.py` (new)
- `docs/testing/nightly_batch_runbook.md`

## Completion Summary
The daily report has a section "Exploring and making": land visited and named places reached as curves, per kind and per world, and how much was entered out of curiosity. It is information only and blocks nothing. A report shows it from the first batch that runs on a main with this change; older batches read "not measured". The land that could be reached is not told apart from the land that could not: a square counts when one of its tiles has terrain.
