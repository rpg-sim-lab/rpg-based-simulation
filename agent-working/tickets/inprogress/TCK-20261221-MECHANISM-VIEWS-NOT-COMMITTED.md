---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261221-MECHANISM-VIEWS-NOT-COMMITTED
phase: inprogress
date: 2026-12-21
tags: [process-improvement]
---

# TCK-20261221-MECHANISM-VIEWS-NOT-COMMITTED

## Title
R15: generated docs/brainstorm/mechanism_* views stop being committed, and the priority-view test stops rewriting the tracked file

## Status
INPROGRESS

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R1

## Estimate
files 10; src 0; layers 1

## Request Summary
Owner #1093 7899328498 (doc fan-out bundle, follows 7899192921; draft and data agent-working/agent-orchestration/doc-fanout-retire-rows-2026-12-21.md @1156a33b8). Process-optimization epic TCK-20261219-SEAT-COMMUNICATION-EPIC, 7-step retirement contract #1093 7884291197; report-only, no new blocking gate (D6). Filed by agent-working-planner-u24; status: dispatched (R15 is first in the owner's order). Measured: the 5 views were edited in 19 of the last 40 src PRs (all 5 in #1185), the merge-conflict class REGISTRY.yaml had before #1171.

## Scope
1. Readers first: list every reader of the 5 views (docs links, tools, tests, search index, Makefile targets) in investigation.md; a link whose target disappears gets the make command instead.
2. Parallel run (contract step 4): CI builds the 5 views and uploads them as an artifact while the committed copies stay, for one week (or until the next 3 mechanism PRs pass), then step 3.
3. `git rm --cached` the 5 files + .gitignore entries, as #1171 did for docs/REGISTRY.yaml.
4. Tests: the "committed file equals generator output" tests become "generator runs on the real yaml and its output passes the view's structural checks"; keep the registry/atlas tests on registries/mechanisms.yaml.
5. Fix tests/unit/tools/test_mechanism_priority_derivation.py::test_make_target_generates_priority_view: it runs the real `make mechanism-priority-view`, rewriting the tracked file before `--check` (always passes, dirties the checkout). Use `make -n` like the verification-view test, or generate into tmp_path.
6. delivery_process.md / any doc naming the views as committed: one line each; rules_in_force row text to lead-planner-u24 at merge.

## Out of Scope
registries/mechanisms.yaml content; the mechanism generators' output format; R13/R14/R16.

## Acceptance Criteria
1. The 5 views are untracked and ignored; `make mechanism-*` still builds each.
2. CI uploads the built views (or the PR states why not, with the reader list showing none needs it).
3. A broken mechanisms.yaml fails a generator test (positive control).
4. The priority-view test no longer writes the tracked/working file (assert git status clean in the test or use tmp_path) and fails when the generator output is wrong.
5. Reader list in investigation.md; no dead link left to a view.
6. Rollback stated: re-track and restore the equality tests.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC, TCK-20261116-DOC-CITATION-RESOLVER-REPORT-ONLY, TCK-20260920-MECHANISM-REGISTRY-CHANGED-CODE-ADVISORY-AT-CLOSE

## Related Docs
docs/guides/delivery_process.md ("Docs as the review source"), docs/plans/agent_infrastructure/AI_FIRST_SDLC_ARCHITECTURE_EVOLUTION_PLAN.md (Docs-truth track)

## Related Stored Artifacts
agent-working/agent-orchestration/doc-fanout-retire-rows-2026-12-21.md and doc-fanout-2026-12-21/ (measurement)

## Related Code Areas
tools/mechanism_registry/, tests/unit/tools/test_mechanism_*.py, Makefile, .gitignore, .github/workflows/

## Assumptions / Open Questions
Each step follows the 7-step contract (cost, replacement, proof normal/failure, parallel run, no loss, retire, rollback); record each step in Implementation Notes.

## Durable state, lifecycle and clocks
None: docs, tests and report-only checks.

## Problem
Committed generated views turn every mechanism PR into 5 extra edited files and merge conflicts.

## Approach
Untrack the views, build them on demand and in CI, test the generators instead of the committed copies.

## Revert Path
Re-track the 5 files from the parent commit and restore the equality tests.

## Implementation Notes
Stage A (this PR, closes nothing): the parallel run. New workflow .github/workflows/mechanism-views.yml builds the 5 views with `--output` and uploads them as artifact `mechanism-views-<sha>` (report-only; test.yml untouched, planner ruling 12-21: test CI belongs to testing-planner). Committed copies and their equality checks stay. Priority-view test no longer runs the real `make` (it rewrote the tracked file): `make -n` plus the generator into tmp_path, with a tamper check. New tests/unit/tools/test_mechanism_views_build.py: every view builds into tmp_path and leaves the committed copy alone; real registry validates; broken registry fails (positive control, AC3).
Stage B (closes the ticket) after the window of one week or 3 mechanism PRs: `git rm --cached` + .gitignore, equality tests -> structural tests, test.yml:722 and route_scope.py:64, doc lines, rules_in_force row text to lead-planner-u24.

## Test Summary
Stage A host runs (scratch-archive kit r15a_kit2.sh, the 6 tests/unit/tools mechanism files): q182 on f5bd1a53e 164 passed, 1 failed (my new test_real_registry_validates: the directory conftest patches the system-registry loader to {}; fixed by validating through the registry CLI); q183 on 32d9b91eb 165 passed, rc 0, 9s.

## Files Changed

## Completion Summary
