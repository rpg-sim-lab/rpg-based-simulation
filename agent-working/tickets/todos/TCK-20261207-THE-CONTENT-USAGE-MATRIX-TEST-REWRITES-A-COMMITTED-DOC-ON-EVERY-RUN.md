---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261207-THE-CONTENT-USAGE-MATRIX-TEST-REWRITES-A-COMMITTED-DOC-ON-EVERY-RUN
phase: open
date: 2026-12-07
tags: []
---

# TCK-20261207-THE-CONTENT-USAGE-MATRIX-TEST-REWRITES-A-COMMITTED-DOC-ON-EVERY-RUN

## Title
The content usage matrix test rewrites docs/mechanics/content_usage_matrix.md, a committed doc, on every pytest run, through a relative path

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P3

## Request Summary
`tests/unit/content/test_content_usage_matrix.py::test_generate_and_save_report` (l.111-120) writes `Path("docs/mechanics/content_usage_matrix.md")` relative to the process cwd. rpg-planner checked this at db574c48b (inspected). The effects:
- Any run that collects the test can leave a modified committed doc in the worktree.
- That doc then shows up as an undeclared doc in the close check.
- A run from another cwd writes the file somewhere else.

Found by agent-working-planner-u24 while scoping TCK-20261205-CLOSE-CHECK-DOCS-REVERSE-FALSE-POSITIVES, which leaves the matrix flagged as a known gap. Filed by rpg-planner.

**SECOND INSTANCE, same class** (added by rpg-planner on 2026-12-07, at lead-planner-u24's request): lane A's chain v7 on m1-known-places-writer 73216d15e (/mnt/data2/rpg-measure/known-places/chain_final5, "tree after" line, executed) found that a full tests/unit run rewrote 4 committed generated views:
- docs/brainstorm/mechanism_priority_view.md
- docs/brainstorm/mechanism_registry.html
- docs/brainstorm/mechanism_registry_view.md
- docs/brainstorm/mechanism_system_rollup_view.md
The likely writers are the `test_make_target_generates_*` tests in tests/unit/tools/ (test_mechanism_priority_derivation.py, test_mechanism_registry_html.py, test_mechanism_registry_view.py and test_mechanism_system_rollup_view.py). They run the generator for real instead of a `--check`. test_mechanism_registry.py::test_make_target_generates_verification_view already uses `--check`, which is the pattern to follow. The fix in Scope applies to these as well.

**DRIFT TODAY, with its cause** (added by rpg-planner-ubuntu, 2026-12-22, main 55c9314ce): the committed doc has two `strategy/power_settings` rows. Line 42 is right; line 63 is stale ("None yet (src.engine.power_judgement has no caller)"). #1203 edited the doc and not its source, so each run of the test drops the right row and keeps the stale one. The stale text is in `src/content/matrix.py`, entry `strategy/power_settings`, fields `compile_runtime_consumer` and `runtime_consumer_evidence`.

## Scope
0. Put line 42's two texts into those two fields of `src/content/matrix.py`, then regenerate, so one right row remains.
1. The test stops writing. It generates the report in memory and asserts it equals the committed doc, read via a repo-root path, not the cwd. A drift fails with the regenerate command in the message.
2. Move the regenerate step into a tool or make target, the same pattern as the committed perf inventories (tests/tools/test_perf_inventories_committed_in_sync.py).
3. Regenerate the committed doc once if it has drifted, and say so in the PR.
4. The same for the four mechanism view tests named above: each asserts the committed view is in sync (`--check`), and writes nothing.

## Out of Scope
- The matrix content and CONTENT_USAGE_MATRIX itself, except the `strategy/power_settings` entry (step 0).
- The close check's own handling (TCK-20261205-CLOSE-CHECK-DOCS-REVERSE-FALSE-POSITIVES).

## Acceptance Criteria
- A pytest run that collects the file leaves `git status` clean.
- The test fails when the committed doc is stale and passes when it is current.
- Running from a cwd other than the repo root neither writes a file nor fails on the path.

## Related Tickets
- TCK-20261205-CLOSE-CHECK-DOCS-REVERSE-FALSE-POSITIVES

## Related Docs
- docs/mechanics/content_usage_matrix.md

## Related Stored Artifacts
- none

## Related Code Areas
- tests/unit/content/test_content_usage_matrix.py, the generate_matrix_report source, src/content/matrix.py

## Assumptions / Open Questions
- Apart from the row in step 0, this ticket does not check whether the committed doc has drifted; that check is part of step 3.

## Durable state, lifecycle and clocks
None.

## Problem
A test writes a committed doc as a side effect, so test runs dirty the worktree.

## Approach
Turn the write into an in-sync check plus a separate regenerate tool.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
