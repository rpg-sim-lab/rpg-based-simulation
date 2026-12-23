---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-DONE-CHECKER-POST-CLOSE-SKIPS-FRONTMATTER-CHECK
artifact_type: plan
date: 2026-12-23
tags: [ai, governance, delivery]
---

# Plan: finalize checks the closed ticket's frontmatter

Written by agent-working-planner-u24 for one headless build run. The ticket is a hotfix; this file exists because a build run needs a plan.

## Change
1. `tools/gate_checks/done_checker_static.py`: add `check_done_frontmatter_valid(ticket_id)` next to `check_ticket_finalized`, and add it to the `checks`
   tuple of `run_finalize_selfcheck` as condition `done_frontmatter_valid`, right after `ticket_finalized`.
   - Find the done/ file the way `check_ticket_finalized` does (flat, or one folder deep; `_ticket_file_candidates`, never the inprogress path).
   - No done/ file: return `NA` (`ticket_finalized` already fails for that).
   - Otherwise collect `validate_file(path, registry=load_registry())` plus `check_ticket_location_consistency(path, frontmatter)`, as
     `check_frontmatter_valid` does. Any error: `_fail("; ".join(errors), reason)`. Reason class `frontmatter_location_mismatch` when only the location
     check found errors, else `frontmatter_invalid`. No error: `PASS` naming the path.
   - It blocks. Do not add it to `gate_verdicts.REPORT_ONLY_CONDITIONS`. Do not change any other condition.
2. Same file: the module docstring (Part B) and the `run_finalize_selfcheck` docstring say 4 conditions. Make both say 5 and name the new one.
3. `docs/agent-monitoring/schema.md`, the `sub_reasons` row: add `done_frontmatter_valid`: `frontmatter_invalid`, `frontmatter_location_mismatch`.
4. `tests/tools/test_done_checker_static.py`:
   - `_scaffold_finalize_repo` writes a done/ ticket with active/open frontmatter. Make that ticket canonical (`status: historical`, `phase: done`) without
     changing what `_write_ticket` writes for its other callers.
   - `test_run_finalize_selfcheck_all_pass` asserts 4 results (line 1295 or near); it becomes 5. The list near line 1693 may need the new name.
   - New tests: `phase: open` in done/ gives FAIL for `done_frontmatter_valid` with reason `frontmatter_location_mismatch`; a canonical ticket gives PASS; a ticket
     one folder deep in done/ is checked; no done/ file gives NA; the CLI on a done/ ticket with `phase: open` exits non-zero and prints the condition name.
5. Other tests call the same function: test_done_checker_report_only.py, test_gate_verdicts.py, test_finalize_knowledge_index_refresh.py, test_proof_plan_advisory.py,
   test_cited_evidence_advisory.py, test_close_sequence_repairs.py (all in tests/tools/). Run them. Fix a fixture only where it describes a ticket that is really
   closed but not canonical. Never weaken an assertion about another condition.

## Scope guard
Only the three files above, plus a fixture in the test files of step 5 if one needs it, plus the ticket's `## Implementation Notes` and `## Test Summary`.
Anything else: report `question`.

## Not part of this run
Moving the ticket, the working log, monitoring close records, pushing, a PR. The planner does those.
