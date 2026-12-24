---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-TWO-TEST-RACES-ON-SHARED-RUN-AND-EXPORT-FOLDERS-TURN-CI-RED-AT-RANDOM
phase: done
date: 2026-12-24
tags: [testing]
---

# TCK-20261224-TWO-TEST-RACES-ON-SHARED-RUN-AND-EXPORT-FOLDERS-TURN-CI-RED-AT-RANDOM

## Title
Two tests no longer delete another test's folder under pytest-xdist

## Status
DONE

## Tier
hotfix

## Type
repair

## Priority
P1

## Route
R1

## Estimate
files 2; src 0; layers 1

## Request Summary
Source: testing-planner, 2026-12-24. Two races on main turn CI red at random and hold up every open PR.

## Scope
1. `test_gate_validity_checks_fire_through_the_real_kernel.py`: both cases of the V6 leak test used the run id `gate_pos_v6_leak`, and `run_gate_metrics` deletes that folder at the end.
2. `test_export_flow.py`: two tests deleted the whole of `data/exports` (one also `data/analytics`) before and after.
3. Search `tests/` once for the same two patterns.

## Out of Scope
Any src, data or config change.

## Acceptance Criteria
1. Each V6 leak case has its own run id, and no other run id in that file is used by two tests or two cases.
2. The export tests write and delete only inside their own temporary directory.
3. CI is green on the PR.

## Related Tickets
None.

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
- `tests/integration/observability/`

## Assumptions / Open Questions
Both races were found by reading the code and the tracebacks (#1314 job 159496442831, "Manifest not found for run_id"; main run 51600472623, job 159490763536, `export_manifest.json` not found). Nobody has reproduced either one.

## Durable state, lifecycle and clocks
N/A: no src change

## Problem
Two workers share one folder and one deletes it while the other reads it: `tests/integration/observability/test_export_flow.py:1` and the V6 leak test.

## Approach
One run id per case; `monkeypatch.chdir(tmp_path)` in the export tests, because the CLI writes `data/exports` and `data/analytics` relative to the working directory.

## Revert Path
Revert the one commit.

## Implementation Notes
- The run id is `gate_pos_v6_leak_` plus the number of leaks (0 and 2). The other ids in that file are each used once.
- Search result: no other hit to fix. Checked by grep for `rmtree` and by a parse of parametrized tests for constant run ids (fixtures with `params=` were not parsed). The other deletes under `data/` name one run id or one folder that a single test uses.

## Test Summary
CI on the PR is the proof. No local test run.

## Files Changed
- `tests/integration/observability/test_gate_validity_checks_fire_through_the_real_kernel.py`
- `tests/integration/observability/test_export_flow.py`

## Completion Summary
Each case and test now works in its own folder.
