---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261215-SEAT-START-CONTEXT-SHORTER-CLAUDE-MD-AND-HIDDEN-ROLE-CARDS
tags: [process-improvement]
---

# Plan

## Part A: role cards out of the agent list (feasible; investigation section 3)
1. generate_agents.py: AGENT_DIR becomes `tools/sessions/cards`; regenerate; delete the 32 `.claude/agents/session-*.md`. `check_generated` also reports any `.claude/agents/session-*.md`. Description line reworded (no roster to warn any more).
2. launch.py: `build_command` reads the seat's card file, strips the frontmatter and passes `--agents <json>` with that one entry, keeping `--agent`, on fresh start and resume. `agent_file_exists` checks the new path.
3. settings_freshness.py: docstring only if `tools/sessions` already covers the cards; `.claude/agents` stays for the other agent types.
4. Docs: session_layer_working_process.md section 5 (launch line), agent_session_reset_boundaries.md (launch rule: always the launcher; a bare `claude --resume` of a seat warns and loses the card), project_facts.md count row.
5. Tests as in test_plan.md.

Rejected: (a) no committed files, launch.py composes the card at launch: less code, but card text changes would no longer show in PR diffs, and validate/citation checks read the files. (b) dropping `--agent`: brings back the default system prompt. (c) `--plugin-dir`: a plugin's agents are listed like project agents, and nothing is gained over `--agents`.

Rollout: running sessions keep their loaded card. After the merge a seat is started through the launcher; a bare resume works but warns (above). Ubuntu seats use the same launcher.

Before / after: 32 entries, 6.1k chars, about 2k tokens off every message; +1 own entry (about 0.1k). 

## Part B: shorter CLAUDE.md
Text: claude_md_proposed.md. Passage map, coordination group and sizes: claude_md_map.md. The text goes to the owner via the lead before any commit to CLAUDE.md; the lead byte-checks the PR against it (AC2). Ubuntu-owned lines and delivery_process.md edits are coordinated via the lead.

Before / after (estimate): main proposal 34.5k to 30.5k chars, about 1.3k tokens. With the coordination group (needs about 7k chars added to delivery_process.md, ubuntu-owned): 23.2k chars, about 3.8k tokens in all. Both parts together: about 62.5k to 59.3k for a fresh seat without the coordination group, about 56.8k with it.

The saving is smaller than the ticket hoped (about 9k tokens of CLAUDE.md): much of it has no guide copy yet, so it stays inline or must first be added to a guide (map).

Open for the planner: the dropped "Certified Level 1" claim is a meaning change (docs/mechanics/README.md says chapter 05 is partially verified); removals whose target is CLAUDE.md itself (duplicates) against AC1.

## Order
One PR. Part A does not wait for Part B's owner approval: if the text is slow, split and land Part A first (planner's call).

## Scope findings, not planned here
The skill list (30.1k chars, about 10k tokens) is the largest remaining part after the instruction files and is outside this ticket. The role card is loaded twice at start (about 0.5k tokens).

## Files
tools/sessions/{generate_agents,launch}.py, tools/sessions/cards/*.md (32), .claude/agents/session-*.md (deleted), tests/tools (6), 3 docs, CLAUDE.md.
