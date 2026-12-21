---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-HOOK-SEARCH-REMINDER-WIRE-NARROWED-HOOK
phase: done
date: 2026-12-20
tags: [process-improvement, agent-monitoring]
---

# TCK-20261220-HOOK-SEARCH-REMINDER-WIRE-NARROWED-HOOK

## Title
The search_docs reminder fires on every grep/find even after search_docs was called: wire the narrowed hook that was built but never registered

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P1

## Route
R1

## Estimate
files 1; src 0; layers 0

## Request Summary
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC, re-scoped to the agent-working process optimization (owner #1093 7884003786, D1-D6). WS0 review: agent-working/agent-orchestration/ws0-reconciliation-2026-12-20.md (614483b96). Filed by agent-working-planner-u24.

## Scope
Replace the two inline context-search entries in `.claude/settings.json` (PreToolUse Bash case on grep/rg/find/..., and PreToolUse Agent case on description words) with `tools/agent-monitoring/context_search_hook.py` (TCK-20261008-CONTEXT-SEARCH-HOOK-NARROWING). Extend that hook to the Agent event only if the narrowed rule (no search_docs yet this session) can apply; otherwise drop the Agent entry. OWNER ITEM: settings.json diff approved once by the owner via the lead bundle (D1).

## Out of Scope
RPG code and measurement; the C1 worker lifecycle (D3); any permission, deny-list, gate-policy or role change except the owner item named here.

## Acceptance Criteria
1. A grep of src/ or docs/ before any search_docs call in the session gets the reminder once per such call; after a search_docs call it is silent. 2. A grep outside src/docs and a git commit message containing 'grep' are silent. 3. Existing tests of context_search_hook.py pass; one new test drives the settings.json command line end to end. 4. W1a/C4 counter shows the reminder count before/after over one comparable day.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC, TCK-20261008-CONTEXT-SEARCH-HOOK-NARROWING

## Related Docs
docs/guides/cross_session_messages.md, docs/agent-monitoring/README.md

## Related Stored Artifacts
None.

## Related Code Areas
.claude/settings.json, tools/agent-monitoring/context_search_hook.py, tests/tools/

## Assumptions / Open Questions
The ubuntu twin seats share settings.json: fyi to the ubuntu agent-working-planner with the diff.

## Durable state, lifecycle and clocks
Sentinel per session id under the temp dir (existing); no new durable state.

## Problem
3,118 reminders in one week (problem brief); the inline hook ignores whether search_docs was already called and fires on any command containing the word grep.

## Approach
Point the settings.json entries at the existing narrowed hook; no new logic.

## Revert Path
Revert this ticket's PR. The frozen C4 baseline (892c9a07f) is never rewritten.

## Implementation Notes
- Owner approval: #1093 7884061139 item 1 (Q1 hook swap APPROVED; verified on GitHub, author the repo owner, 2026-12-20T09:16:28Z). This is the one settings.json edit it covers.
- `.claude/settings.json`: the PreToolUse Bash entry now runs `tools/agent-monitoring/context_search_hook.py` through the same root-guarded form the other hooks use (exit 0 when the script is absent). The Agent entry is dropped: the narrowed hook reads a Bash command and a search_docs transcript check, so its rule cannot apply to an Agent call; an Agent description alone says nothing about src/docs reads.
- Tests (tests/tools/test_context_search_hook.py): three new tests drive the settings.json command line end to end (reminder before search_docs, silent after, silent outside src/docs and for a commit message naming grep) and assert no inline `context-search:` entry remains.
- AC4 (before/after counter) waits on the W1a/C4 counter; not claimed here.

## Test Summary
Host run q180 (head da4cbcd60, rpg_light, 26 tests/tools files that read .claude/settings.json or the session-start hook output): 826 passed, 1 skipped, rc 0, 10m27s. The earlier CI reds on #1188 (12 tests) were settings.json pins that indexed hook entries by position after the Agent-matcher entry was removed (8 -> 7); they now find entries by matcher and command content (owner #1093 7884061139).

Earlier runs:
Host run q157 (head 569bb6da9, folded B0+B2, 9 tools test files, rpg_light): 233 passed, 2 failed. The two reds were pins in tests/tools/test_session_resolve_and_hook.py on the old handover-note format; updated on purpose (fdd72997c). q158 (head fdd72997c, that file): 81 passed, rc 0. Ruff on tests/tools/test_context_search_hook.py: unchanged against the base (same findings, none added). AC4 (before/after counter) is not claimed: it waits on the W1a/C4 counter.

## Files Changed
.claude/settings.json
tests/tools/test_context_search_hook.py
agent-working/tickets/done/TCK-20261220-HOOK-SEARCH-REMINDER-WIRE-NARROWED-HOOK.md

## Completion Summary
The inline context-search entries are replaced by the narrowed hook (owner #1093 7884061139). AC1-AC3 met by tests; AC4 open until the counter lands. Closed together with TCK-20261220-SESSION-START-OUTPUT-ACTIONABLE-ONLY on one branch.
