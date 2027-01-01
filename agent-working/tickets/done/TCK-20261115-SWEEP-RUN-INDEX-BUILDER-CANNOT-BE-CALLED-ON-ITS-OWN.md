---
status: historical
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261115-SWEEP-RUN-INDEX-BUILDER-CANNOT-BE-CALLED-ON-ITS-OWN
phase: done
date: 2026-11-15
tags: []
---

# TCK-20261115-SWEEP-RUN-INDEX-BUILDER-CANNOT-BE-CALLED-ON-ITS-OWN

## Title
The sweep's run-index builder is inline in ScenarioSweeper.run_sweep, so "the index survives a freshly corrupted run" can no longer be tested

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P3

## Route
R1

## Estimate
files 3; src under 250 lines (a move); layers 1

## Request Summary
Found by platform-implementer during the world farm (TCK-20261115-WORLD-FARM-RUNS-WORLDS-SIDE-BY-SIDE-WITHOUT-CLASHING, follow-up 13590ffe0); handed to rpg by platform-planner, 2026-11-15. The index builder is inline in `ScenarioSweeper.run_sweep` (src/observability/sweeper.py, about l.281-335). tests/unit/observability/test_run_index_builder.py's second step re-ran the same sweep id to regenerate the index after corrupting one run. The world farm now refuses a reused id, so that step asserts the refusal instead, and the check that the index builder survives a freshly corrupted run is lost. The farm ticket carries it as a limits line.

## Scope
1. Extract the index build into a function callable on an existing sweep dir, with run_sweep calling it, and behaviour byte-identical (the same index files for the same inputs).
2. Restore the lost check: build a sweep, corrupt one run (manifest and report removed), call the builder alone, and assert the index the old test asserted.

## Out of Scope
Changing the index format, or the world farm's refuse rule.

## Acceptance Criteria
1. The builder is callable alone, and run_sweep's output is unchanged (an existing sweep test's files are compared before and after).
2. test_run_index_builder.py again asserts that the builder survives a freshly corrupted run, plus the refusal it asserts now.
3. Scoped tests pass (tests/unit+integration/observability).

## Related Tickets
TCK-20261115-WORLD-FARM-RUNS-WORLDS-SIDE-BY-SIDE-WITHOUT-CLASHING (limits line).

## Related Docs
docs/simulation/lab_contract.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261115-SWEEP-RUN-INDEX-BUILDER-CANNOT-BE-CALLED-ON-ITS-OWN/ (plan.md, test_plan.md)

## Related Code Areas
src/observability/sweeper.py; tests/unit/observability/test_run_index_builder.py

## Assumptions / Open Questions
- The world farm is on main (#926, checked 2027-01-01). rpg-planner: free for platform (2027-01-01).

## Durable state, lifecycle and clocks
None. The same two files are written at the same point of a sweep.

## Problem
The index builder was inline in run_sweep. Since a used sweep id is refused, no test could check that the index survives a freshly corrupted run.

## Approach
Move the block into a function that needs only the sweep's manifest; run_sweep calls it.

## Revert Path
Revert the commit.

## Implementation Notes
`build_sweep_index(manifest, base_dir)` in `src/observability/reporting/sweep_index.py`; `run_sweep` calls it. A file that cannot be read is now logged with a warning; the old code skipped it in silence. Dispatched by platform-planner on 2027-01-01.

## Test Summary
The test plan's scoped run and the inventory check: 27 passed. Before and after: one sweep of 3 seeds run with the old `sweeper.py` (from git), then the new builder on the same folder; `run_index.jsonl` and `sweep_summary.json` are byte-identical. The first saved copies were lost because a later pytest `--basetemp` was their parent folder, so the comparison was redone from the old code in git.
After the PR review: a run id named twice gets two records again, and a file nested too deeply to parse is skipped again (both tests red first). test_run_index_builder.py and test_scenario_sweeper.py: 13 passed. Code-health check OK (report-only rows only); wall-clock inventory matches.

## Files Changed
- src/observability/reporting/sweep_index.py (new), src/observability/sweeper.py
- tests/unit/observability/test_run_index_builder.py

## Completion Summary
The sweep's run index can be built on an existing sweep folder, and the check that it survives a freshly corrupted run is back.
