---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-DONE-CHECKER-POST-CLOSE-SKIPS-FRONTMATTER-CHECK
phase: inprogress
date: 2026-12-20
tags: [ai, governance, delivery]
---

# TCK-20261220-DONE-CHECKER-POST-CLOSE-SKIPS-FRONTMATTER-CHECK

## Title
done_checker_static passes a closed ticket whose frontmatter still says phase: open, because a post-close run skips precheck and finalize never checks frontmatter

## Status
INPROGRESS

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
A hand-closed ticket with wrong frontmatter passes the close checker and fails CI instead.

## Approach
Run the location-aware frontmatter check in finalize too.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
