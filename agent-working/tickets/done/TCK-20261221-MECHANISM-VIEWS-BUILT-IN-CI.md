---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261221-MECHANISM-VIEWS-BUILT-IN-CI
phase: done
date: 2026-12-21
tags: [process-improvement]
---

# TCK-20261221-MECHANISM-VIEWS-BUILT-IN-CI

## Title
R15 stage A: CI builds and uploads the 5 mechanism views beside the committed copies, and the priority-view test stops rewriting the tracked file

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R1

## Estimate
files 8; src 0; layers 1

## Request Summary
Split from TCK-20261221-MECHANISM-VIEWS-NOT-COMMITTED (R15) by agent-working-planner-u24 on 2026-12-21, so that each of R15's two PRs closes a ticket (owner rule, delivery_process.md "PR size"). Owner #1093 7899328498 (doc fan-out bundle); 7-step retire contract #1093 7884291197, step 4 (parallel run). Report-only, no new blocking gate (D6).

## Scope
1. Reader list of the 5 views in this ticket's investigation.md (R15 Scope 1).
2. A report-only CI workflow, kept out of test.yml, that builds the 5 views from registries/mechanisms.yaml and uploads them as an artifact; the committed copies and their equality checks stay (R15 Scope 2).
3. test_make_target_generates_priority_view no longer rewrites the tracked file (R15 Scope 5).
4. Generator tests on the real yaml with a positive control (R15 AC3).

## Out of Scope
Untracking the views, .gitignore, removing the equality tests, test.yml:722 and route_scope.py:64: all stay in R15 (stage B), after the parallel-run window (one week or the next 3 mechanism PRs).

## Acceptance Criteria
1. The workflow builds all 5 views and uploads them; a build failure warns and never fails a PR.
2. The priority-view test leaves the working tree clean and fails when generator output is wrong.
3. A broken mechanisms.yaml fails a generator test.
4. Reader list in investigation.md.
5. R15's ticket records stage A's merge and the start of the parallel-run window.

## Related Tickets
TCK-20261221-MECHANISM-VIEWS-NOT-COMMITTED, TCK-20261219-SEAT-COMMUNICATION-EPIC

## Related Docs
docs/guides/delivery_process.md

## Related Stored Artifacts
agent-working/agent-orchestration/doc-fanout-retire-rows-2026-12-21.md

## Related Code Areas
.github/workflows/, tools/mechanism_registry/, tests/unit/tools/

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
The 5 generated views are committed and conflict in many src PRs; removing them first needs a parallel run that proves CI can build them.

## Approach
Add the CI build and upload beside the committed copies, and fix the test that rewrites the tracked view.

## Revert Path
Revert this ticket's PR; the committed views are untouched.

## Implementation Notes
New workflow .github/workflows/mechanism-views.yml (pull_request and push on registries/mechanisms.yaml or tools/mechanism_registry/**, plus workflow_dispatch): builds the 5 views with `--output` into reports/mechanism_views/ and uploads artifact `mechanism-views-<sha>`; continue-on-error, a build failure warns. test.yml is untouched (testing-planner owns it). test_make_target_generates_priority_view: `make -n` plus the generator into tmp_path, a `--check` on it and a tamper control. New tests/unit/tools/test_mechanism_views_build.py: each view builds into tmp_path and leaves the committed copy byte-identical; the real registry validates; a registry with a dangling depends_on fails. Reader list: stored_artifacts/TCK-20261221-MECHANISM-VIEWS-BUILT-IN-CI/investigation.md.

## Test Summary
Host runs, scratch-archive kit r15a_kit2.sh (the 6 tests/unit/tools mechanism files): q182 on f5bd1a53e 164 passed, 1 failed (my new test_real_registry_validates: the directory conftest patches the system-registry loader to {}); fixed by validating through the registry CLI; q183 on 32d9b91eb 165 passed, rc 0, 9s. AC3 note (planner-accepted): the positive control goes through registry.py's validator, not a generator, because only the priority generator fails on a bad registry and the generators take no registry path in the tests; the other four render a dangling edge without error and `make mechanism-registry-validate` is the check.

## Files Changed
.github/workflows/mechanism-views.yml
tests/unit/tools/test_mechanism_priority_derivation.py
tests/unit/tools/test_mechanism_views_build.py
agent-working/stored_artifacts/TCK-20261221-MECHANISM-VIEWS-BUILT-IN-CI/

## Completion Summary
Stage A of R15 is built: CI builds and uploads the 5 views beside the committed copies and the priority-view test no longer rewrites the tracked file. AC1-AC5 met; the parallel-run window starts at this PR's merge.
