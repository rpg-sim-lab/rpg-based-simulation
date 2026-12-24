---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261224-RENAME-TEST-PHASE-FILES-IN-INTEGRATION-PERF-ARCHITECTURE-AND-THE-REST
phase: done
date: 2026-12-24
tags: []
---

# TCK-20261224-RENAME-TEST-PHASE-FILES-IN-INTEGRATION-PERF-ARCHITECTURE-AND-THE-REST

## Title
Rename the second group of test_phase files: integration, certification, architecture, perf and the rest

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R1

## Estimate
files 100; src 0; layers 1

## Request Summary
Second of three PRs of TCK-20261126-RENAME-THE-TEST-PHASE-N-FILES-TO-NAMES-THAT-SAY-WHAT-THEY-TEST: batches 4, 5 and 6 of its plan (80 files). Filed on testing-planner's instruction, 2026-12-24.

## Scope
Batches 4-6. Change the wording only at tools/gate_checks/test_scope_coverage_static.py:159 and .claude/agents/test-scoper.md:97 to "the rollout gates by their own tests in tests/certification/" (agent-working-planner-u24 agreed, via testing-planner). Update docs/guidelines/intentional_divergences.md and both observability SKILL.md copies with the files they name.

## Out of Scope
Any change to what a test asserts; recorded fixtures, closed tickets, archive docs, stored artifacts and monitoring shards; the two files left in `KNOWN_OFFENDERS` with a comment.

## Acceptance Criteria
- Each renamed file has a unique name that says what it tests, is gone from `KNOWN_OFFENDERS`, and the name-guard test passes.
- Per CI job, passed and skipped counts equal main's last green run.
- tests/tools/test_test_scope_coverage_static.py, test_perf_tag_test_scoper_wiring.py and test_test_phase_environment_verdict.py pass.

## Related Tickets
- TCK-20261126-RENAME-THE-TEST-PHASE-N-FILES-TO-NAMES-THAT-SAY-WHAT-THEY-TEST (batches 1-3, the plan)
- overlap scan: 2 hits, none duplicate (the other is the sibling ticket for different files; the second concerns something else)

## Related Docs
- docs/engine/architecture_reference.md section 9

## Related Stored Artifacts
None.

## Related Code Areas
tests/, tests/tools/test_file_names_carry_meaning.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
N/A: file names carry only a build-phase number, against #715 7181423761; no one source line shows it.

## Approach
`git mv` from the plan's tables, one commit per batch.

## Revert Path
Revert the commit of a batch.

## Implementation Notes
CI at b415861e5 was red in Unit · infra: tests/mutation/baselines/src_systems_social_appraisal_v1.json listed a renamed file. With testing-planner's approval, the record's measurement is unchanged; two path lists (tests.files, selection.rule_files) follow a file rename.
Left as written: docs/audits, docs/plans/archive, docs/brainstorm and docs/compliance/checklist.md (history), and the comment at codebase/structure/importlinter.toml:321 (testing-planner asked to leave the linter config alone). Also changed, on testing-planner's ask: "ignore_imports edges" to "ignored_imports edges" in the off-mode import test's docstring.

## Test Summary
rpg_light on tests/tools/test_file_names_carry_meaning.py and the tools tests naming a changed file: 355 passed. The renamed tests are not run locally; the proof is CI, per-job passed and skipped against main, table in the PR body (not yet run when this ticket was closed).

## Files Changed
80 renames under tests/; tests/tools/test_file_names_carry_meaning.py; docs that name the files; both observability SKILL.md copies; codebase/reports/code_health_impact.py; .claude/agents/test-scoper.md and tools/gate_checks/test_scope_coverage_static.py (wording).

## Completion Summary
Batches 4-6 renamed, one commit each. Batches 7-8 are the third ticket.
