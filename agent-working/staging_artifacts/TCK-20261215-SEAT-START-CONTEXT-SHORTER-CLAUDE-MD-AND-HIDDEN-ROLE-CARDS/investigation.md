---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261215-SEAT-START-CONTEXT-SHORTER-CLAUDE-MD-AND-HIDDEN-ROLE-CARDS
tags: [process-improvement]
---

# Investigation

## 1. Baseline: first-message context of a fresh seat
Method: first assistant row of each main-checkout/worktree transcript, input + cache_read + cache_creation; script over ~/.claude/projects/*rpg-based-simulation*.

| start (UTC) | seat | tokens |
|---|---|---|
| 12-16 08:29 | rpg-implementer | 62548 |
| 12-16 07:20 | rpg-planner | 62384 |
| 12-16 03:20 | rpg-implementer | 60861 |
| 12-15 15:28 | rpg-planner | 62521 |
| 12-14 starts (several) | implementers, planners | 63-65k |

The ticket's 64-69k predates the lead's MEMORY.md prune. Claude Code 2.1.346/347.

## 2. Breakdown (rpg-implementer, transcript bd43c37b; characters of the start attachments)
| part | chars | note |
|---|---|---|
| instruction files | 43.8k (45.5k as stored) | project CLAUDE.md 33.6k, MEMORY.md 10.0k, user CLAUDE.md 0.2k |
| skill list | 30.1k | not in this ticket |
| agent list | 17.6k (entries 15.6k) | 55 entries; 32 are `session-*`, 6.1k chars |
| SessionStart hook text | 9.0k | includes the role card and the handover note (a second `hook_success` row records the same output; counted once) |
| deferred tool names | 7.6k | |
| MCP instructions | 5.6k | |
| session context and the rest | about 4k | |

System prompt and loaded tool schemas are not in the transcript; they are the remainder (roughly 25k tokens).
Token conversion used below: about 3 characters per token. It is an estimate: comparing a start without agent, skill, tool and MCP lists (testing-planner, 44.3k) with full starts gives about 3.1, and that comparison includes tool schemas.

The ticket says "about 30 of 48" agent types are cards: it is 32 of 55, and they are only 6.1k of the 15.6k chars of agent entries.

## 3. Loading a card without `.claude/agents` (probed on 2.1.347, scratch folder, model haiku, headless)
`claude --agents '{"session-x":{"description":..,"prompt":..[,"tools":[..]]}}' --agent session-x`

| probe | result |
|---|---|
| card passed inline | the session answers with the card's marker |
| SessionStart hook payload | `agent_type` = `session-probe-seat`, `source` = startup (resolve.py and guard.py keep working) |
| `tools` in the JSON with `--agent` | the main session has only that tool (Read) |
| its own agent list | the passed agent is listed (1 entry); it is on disk nowhere, so no other session can list it |
| `--resume` with `--agents` + `--agent` | card present |
| `--resume` without them | warning "was running agent ... no longer available", continues with the DEFAULT system prompt and no tool limit |
| `--agent session-x` with no definition | error "not found", the session does not start |

Not probed: the interactive (not `-p`) launch. `--help` says `--agents` takes JSON, or a file only with `--print`, so the launcher passes inline JSON. AC3's one real launch covers it.

`--agent` must stay: the card is the main session's system prompt in place of the default one. Dropping it and relying on the hook's copy of the card would add the default prompt. The card therefore appears twice at start (system prompt and hook text, about 0.5k tokens); left as is, a behaviour question of its own.

No seat card has a `tools:` line today, so the resume-without case loses no tool limit today; the SessionStart hook still injects the card text.

## 4. What reads the card files
generate_agents.py (writes and `--check`), validate.py (`generated-drift`), launch.py (`agent_file_exists`, `build_command`), settings_freshness.py (compares `.claude/agents` with origin/main; `tools/sessions` is already in SESSION_CODE_PATHS), tests/tools test_session_{agent_generator,launch,u24_twins,host_lead,settings_freshness,card_citations}.py, docs/plans/agent_infrastructure/session_layer_working_process.md, docs/architecture/project_facts.md (count row).
`claude --agent session-<role>` typed without the launcher stops working.

## 5. CLAUDE.md
See claude_md_map.md.
