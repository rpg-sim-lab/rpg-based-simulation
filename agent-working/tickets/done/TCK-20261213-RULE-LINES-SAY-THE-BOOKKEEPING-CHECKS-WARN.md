---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261213-RULE-LINES-SAY-THE-BOOKKEEPING-CHECKS-WARN
phase: done
date: 2026-12-13
tags: [delivery, process-improvement]
---

# TCK-20261213-RULE-LINES-SAY-THE-BOOKKEEPING-CHECKS-WARN

## Title
Rule and doc lines say the five bookkeeping close checks warn, not block

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 5; src 0; layers 0

## Request Summary
#1114 (dc6ff05c2, TCK-20261208-DONE-CHECKER-BOOKKEEPING-CHECKS-REPORT-ONLY) made the five bookkeeping close checks report WARN instead of failing. Ten lines still say they block. Owner yes to all rows A-F, as proposed: #1093 7665975124, answering the ask relayed by lead-planner-u24. The yes covers editing the two ubuntu-owned agent cards (D, E); the ubuntu lead gets an fyi. Filed by agent-working-planner-u24 on 2026-12-13.

## Scope
Replace each line with the approved text. Find each by its quoted words: line numbers are from main dc6ff05c2.
- A. `CLAUDE.md` "After Work", hand-close bullet: "exits non-zero on any failure, including `working_log_exactly_one_row`" -> "exits non-zero on any FAIL; the working-log row, docs-coverage, staging-artifacts and migration checks only report (WARN)".
- B. `docs/guides/delivery_process.md` l.123: "an attributed `src/` change fails it and names which" -> "an attributed `src/` change warns on it and names which".
- C. `docs/guides/delivery_process.md` l.165: "`run_static_precheck()`'s PASS/FAIL/NA list" -> "`run_static_precheck()`'s PASS/WARN/FAIL/NA list".
- D. `.claude/agents/doc-updater.md` l.100: "will block the ticket if it never gets fixed" -> "will warn at close if it never gets fixed".
- E. `.claude/agents/investigator.md`:
  - l.113: "and fails with `git status shows no changes ...`" -> "and warns with `git status shows no changes ...`";
  - l.159: "while still hard-failing any sibling unconditional bullet" -> "while still warning on any sibling unconditional bullet".
- F. `docs/architecture/doc_updater_agent.md`:
  - l.36: "This is the actual backstop" -> "This is the deterministic cross-check (report-only)";
  - l.44: "still hard-fail if untouched" -> "still warn if untouched";
  - l.166: "the ticket blocks at `DOD_BLOCKED`" -> "the close reports WARN; it does not block";
  - l.171: "Verify's existing gate is what actually stops the ticket" -> "Verify reports it (WARN)".

Adjust only the grammar of a sentence a replacement sits in. Any other wording change is out of scope: report it instead.

## Out of Scope
- Any other line, and any code or test change.
- The 12-13 token-cost direction (#1093 7665933516), which gets its own tickets.

## Acceptance Criteria
1. All ten replacements made, with no other changed lines in those five files. Check with the diff.
2. Any test that reads these files passes:
   - `git grep -l` in tests/ for each file name;
   - the card tests for `.claude/agents/*.md`;
   - tests/docs.
3. If a card is generated or mirrored (for example a codex copy), the copy matches.

## Related Tickets
- TCK-20261208-DONE-CHECKER-BOOKKEEPING-CHECKS-REPORT-ONLY (the change; the rows come from its "Lines that are now false" table)

## Related Docs
- docs/guides/delivery_process.md
- docs/architecture/doc_updater_agent.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261208-DONE-CHECKER-BOOKKEEPING-CHECKS-REPORT-ONLY/

## Related Code Areas
None (text only).

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: text only.

## Problem
Ten rule and doc lines still say that five close checks block; since #1114 they only warn.

## Approach
Replace each line with the text the owner approved.

## Revert Path
Revert the PR; the lines say "block" again.

## Implementation Notes
All ten rows replaced with the text approved in #1093 7665975124.
F, l.166, a grammar adjustment under the scope's rule, accepted by agent-working-planner-u24: the sentence ended ", same recovery path as any other Verify failure". That described recovery from a block, so it was dropped with the replaced words; the line now reads "the close reports WARN; it does not block." E, l.113: the quoted evidence text is kept in full.

## Test Summary
Result: pass. Run on 92d836438 (the branch with these edits), 63 test files including every tests/ hit for the five file names, the agent card tests and tests/docs: the only failure was in test_token_report, which belongs to the other ticket on this branch and passed after its fix. The five files have not changed since that run.
The diff was checked: only the ten replacements in the five files, and no other copy of the old wording.

## Files Changed
- CLAUDE.md
- docs/guides/delivery_process.md
- .claude/agents/doc-updater.md
- .claude/agents/investigator.md
- docs/architecture/doc_updater_agent.md

## Completion Summary
The ten lines now say the five bookkeeping close checks warn, in the text the owner approved (#1093 7665975124).
