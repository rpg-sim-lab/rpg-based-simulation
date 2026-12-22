---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261223-THE-NIGHTLY-BATCH-TRIAL-BASELINE-IS-TWO-RUNS-OF-16-SEEDS-ON-MAIN
phase: done
date: 2026-12-23
tags: [testing]
---

# TCK-20261223-THE-NIGHTLY-BATCH-TRIAL-BASELINE-IS-TWO-RUNS-OF-16-SEEDS-ON-MAIN

## Title
The nightly batch trial baseline is two runs of 16 seeds on main

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P1

## Route
R1

## Estimate
files 1; src 0; layers 0

## Request Summary
Source: testing-planner, 2026-12-23. The trial week cannot start until the baseline is set. Under the approved trial (#1093 7952409049; 16 seeds:
7954786229), which is the exception to #1093 7609112756.

## Scope
Set `baseline_run_ids` in `tools/test_architecture/nightly_batch/config.yaml` to [51120834457, 51121021593]. File the DuckDB address-space ticket
(TCK-20261222-THE-DUCKDB-TESTS-FAIL-ON-AND-OFF-AT-THE-4-GB-ADDRESS-SPACE-CAP).

## Out of Scope
Any change to the tool, the workflow, the tests or `src/`.

## Acceptance Criteria
1. The config lists the two runs.
2. No test depends on the live list being empty, so a later baseline move needs no test edit.

## Related Tickets
TCK-20261222-A-NIGHTLY-BATCH-RUN-ON-GITHUB-COMPARES-DEATHS-AND-EXTINCTIONS-FOR-THE-ONE-WEEK-TRIAL

## Related Docs
docs/testing/nightly_batch_runbook.md ("Taking the baseline"; no change needed)

## Related Stored Artifacts
None.

## Related Code Areas
tools/test_architecture/nightly_batch/config.yaml

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None in the simulation. The two runs' artifacts expire on 2027-01-21.

## Problem
`tools/test_architecture/nightly_batch/config.yaml:9` has an empty `baseline_run_ids`, so no night is compared with a trial-start baseline.

## Approach
List the two runs testing-planner dispatched on main after #1233.

## Revert Path
Revert the commit; the report then compares with the last good batch only.

## Implementation Notes
testing-planner's checks, reported to this seat and not rerun here unless said: 51120834457 is seeds 42-49 (a batch), 51121021593 seeds 50-57 (not
a batch), both 24/24 cells measured, no hard-law error, no person eating a person, no removed bodies. Against runs 51071236167 and 51097315249 (the
trial branch after #1203), body and death rows are equal in all 48 cells and 9 final hashes differ (5 and 4); #1232 is the only `src/`, `data/` or
`config/` change in between, so it is the cause by elimination, not traced. In a scratch config copy both ids load and the report step says
"Compared against: last good batch, baseline", rc 0. With this baseline the extinction rule cannot fire for goblin and small_plant_eater in
frontier_living_world; those are read by hand. Checked here: both runs are `success` on a2111e0f0.

## Test Summary
No test edited: the tests that need a baseline build their own settings (`tests/unit/tools/test_nightly_batch_runs.py`), and the one test that reads
the live config reads worlds, seeds and ticks only. PR CI runs them.

## Files Changed
tools/test_architecture/nightly_batch/config.yaml

## Completion Summary
The baseline list holds the two runs.
