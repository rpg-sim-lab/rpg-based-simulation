---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-CONTEXT-STARTUP-INVENTORY
phase: open
date: 2026-12-20
tags: [process-improvement, agent-monitoring]
---

# TCK-20261220-CONTEXT-STARTUP-INVENTORY

## Title
Measure each seat role's startup context: first-turn tokens and bytes per source, project-controlled vs platform

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 3; src 0; layers 0

## Request Summary
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC, re-scoped to the agent-working process optimization (owner #1093 7884003786, D1-D6). WS0 review: agent-working/agent-orchestration/ws0-reconciliation-2026-12-20.md (614483b96). Filed by agent-working-planner-u24.

## Scope
Report-only script under tools/agent-monitoring/ that reads seat transcripts (streaming, no copies; disk is under 10 GB) and prints per role: first-turn input/cache tokens, bytes of CLAUDE.md, SessionStart hook output, handover note, rules_in_force, role card, skills list, agent list; marks each project-controlled or platform. Also counts hook additionalContext injections by hook name per day (feeds W2a/W2b before/after).

## Out of Scope
RPG code and measurement; the C1 worker lifecycle (D3); any permission, deny-list, gate-policy or role change except the owner item named here.

## Acceptance Criteria
1. [x] Table per role from real transcripts of the last 7 days, with the project vs platform split. 2. [x] Hook-injection counts per hook per day. 3. [x] Labelled estimated where bytes stand in for tokens. 4. [x] Tests on a small fixture transcript (written; the pytest run is the parent's).

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC, TCK-20261219-SEAT-COMMS-TOKEN-REPORT-CUT-METRICS

## Related Docs
docs/guides/cross_session_messages.md, docs/agent-monitoring/README.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/agent-monitoring/, tests/tools/

## Assumptions / Open Questions
Reuse token_report.py parsing (C4); no second attribution path (lead H5).

## Durable state, lifecycle and clocks
None: report-only.

## Problem
The brief's 37% fixed-startup share mixes platform text with project text; WS1 needs the project part per role.

## Approach
New report-only `tools/agent-monitoring/startup_inventory.py`. It reuses token_report's `parse_time`, `roster_seat_names` and real_token_usage's `iter_transcript_files` (no second attribution path; token_report.py is not edited). It streams each main-session transcript line by line, folds the startup attachments (instructions, SessionStart hook text, skill_listing, agent_listing_delta, platform pieces) into per-source byte sizes, takes the first assistant message's usage as the first-turn tokens, and counts `hook_additional_context` rows by hook name per day. Left out: subagent transcripts, the `/mnt/data2/rpg-wt-*` project dirs (the shared reader's glob does not match them), token (as opposed to byte) figures per source.

## Revert Path
Revert this ticket's PR: it only adds startup_inventory.py and its test. The frozen C4 baseline (892c9a07f) is never rewritten.

## Implementation Notes
- Role = the `You are `<role>`` line of the SessionStart card, else the transcript's agent-name/custom-title looked up in token_report's roster map, else `unresolved`.
- Byte sources are estimates (UTF-8 bytes, about 3-4 per token). Card and handover note are split out of the SessionStart additionalContext by markers (`session-roles:`, `Your handover note (`, `seat-notes: reread`), so they are inside `session_start_hook_total`, which is left out of the project total. `rules_in_force` is the first tool result answering a tool call that names it within 120 rows after the first turn (0 = never read). Labels: `project`, `user` (~/.claude CLAUDE.md and memory), `platform`; skills and agent lists are project-configured but include built-ins.
- Acceptance run (read-only, `python3 -B tools/agent-monitoring/startup_inventory.py --days 7`, 144 main transcripts, 85 sessions, run 2026-12-20):

# Startup context inventory, last 7 days

144 main-session transcripts read, 85 sessions started in the window.

## First-turn tokens per role (median per session; real API usage)

| role | sessions | input | cache write | cache read | total |
|---|---|---|---|---|---|
| agent-working-implementer | 6 | 2 | 33,684 | 12,139 | 45,825 |
| agent-working-implementer-u24 | 12 | 2 | 39,331 | 20,002 | 58,904 |
| agent-working-planner-u24 | 6 | 2 | 37,486 | 19,894 | 57,382 |
| lead-planner-u24 | 10 | 2 | 40,633 | 21,893 | 62,528 |
| rpg-designer | 1 | 2 | 39,691 | 19,857 | 59,550 |
| rpg-implementer | 22 | 2 | 43,231 | 20,000 | 62,973 |
| rpg-planner | 17 | 2 | 42,504 | 19,878 | 62,384 |
| testing-designer | 1 | 2 | 58,263 | 0 | 58,265 |
| testing-implementer | 6 | 2 | 41,611 | 19,890 | 59,516 |
| testing-planner | 4 | 2 | 37,554 | 19,789 | 57,345 |

## Startup bytes per role (median per session; ESTIMATED bytes, not tokens)

| role | claude_md [project] | user_claude_md_and_memory [user] | session_start_hook_total [project] | role_card [project] | handover_note [project] | rules_in_force [project] | skills_list [project] | agent_list [project] | platform_other [platform] | project total | user | platform |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| agent-working-implementer | 29,802 | 12,276 | 2,591 | 1,555 | 304 | 0 | 25,517 | 8,929 | 8,876 | 66,107 | 12,276 | 8,876 |
| agent-working-implementer-u24 | 30,988 | 11,846 | 7,108 | 1,958 | 4,589 | 697 | 26,795 | 9,815 | 15,827 | 74,842 | 11,846 | 15,827 |
| agent-working-planner-u24 | 30,988 | 11,670 | 2,325 | 2,255 | 0 | 1,538 | 26,795 | 9,815 | 16,661 | 71,391 | 11,670 | 16,661 |
| lead-planner-u24 | 32,897 | 11,846 | 7,160 | 1,917 | 4,932 | 1,414 | 26,795 | 9,815 | 18,507 | 77,770 | 11,846 | 18,507 |
| rpg-designer | 31,352 | 12,093 | 2,099 | 2,099 | 0 | 10,672 | 26,795 | 15,883 | 16,488 | 86,801 | 12,093 | 16,488 |
| rpg-implementer | 33,711 | 16,416 | 6,550 | 1,792 | 4,207 | 0 | 26,795 | 15,883 | 16,455 | 82,388 | 16,416 | 16,455 |
| rpg-planner | 34,687 | 11,570 | 7,341 | 1,968 | 4,771 | 6,405 | 26,795 | 15,883 | 15,950 | 90,509 | 11,570 | 15,950 |
| testing-designer | 34,895 | 10,635 | 2,358 | 1,615 | 286 | 0 | 26,795 | 9,811 | 16,415 | 73,402 | 10,635 | 16,415 |
| testing-implementer | 30,988 | 11,932 | 6,976 | 1,685 | 4,864 | 2,791 | 26,795 | 9,639 | 16,138 | 76,762 | 11,932 | 16,138 |
| testing-planner | 30,988 | 11,771 | 2,356 | 1,950 | 162 | 788 | 26,795 | 9,727 | 17,946 | 70,410 | 11,771 | 17,946 |

Notes: `session_start_hook_total` contains `role_card` and `handover_note` and is left out of the totals. `rules_in_force` is the first tool result that read it within the opening rows (0 = not read). `project` = the repo controls it; `user` = the user's own ~/.claude files; `platform` = Claude Code itself. The skills and agent lists are project-configured but include built-in entries; bytes are not tokens (about 3-4 bytes per token).

## Hook additionalContext injections per hook per day (count, ESTIMATED bytes)

| hook | 2026-12-13 | 2026-12-14 | 2026-12-15 | 2026-12-16 | 2026-12-17 | 2026-12-18 | 2026-12-19 | 2026-12-20 | total |
|---|---|---|---|---|---|---|---|---|---|
| PostToolUse:Agent | - | 2 (1,027 B) | - | 2 (1,027 B) | 6 (3,081 B) | - | - | - | 10 |
| PostToolUse:AskUserQuestion | - | - | - | - | - | 1 (370 B) | - | 1 (370 B) | 2 |
| PostToolUse:Bash | 16 (7,846 B) | 304 (154,208 B) | 69 (33,779 B) | 115 (57,000 B) | 184 (88,152 B) | 81 (21,840 B) | 69 (13,700 B) | 97 (22,385 B) | 935 |
| PostToolUse:Edit | - | - | 2 (1,027 B) | - | - | - | - | - | 2 |
| PostToolUse:ListAgents | - | 2 (1,027 B) | - | - | - | - | - | - | 2 |
| PostToolUse:Read | - | 8 (3,906 B) | 2 (1,027 B) | - | 4 (1,855 B) | - | - | - | 14 |
| PostToolUse:ReadNotifications | - | - | - | - | - | - | 1 (178 B) | - | 1 |
| PostToolUse:SendMessage | - | 29 (14,970 B) | 4 (2,054 B) | 10 (5,135 B) | 26 (13,351 B) | 3 (1,110 B) | - | 7 (2,042 B) | 79 |
| PostToolUse:TaskStop | - | - | - | - | - | 1 (96 B) | - | - | 1 |
| PostToolUse:ToolSearch | - | 8 (4,108 B) | 2 (1,027 B) | 2 (1,027 B) | 2 (1,027 B) | - | 2 (1,027 B) | - | 16 |
| PostToolUse:Write | - | 10 (5,135 B) | 2 (1,027 B) | 2 (1,027 B) | - | 1 (96 B) | - | - | 15 |
| PostToolUse:mcp__claude-artifacts__publish_files | - | - | - | - | - | - | - | 1 (96 B) | 1 |
| PostToolUse:mcp__claude-artifacts__read_artifact | - | - | - | - | - | - | - | 1 (178 B) | 1 |
| PostToolUse:mcp__claude_ai_Claude_Docs__update | - | - | - | - | - | - | - | 1 (96 B) | 1 |
| PostToolUse:mcp__knowledge-search__search_docs | - | 2 (1,027 B) | 4 (2,054 B) | 2 (1,027 B) | - | - | - | 1 (370 B) | 9 |
| PreToolUse:Agent | 3 (615 B) | 25 (5,125 B) | 3 (615 B) | 11 (2,255 B) | 35 (7,175 B) | 9 (1,845 B) | 6 (1,230 B) | 9 (1,845 B) | 101 |
| PreToolUse:Bash | 242 (65,380 B) | 1034 (306,318 B) | 580 (167,283 B) | 617 (180,109 B) | 990 (342,732 B) | 772 (243,796 B) | 482 (139,056 B) | 412 (135,670 B) | 5129 |
| PreToolUse:Edit | 1 (327 B) | 7 (2,289 B) | 2 (654 B) | 2 (654 B) | 3 (981 B) | 5 (1,635 B) | 2 (654 B) | 1 (327 B) | 23 |
| PreToolUse:Monitor | - | - | - | - | 1 (264 B) | - | - | - | 1 |
| PreToolUse:SendMessage | - | 1 (232 B) | - | - | - | - | - | - | 1 |
| PreToolUse:Write | 2 (654 B) | 10 (3,270 B) | 3 (981 B) | 8 (2,616 B) | 9 (2,943 B) | 9 (3,201 B) | 5 (1,635 B) | 2 (654 B) | 48 |
| SessionStart | 7 (35,511 B) | 29 (193,854 B) | 11 (67,264 B) | 19 (123,924 B) | 26 (159,755 B) | 18 (105,549 B) | 14 (82,106 B) | 16 (78,235 B) | 140 |
| UserPromptSubmit | - | 3 (288 B) | 1 (96 B) | 1 (96 B) | 1 (96 B) | 2 (192 B) | - | 1 (96 B) | 9 |


## Test Summary
Result: not yet run by pytest (host rule); 7 tests in tests/tools/test_startup_inventory.py, run by hand as plain calls: 7 ok, 0 failures. ruff clean, mypy clean (copy outside the invalid-package dir).

## Files Changed
- tools/agent-monitoring/startup_inventory.py (new)
- tests/tools/test_startup_inventory.py (new)
- agent-working/tickets/inprogress/TCK-20261220-CONTEXT-STARTUP-INVENTORY.md

## Completion Summary
