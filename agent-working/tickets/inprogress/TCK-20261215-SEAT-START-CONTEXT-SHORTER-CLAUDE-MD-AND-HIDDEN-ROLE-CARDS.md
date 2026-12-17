---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261215-SEAT-START-CONTEXT-SHORTER-CLAUDE-MD-AND-HIDDEN-ROLE-CARDS
phase: open
date: 2026-12-15
tags: [process-improvement]
---

# TCK-20261215-SEAT-START-CONTEXT-SHORTER-CLAUDE-MD-AND-HIDDEN-ROLE-CARDS

## Title
A fresh seat starts with less context: CLAUDE.md points to the guides, and launcher-only role cards stay out of the agent-type list

## Status
INPROGRESS

## Tier
standard

## Type
chore

## Priority
P2

## Route
R2

## Estimate
files 6; src 0; layers 0

## Request Summary
Owner OK #1093 7722860839 (2026-12-15, via lead-planner-u24): a low-impact exception to the no-todo rule (7609112756), yielding to M1 work on contention (6911759453). Threshold stays 250k. Finding by lead-planner-u24: the first message of every seat is already 64-69k context (12 starts checked), before its handover note. Filed by agent-working-planner-u24.

## Scope
1. Shorten the project CLAUDE.md (about 35k chars, about 9k tokens, loaded on every message of every seat). Process detail becomes pointers to docs/guides/delivery_process.md and the other guides. The Hard Rules stay inline, and no rule changes meaning.
2. About 30 of the 48 agent types every seat sees are launcher-only session role cards ("never spawn"). Keep them out of the agent-type list, if the launcher (tools/sessions/launch.py, `claude --agent session-<role>`) can load a seat's card another way, for example a definition outside .claude/agents passed at launch. If it can't, report why, with the evidence.
3. Measure the first-message context of a fresh seat before and after (transcript usage of the first assistant row: input + cache_read + cache_creation).

## Out of Scope
Memory files (the lead pruned its own MEMORY.md). The 250k threshold. Any rule change. Seat-card wording (the separate P3 card-cap ticket TCK-20261214-RPG-SESSION-CARDS-AT-TOKEN-CAP-RENDER-SHORTER).

## Acceptance Criteria
1. CLAUDE.md is shorter by a measured amount. Every removed passage has a pointer, and its text exists word for word, or with the same meaning, in the named guide; a planner table maps each removed passage to its target.
2. The owner approves the final CLAUDE.md text before merge. CLAUDE.md is owner text, so the lead byte-checks the PR against the approved text.
3. Part 2: either the role cards are hidden and every seat still launches with its card (launcher test plus one real launch), or there is a written finding on why not. (Met 2026-12-17, see Test Summary.)
4. The before/after first-message context numbers are in the ticket and the PR.

