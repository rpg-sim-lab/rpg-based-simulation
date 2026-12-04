---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261204-CROSS-SESSION-GUIDE-NAMES-THE-FULL-APPROVALS-ISSUE
phase: done
date: 2026-12-04
tags: [ai, documentation, governance]
---

# TCK-20261204-CROSS-SESSION-GUIDE-NAMES-THE-FULL-APPROVALS-ISSUE

## Title
The cross-session guide names #715 as the approvals log, which is full; the live log is #1045

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Request Summary
Finding from lead-planner (ubuntu), #1045 7311379089: `docs/guides/cross_session_messages.md` lines 71 and 96 name #715 as the log. #715 reached GitHub's 2,500-comment cap on 2026-12-01; approvals are logged on #1045 since, and #715 comment ids stay valid to cite. Checked at origin/main af27dfe22 (inspected): line 71 "(issue #715)", line 96 "recorded on #715".

## Scope
1. Lines 71 and 96 name the issue by its title search, with #1045 as the current log and one sentence that #715 is full and its ids stay valid.
2. Grep `docs/guides`, `docs/guidelines/session_roles`, `.claude/agents` and the role-card sources for other "#715" instructions; change only ones that tell a seat where to log, and list the rest untouched.

## Out of Scope
- Historical citations of #715 comment ids.

## Acceptance Criteria
1. No agent-working-owned instruction tells a seat to log on #715.
2. Any regenerated card stays within budget; tests/docs and the cards' tests pass.

## Related Tickets
- none

## Related Docs
- docs/guides/cross_session_messages.md

## Related Stored Artifacts
- none

## Related Code Areas
- docs/guides/cross_session_messages.md

## Assumptions / Open Questions
- Text in files another domain owns is reported to its owner, not edited.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
The guide sends seats to a full issue for logging approvals.

## Approach
Name the log by title and point to #1045.

## Revert Path
Revert the PR.

## Implementation Notes
- docs/guides/cross_session_messages.md, three where-to-log instructions: the "Acting on a user approval" intro names the open issue titled "Approvals log ..." (#1045, "part 2"), says #715 hit the 2,500-comment cap on 2026-12-01 and is closed, its ids stay valid; the "Find the issue" command gains `--state open` (checked: the title search returns both #1045 OPEN and #715 CLOSED); the cross-host "Unchanged:" line says "the open approvals log (#1045 now)".
- Other #715 mentions, untouched because they are citations, not where-to-log instructions: /mnt/data2/tmp-u24/findings_batch/guide_715_mentions.out (22 lines) — cross_session_messages.md:94; delivery_process.md:170, 300, 301, 348, 425, 427 (route: unowned; reported to agent-working-planner-u24, not edited); docs/guidelines/session_roles/project_sync_dry_run.md, host_suffixed_twins.md; registries/session_roles.yaml comments; tools/sessions/config_change_warning.py. No card template changed, so no card regenerated for this ticket.

## Test Summary
Result: no agent-working instruction sends a seat to log on #715, and tests/docs plus the cards' tests pass.
- tests/tools/test_session_cards.py: 86 passed (/mnt/data2/tmp-u24/findings_batch/session_cards.out).
- tests/tools -k "session or route or roster or card": 1251 passed, 1 skipped, 5361 deselected (/mnt/data2/tmp-u24/findings_batch/tools_session_k.out).
- tests/tools/test_agent_working_paths_guard.py: 11 passed (/mnt/data2/tmp-u24/findings_batch/paths_guard.out).
- tests/docs: 92 passed, 1 skipped, 1 xfailed (/mnt/data2/tmp-u24/findings_batch/tests_docs.out).
- tests/tools/test_generate_registry.py::TestRealDocsTree (no drift): 4 passed (/mnt/data2/tmp-u24/findings_batch/registry_no_drift.out).
- Record: all 6 runs serial, -p no:randomly, no xdist, under rpg-planner's HOST GO (relayed by agent-working-planner-u24), 2026-12-04 09:38-09:45Z; each .out ends rc=0.

## Files Changed
- docs/guides/cross_session_messages.md

## Completion Summary
The cross-session guide now sends seats to the open approvals log (#1045) and explains that #715 is full but citable. Citations of #715 elsewhere are untouched. Known gap: none.
