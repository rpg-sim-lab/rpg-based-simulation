---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-DONE-CHECKER-POST-CLOSE-SKIPS-FRONTMATTER-CHECK
phase: done
date: 2026-12-20
tags: [ai, governance, delivery]
---

# TCK-20261220-DONE-CHECKER-POST-CLOSE-SKIPS-FRONTMATTER-CHECK

## Title
done_checker_static passes a closed ticket whose frontmatter still says phase: open, because a post-close run skips precheck and finalize never checks frontmatter

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
Found on PR #1173 (2026-12-20). The implementer moved TCK-20261219-MONITORING-TOOL-ROWS-STRANDED-OUTSIDE-LAUNCH-WORKTREE to done/ with `phase: open` still in its frontmatter. `done_checker_static.py --ticket-id` printed PASS. CI's Tools f–z job then failed on `tests/tools/test_validate_frontmatter.py::TestTicketLocationConsistencyCorpus::test_real_tickets_done_corpus_is_fully_canonical`, which cost a CI round and a fix push.

Cause (tools/gate_checks/done_checker_static.py, main ca6a3f470, `main()` near l.1755): when `--part` is omitted and the ticket already resolves under done/, only `finalize` runs (TCK-20260929-DONE-CHECKER-POST-CLOSURE-FALSE-FAILS). `frontmatter_valid` and the location checks live in precheck, so a post-close run never checks frontmatter. The hand-close order in CLAUDE.md moves the ticket first, so this is the common path.

## Scope
- Finalize (Part B) runs the location-aware frontmatter check on the ticket's done/ path, the same check `validate_frontmatter.py` and the CI corpus test apply (done/ requires status: historical + phase: done). A mismatch FAILs finalize.
- One test with a tmp done/ corpus: phase: open in done/ FAILs finalize; historical + done PASSes.

## Out of Scope
- Changing which precheck conditions run post-close.
- Fixing existing done/ files (CI already guards the corpus).

## Acceptance Criteria
- AC1: a post-close `done_checker_static.py --ticket-id <id>` on a done/ ticket with phase: open exits non-zero and names the frontmatter condition.
- AC2: the same run on a canonical done/ ticket still passes; the existing finalize tests stay green.

## Related Tickets
TCK-20260929-DONE-CHECKER-POST-CLOSURE-FALSE-FAILS, TCK-20260907-DONE-TICKET-FRONTMATTER-PHASE-STATUS-DRIFT, TCK-20260914-DONE-CHECKER-UNREACHABLE-FROM-HAND-ORCHESTRATED-CLOSURE, TCK-20261219-MONITORING-TOOL-ROWS-STRANDED-OUTSIDE-LAUNCH-WORKTREE.

## Related Docs
docs/ai/agents.md (`done-checker`), docs/guidelines/frontmatter_schema.md (ticket section).

## Related Stored Artifacts
None.

## Related Code Areas
tools/gate_checks/done_checker_static.py (`run_finalize_selfcheck`), tools/validate_frontmatter.py, tests/tools/.

## Assumptions / Open Questions
- Under the process freeze (#1093 7836193209) this ticket waits unless the lead counts it as a speed-up (it removes a CI red-and-fix round per affected close).

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
A hand-closed ticket with wrong frontmatter passes the close checker and fails CI instead. Cause: tools/gate_checks/done_checker_static.py:1756 (`main`) runs only finalize for a ticket already in done/, and finalize had no frontmatter check.

## Approach
Run the location-aware frontmatter check in finalize too.

## Revert Path
Revert the commit.

## Implementation Notes
- Added `check_done_frontmatter_valid` to `tools/gate_checks/done_checker_static.py` and put it in `run_finalize_selfcheck` as the blocking condition `done_frontmatter_valid`, after `ticket_finalized`. Part B now has 5 conditions; both docstrings say so.
- It runs `validate_file` and `check_ticket_location_consistency` on the done/ file (flat or one folder deep), and returns NA when there is none. Reason classes: `frontmatter_location_mismatch`, `frontmatter_invalid`.
- `docs/agent-monitoring/schema.md` (`sub_reasons` row) lists the new condition and its classes.
- Two test fixtures wrote a done/ ticket with active/open frontmatter (`_scaffold_finalize_repo`, `_write_disposition_ticket`); both are now historical/done. No assertion about another condition was weakened.
- After PR #1246's first CI run (2026-12-23), two test-only fixes. (1) `test_post_native_run_check.py`: the backstop fixture writes a done/ ticket with no frontmatter, so it now stubs `check_done_frontmatter_valid` as PASS beside the other stubbed finalize checks. (2) A flake from #1243, not from this change: the headless tests used fixed run ids and `marked_processes` scans the whole host for the id, so a parallel test's marked process kept a run looking alive; the ids in `test_session_headless_runs.py` and `test_session_headless_worker.py` are now unique per test.

## Test Summary
Run with `rpg_light.sh`:
- `tests/tools/test_done_checker_static.py`: first run 1 failed, 191 passed (`test_disposition_closure_passes_full_finalize_selfcheck`, non-canonical fixture); after the fixture fix, 192 passed.
- `test_done_checker_report_only.py`, `test_gate_verdicts.py`, `test_finalize_knowledge_index_refresh.py`, `test_proof_plan_advisory.py`, `test_cited_evidence_advisory.py`, `test_close_sequence_repairs.py` (all in `tests/tools/`): 91 passed.
- After merging main (35be93cec), 2026-12-23: these files plus `test_close_ticket.py`, 317 passed.
- ruff: the tools file has no new finding against main; the test file has 22 new ones (missing annotations and docstrings, kinds it already carries). Not a blocking gate for tools/ or tests/.
- mypy (`--explicit-package-bases`) on both files: 26 errors, the same as on main.
- Flake reproduced before the fix with a `sleep` carrying `HEADLESS_RUN_ID=r1`: 3 failed (one `'running' == 'ok'`). After: 56 passed with the sleep alive through the run.
- 24 files under `tests/tools` (every one naming `done_checker_static` or `run_finalize_selfcheck`, plus the two headless files): 762 passed (rpg_light.sh). Three more files name the done checker outside `tests/tools` (two in `agent_orchestration_claude_adapter`, one in `simulation_quality`); not rerun here, their CI jobs passed on cf011922a.

## Files Changed
- tests/tools/test_post_native_run_check.py
- tests/tools/test_session_headless_runs.py
- tests/tools/test_session_headless_worker.py
- tools/gate_checks/done_checker_static.py
- tests/tools/test_done_checker_static.py
- docs/agent-monitoring/schema.md
- docs/ai/ticket-lifecycle.md

## Completion Summary
A post-close done-checker run now fails a done/ ticket whose frontmatter is invalid or does not say historical/done (`done_frontmatter_valid`, blocking).