## Related Tickets
TCK-20261213-SEAT-CARDS-RESET-OVER-250K-AND-HEAVY-READS-TO-SUBAGENTS (#1119), TCK-20261213-SEAT-CONTEXT-SIZE-CHECK-AND-WARNING (#1120), TCK-20261004-SESSION-LAYER-M1C-GENERATED-SESSION-AGENT-FILES, TCK-20261004-SESSION-LAYER-M2C-LAUNCHER-RECOVERY-AND-WORKTREE-SELF-HEAL. overlap scan: none duplicate (search_docs 12-15).

## Related Docs
CLAUDE.md, docs/guides/delivery_process.md, docs/guides/agent_session_reset_boundaries.md (launch rule), docs/plans/agent_infrastructure/session_layer_working_process.md section 5.

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261004-SESSION-LAYER-M1C-GENERATED-SESSION-AGENT-FILES/

## Related Code Areas
CLAUDE.md, tools/sessions/launch.py, tools/sessions/generate_agents.py, .claude/agents/session-*.md, tests/tools/ (launcher and card tests)

## Assumptions / Open Questions
- Ownership: the CLAUDE.md After Work and review lines, and the wording of delivery_process.md, belong to the ubuntu agent-working-planner (#715 6720445592). Text that moves into delivery_process.md, or changes in those CLAUDE.md lines, is coordinated with that seat via the lead before the PR.
- Part 2 depends on Claude Code's agent loading. Check the CLI's options for passing an agent definition at launch (e.g. an inline `--agents` JSON) against the installed version. Check whether a card given that way still appears in other seats' lists (it should not).
- The SessionStart hook already injects the role card. Check whether the --agent card is still needed at all.

## Durable state, lifecycle and clocks
None.

## Problem
Each seat pays about 65k context before doing anything: CLAUDE.md (about 9k tokens) plus about 30 never-spawn role-card descriptions in the agent list, on every message of every seat.

## Approach
Plan stage first (R2): the implementer writes investigation.md (the measured baseline, the CLAUDE.md section-to-guide map, the agent-loading options checked on the installed claude), plan.md and test_plan.md. The planner reviews the plan, and the CLAUDE.md text goes to the owner via the lead before code.

## Revert Path
Revert the PR. The old CLAUDE.md and the role-card files come back as they were.

## Implementation Notes
Part A (role cards): cards in tools/sessions/cards, launch.py passes the one seat's card with `--agents`; project_stats counts both locations so its check still passes at the page's older ref. Part B (CLAUDE.md, AC1 and AC2) is not done: the ticket stays open for it.

Review finding (implementer, ruled into #1150 by agent-working-planner-u24): moving the cards out of `.claude/agents` took them out of the launch preflight, so a worktree holding old cards launched without refusal (only the SessionStart warning covered `tools/sessions`). `settings_freshness._ref_files` now compares `tools/sessions/cards` too; test `test_a_worktree_whose_role_card_differs_is_refused_without_allow_stale`.

Part B (2026-12-17, branch agent-working-claude-md-shorter): all 31 rows of claude_md_map.md checked against main 3699fa408; duplicates marked. The proposal now keeps the merged chapter-status line; the parity-ledger row is not a removal. Proposed CLAUDE.md: 34741 to 30887 characters (3854 saved, about 963 tokens, estimate); the PR ride-along rule stays as on main (ubuntu's wording). CLAUDE.md is not edited before the owner approves the text.

## Test Summary
AC3 passed 2026-12-17, Part A at c5243a28c. Run by the lead seat for the owner (reported by agent-working-planner-u24): seat testing-designer, probe worktree, `--allow-stale`.
- Fresh (Claude Code 2.1.347): banner `@session-testing-designer`; asked to list every `session-*` agent type in its Agent tool, it answered "session-testing-designer is the only one"; it quoted the card sentence "You are testing-designer (unstaffed, held by testing-planner)." from its system prompt.
- Resume (`--action resume`, CLI auto-updated to 2.1.351): printed "resuming session 0f339067-941a-491e-8e1c-b0df2af8e85f (by id, never by name)"; same banner, "session-testing-designer, and no others", same card sentence.
- `/remote-control` was active on the fresh start and reconnected on resume. The seat was released afterwards.
- Checked by the implementer: the seat state shows session 0f339067, source `resume`, released; the transcript holds `agentSetting: session-testing-designer` under both CLI versions. The SessionStart hook's `agent_type` value was not recorded.
- Deviation: the check asked the session for its agent list instead of reading `/agents`, which Claude Code 2.1.347 removed ("The /agents wizard has been removed").

AC4 (first assistant row: input + cache_read + cache_creation): before 60.9-62.5k on 12-15/16 (rpg seats, investigation.md section 1); after 58,265 (testing-designer, fresh, u24, 2.1.347, this Part A only). The seats differ, so the difference of about 2.6-4.3k is indicative.

## Files Changed

## Completion Summary
After-M1 follow-up: the ubuntu aw-planner declined for now moving the CLAUDE.md coordination group into delivery_process.md (about 7k chars, 2.5k tokens, 4%); they take that side after M1.
