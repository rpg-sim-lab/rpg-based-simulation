---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261215-SEAT-START-CONTEXT-SHORTER-CLAUDE-MD-AND-HIDDEN-ROLE-CARDS
tags: [process-improvement]
---

# Test plan
No pytest in the plan stage; at implementation the tests run on the PR's CI.

- Generator: output goes to tools/sessions/cards/, byte-stable; `--check` flags a missing, edited or stray card there AND any `session-*.md` left in `.claude/agents` (stops them coming back).
- Launcher: `build_command` passes `--agents` with exactly one entry (that seat), prompt = card body without frontmatter, `tools` carried when the role has it, `--agent session-<role>`, and the same on `--resume`; a missing card file exits with the "run generate_agents" message.
- A prompt with quotes, backticks and newlines round-trips through the JSON (argv list, no shell).
- Freshness: a worktree whose cards differ from origin/main is reported.
- Existing session tests updated to the new path (six files listed in investigation section 4).
- CLAUDE.md part: the tests that read CLAUDE.md (claude_md_map.md) stay green; validate_frontmatter unaffected.
- One real launch (AC3), by the owner or with his yes: a seat started by launch.py shows its card, `agent_type` reaches the hook, and its agent list has no other `session-*`. Then the after number: first assistant row of that transcript (AC4).
