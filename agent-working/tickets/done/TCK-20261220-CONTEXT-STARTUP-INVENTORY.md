---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-CONTEXT-STARTUP-INVENTORY
phase: done
date: 2026-12-20
tags: [process-improvement, agent-monitoring]
---

# TCK-20261220-CONTEXT-STARTUP-INVENTORY

## Title
Measure each seat role's startup context: first-turn tokens and bytes per source, project-controlled vs platform

## Status
DONE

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
1. [x] Table per role from real transcripts of the last 7 days, with the project vs platform split. 2. [x] Hook-injection counts per hook per day. 3. [x] Labelled estimated where bytes stand in for tokens. 4. [x] Tests on a small fixture transcript.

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
- Fixes asked by agent-working-planner-u24 after the first close: the note heading is matched in both wordings (`Your handover note (` and `Your handover note: `), and the over-the-cap line above it counts as neither card nor note. A SessionStart text that Claude Code cut to a `<persisted-output>` preview is left out of the `role_card` and `handover_note` medians (`-` when a role has no other session) and counted per role; `session_start_hook_total` still counts the preview bytes that were injected.
- A session with two SessionStart rows (3748049d: a cut one at the start, a 9,886 B one after a compaction) is not summed: only rows before the first assistant turn enter the startup figures. The later one is counted in the hook table only.
- Acceptance run repeated on 2026-12-22 after the fixes (read-only, `python3 -B tools/agent-monitoring/startup_inventory.py --days 7 --split-at 2026-12-21T04:46:57Z`, the split being the merge of #1188; replaces the tables of commit a57b09018). "from" is by session start time: a worktree behind main can still run the older hook. The lead turned the 15 claude.ai synced skills off on 2026-12-22 (`syncClaudeAiSkills: false`, #1093 7939178923); `skills_list` medians still include lists read before that change.

Report: startup context inventory, last 7 days

171 main-session transcripts read, 96 sessions started in the window.

### First-turn tokens per role (median per session; real API usage)

| role | sessions | input | cache write | cache read | total |
|---|---|---|---|---|---|
| agent-working-implementer | 6 | 2 | 33,684 | 12,139 | 45,825 |
| agent-working-implementer-u24 | 19 | 2 | 38,986 | 20,002 | 58,901 |
| agent-working-planner-u24 | 9 | 2 | 37,670 | 19,894 | 57,566 |
| lead-planner-u24 | 14 | 2 | 40,183 | 21,893 | 62,076 |
| rpg-designer | 1 | 2 | 39,691 | 19,857 | 59,550 |
| rpg-implementer | 11 | 2 | 42,135 | 20,000 | 62,137 |
| rpg-planner | 21 | 2 | 39,628 | 19,878 | 59,230 |
| testing-designer | 1 | 2 | 58,263 | 0 | 58,265 |
| testing-implementer | 9 | 2 | 40,247 | 19,179 | 58,504 |
| testing-planner | 5 | 2 | 37,542 | 19,789 | 57,333 |

### Startup bytes per role (median per session; ESTIMATED bytes, not tokens)

| role | claude_md [project] | user_claude_md_and_memory [user] | session_start_hook_total [project] | role_card [project] | handover_note [project] | rules_in_force [project] | skills_list [project] | agent_list [project] | platform_other [platform] | project total | user | platform |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| agent-working-implementer | 29,802 | 12,276 | 2,591 | 1,555 | 304 | 0 | 25,517 | 8,929 | 8,876 | 66,107 | 12,276 | 8,876 |
| agent-working-implementer-u24 | 29,873 | 12,093 | 6,909 | 1,958 | 4,243 | 869 | 26,795 | 9,815 | 15,887 | 73,553 | 12,093 | 15,887 |
| agent-working-planner-u24 | 30,988 | 12,093 | 2,325 | 1,878 | 6,503 | 1,541 | 26,795 | 9,815 | 16,682 | 77,520 | 12,093 | 16,682 |
| lead-planner-u24 | 29,873 | 12,276 | 7,102 | 1,917 | 4,643 | 2,386 | 26,795 | 9,815 | 18,488 | 75,429 | 12,276 | 18,488 |
| rpg-designer | 31,352 | 12,093 | 2,099 | - | - | 10,672 | 26,795 | 15,883 | 16,488 | 84,702 | 12,093 | 16,488 |
| rpg-implementer | 33,711 | 11,037 | 6,914 | 1,792 | 4,661 | 2,726 | 26,795 | 15,883 | 16,455 | 85,568 | 11,037 | 16,455 |
| rpg-planner | 30,988 | 11,921 | 7,071 | 1,797 | 4,761 | 6,587 | 26,795 | 9,815 | 15,929 | 80,743 | 11,921 | 15,929 |
| testing-designer | 34,895 | 10,635 | 2,358 | 1,615 | 286 | 0 | 26,795 | 9,811 | 16,415 | 73,402 | 10,635 | 16,415 |
| testing-implementer | 30,988 | 12,276 | 6,906 | 1,588 | 4,768 | 4,689 | 26,795 | 9,639 | 16,208 | 78,467 | 12,276 | 16,208 |
| testing-planner | 30,988 | 11,771 | 2,334 | 1,793 | 7,042 | 0 | 26,795 | 9,815 | 17,957 | 76,433 | 11,771 | 17,957 |

Notes: `session_start_hook_total` contains `role_card` and `handover_note` and is left out of the totals. `rules_in_force` is the first tool result that read it within the opening rows (0 = not read). `project` = the repo controls it; `user` = the user's own ~/.claude files; `platform` = Claude Code itself. The skills and agent lists are project-configured but include built-in entries; bytes are not tokens (about 3-4 bytes per token).

### Cut SessionStart texts per role (left out of the role_card and handover_note medians)

| role | cut before / sessions | cut from / sessions |
|---|---|---|
| agent-working-implementer | 0 / 6 | 0 / 0 |
| agent-working-implementer-u24 | 2 / 12 | 0 / 7 |
| agent-working-planner-u24 | 6 / 7 | 1 / 2 |
| lead-planner-u24 | 6 / 11 | 0 / 3 |
| rpg-designer | 1 / 1 | 0 / 0 |
| rpg-implementer | 0 / 9 | 1 / 2 |
| rpg-planner | 8 / 16 | 0 / 5 |
| testing-designer | 0 / 1 | 0 / 0 |
| testing-implementer | 2 / 7 | 0 / 2 |
| testing-planner | 4 / 5 | 0 / 0 |

### Hook additionalContext injections per hook per day (count, ESTIMATED bytes)

| hook | 2026-12-15 | 2026-12-16 | 2026-12-17 | 2026-12-18 | 2026-12-19 | 2026-12-20 | 2026-12-21 | 2026-12-22 | total |
|---|---|---|---|---|---|---|---|---|---|
| PostToolUse:Agent | - | 2 (1,027 B) | 6 (3,081 B) | - | - | - | - | - | 8 |
| PostToolUse:AskUserQuestion | - | - | - | 1 (370 B) | - | 1 (370 B) | 7 (2,316 B) | - | 9 |
| PostToolUse:Bash | 46 (22,386 B) | 115 (57,000 B) | 184 (88,152 B) | 81 (21,840 B) | 69 (13,700 B) | 238 (56,436 B) | 152 (43,377 B) | 78 (19,915 B) | 963 |
| PostToolUse:Edit | 2 (1,027 B) | - | - | - | - | - | - | - | 2 |
| PostToolUse:ListAgents | - | - | - | - | - | - | 2 (740 B) | - | 2 |
| PostToolUse:Read | - | - | 4 (1,855 B) | - | - | - | - | - | 4 |
| PostToolUse:ReadNotifications | - | - | - | - | 1 (178 B) | - | - | - | 1 |
| PostToolUse:SendMessage | 4 (2,054 B) | 10 (5,135 B) | 26 (13,351 B) | 3 (1,110 B) | - | 8 (2,412 B) | 8 (2,412 B) | 7 (2,316 B) | 66 |
| PostToolUse:TaskStop | - | - | - | 1 (96 B) | - | - | 1 (370 B) | - | 2 |
| PostToolUse:ToolSearch | 2 (1,027 B) | 2 (1,027 B) | 2 (1,027 B) | - | 2 (1,027 B) | 3 (983 B) | - | - | 11 |
| PostToolUse:Write | 2 (1,027 B) | 2 (1,027 B) | - | 1 (96 B) | - | - | - | - | 5 |
| PostToolUse:mcp__claude-artifacts__publish_files | - | - | - | - | - | 1 (96 B) | - | - | 1 |
| PostToolUse:mcp__claude-artifacts__read_artifact | - | - | - | - | - | 1 (178 B) | - | - | 1 |
| PostToolUse:mcp__claude_ai_Claude_Docs__update | - | - | - | - | - | 1 (96 B) | - | - | 1 |
| PostToolUse:mcp__knowledge-search__search_docs | 2 (1,027 B) | 2 (1,027 B) | - | - | - | 1 (370 B) | 1 (370 B) | - | 6 |
| PostToolUseFailure:Bash | - | - | - | - | - | - | 2 (740 B) | - | 2 |
| PreToolUse:Agent | 3 (615 B) | 11 (2,255 B) | 35 (7,175 B) | 9 (1,845 B) | 6 (1,230 B) | 12 (2,460 B) | 1 (205 B) | - | 77 |
| PreToolUse:Bash | 450 (132,963 B) | 617 (180,109 B) | 990 (342,732 B) | 772 (243,796 B) | 482 (139,056 B) | 896 (289,237 B) | 438 (147,254 B) | 247 (88,553 B) | 4892 |
| PreToolUse:Edit | 2 (654 B) | 2 (654 B) | 3 (981 B) | 5 (1,635 B) | 2 (654 B) | 3 (981 B) | 2 (654 B) | - | 19 |
| PreToolUse:Monitor | - | - | 1 (264 B) | - | - | - | - | - | 1 |
| PreToolUse:SendMessage | - | - | - | - | - | - | 1 (211 B) | - | 1 |
| PreToolUse:Write | 3 (981 B) | 8 (2,616 B) | 9 (2,943 B) | 9 (3,201 B) | 5 (1,635 B) | 4 (1,308 B) | 5 (1,635 B) | 4 (1,547 B) | 47 |
| SessionStart | 6 (36,780 B) | 19 (123,924 B) | 26 (159,755 B) | 18 (105,549 B) | 14 (82,106 B) | 33 (156,838 B) | 16 (105,954 B) | 18 (108,511 B) | 150 |
| UserPromptSubmit | 1 (96 B) | 1 (96 B) | 1 (96 B) | 2 (192 B) | - | 2 (192 B) | 2 (192 B) | 2 (192 B) | 11 |

## Test Summary
`rpg_light.sh` run of `tests/tools/test_startup_inventory.py` on 2026-12-22 after the fixes: 10 passed (7 earlier, plus one each for the new note heading, the over-the-cap line and a cut SessionStart). ruff clean.

## Files Changed
- tools/agent-monitoring/startup_inventory.py (new)
- tests/tools/test_startup_inventory.py (new)
- agent-working/tickets/done/TCK-20261220-CONTEXT-STARTUP-INVENTORY.md
- docs/agent-monitoring/README.md

## Completion Summary
Report-only inventory script added; the 7-day run of 2026-12-22 is above. R12 and W1b read their current numbers from it.
