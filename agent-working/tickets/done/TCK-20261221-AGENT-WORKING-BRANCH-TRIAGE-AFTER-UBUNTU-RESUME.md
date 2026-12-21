---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261221-AGENT-WORKING-BRANCH-TRIAGE-AFTER-UBUNTU-RESUME
phase: done
date: 2026-12-21
tags: [governance]
---

# TCK-20261221-AGENT-WORKING-BRANCH-TRIAGE-AFTER-UBUNTU-RESUME

## Title
Record of the agent-working branch triage after the ubuntu seats resumed: 11 branches deleted, 2 kept, 1 pending

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R0

## Estimate
files 1; src 0; layers 0

## Request Summary
Row 7 of #634 7904012556 (u24 returned the agent-working rows to ubuntu after the host came back): triage the 13 branches pushed for safekeeping at the ubuntu wind-down and the 3 older remote delete candidates. The deletions went to the owner through lead-planner. Lead-planner asked for this record ticket on 2026-12-21; it also carries the implementer's record_review rows (344ceaad6), so they ride in one PR.

## Scope
This ticket file only: the triage table and the outcome of each branch.

## Out of Scope
Deleting any remote branch (the owner's call); the work on the kept branches; any process change.

## Acceptance Criteria
1. Every triaged branch is listed with its tip sha and its outcome (deleted, kept, already gone, pending).
2. The owner's deletion is cited with its date and source.

## Related Tickets
TCK-20261118-ARCH-REVIEWER-LIFECYCLE-TIME-CHECKLIST-EVAL, TCK-20261119-MCP-2X-MIGRATION-VISUAL-ASSETS-SEARCH-MCP-HEADROOM-AI, TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
None (git branches only).

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
No new durable state.

## Problem
The 13 safekeeping branches and the 3 older delete candidates had no recorded outcome. The triage itself existed only in cross-session messages.

## Approach
For each branch, compare every file outside agent-working/agent-monitoring/ against origin/main 49e3302ab. Then check whether the branch's version of the file was ever a version on main since the merge-base. A branch whose content is all on main, or superseded there, is a delete candidate. Lead-planner re-checked the list independently.

## Revert Path
Revert this ticket's PR: it removes the record only. The deleted branches cannot be restored from this PR, but every file in them is on main (see the table).

## Implementation Notes
Triage table (base origin/main 49e3302ab, 2026-12-21):

| Branch | Tip | Outcome |
|---|---|---|
| agent-working-closure-record-layers | 43c34fb53 | Deleted |
| agent-working-pr-body-simq-coverage | bd8112b0e | Deleted |
| agent-working-token-usage-later-lines | 04ee1a744 | Deleted |
| agent-working-lifecycle-clocks-section | e6a7c3055 | Deleted |
| agent-working-mcp2-notes | 6879e7538 | Deleted |
| agent-working-native-port-run | f85d933be | Deleted |
| agent-working-planner-followups | 458c174ab | Deleted |
| agent-working-planner-idle | 2ac074cad | Deleted |
| agent-working-planner-remote-branches-close | c9d37bf63 | Deleted |
| agent-working-sdlc-plan-documents | fcdf3e2e4 | Deleted |
| agent-working-planner-next-ubuntu | 51ba7ed24 | Deleted |
| agent-working-arch-reviewer-eval | a50176364 | KEPT: 19 eval artifacts not on main; ticket TCK-20261118-ARCH-REVIEWER-LIFECYCLE-TIME-CHECKLIST-EVAL is in todos/ |
| agent-working-mcp2-migration | 1afd7bf86 | KEPT: 11 code/test files not on main; ticket TCK-20261119-MCP-2X-MIGRATION-VISUAL-ASSETS-SEARCH-MCP-HEADROOM-AI is in inprogress/ |
| aw-closure-record-ticket, aw-simq-coverage-ticket, aw-tickets-for-ubuntu | n/a | Already gone from origin at triage (ls-remote empty) |
| aw-run-cause-record | 3c119c767 | PENDING: delete candidate once u24 confirms its rpg-cause-record took everything it needs |
| aw-doc-citation-resolver | ea5dab716 | Kept: parked work (TCK-20261116-DOC-CITATION-RESOLVER-REPORT-ONLY) |
| aw-planner-ubuntu-wind-down, aw-implementer-ubuntu-wind-down | b2c996414, 6de101ec9 | Kept as they are, by lead-planner's instruction |

Why the 11 were safe to delete:
- Every non-ticket file on them matches some past version on main.
- Their ticket drafts belong to tickets now in done/.
- The planner-next-ubuntu SEQUENCE.md is main's done copy minus its closing line.
- docs/REGISTRY.yaml is untracked since #1171.

Deletion: the owner deleted all 11 remote branches on 2026-12-21. Lead-planner relayed this to agent-working-planner the same day, quoting the push output for each branch. There is no #1093 entry for it. agent-working-planner then deleted the 11 local copies, after checking that each local tip equalled the sha above. origin/agent-working-planner-next (dbb360234) was not in the list and is untouched.

This PR also carries 344ceaad6 (agent-working-implementer). It holds the record_review rows for #935: 2 rows written. Three were refused as correct: #1137 and #1147 are hotfix tier, and one #935 ticket already had its Review recorded.

## Test Summary
No code. Frontmatter validated; done_checker_static run at close.

## Files Changed
agent-working/tickets/done/TCK-20261221-AGENT-WORKING-BRANCH-TRIAGE-AFTER-UBUNTU-RESUME.md

## Completion Summary
The triage is recorded: 11 branches deleted by the owner on 2026-12-21 (local copies removed after a sha check), 2 kept with open tickets, 3 already gone, aw-run-cause-record pending u24. AC1 and AC2 met by the table and the Deletion note.
