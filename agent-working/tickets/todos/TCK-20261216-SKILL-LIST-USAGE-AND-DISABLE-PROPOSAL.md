---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261216-SKILL-LIST-USAGE-AND-DISABLE-PROPOSAL
phase: open
date: 2026-12-16
tags: [skills, agent-monitoring, process-improvement]
---

# TCK-20261216-SKILL-LIST-USAGE-AND-DISABLE-PROPOSAL

## Title
Measure which listed skills seats actually use, and propose which ones to disable

## Status
OPEN

## Tier
standard

## Type
chore

## Priority
P2

## Route
R2

## Estimate
files 4; src 0; layers 0

## Request Summary
Owner decision #1093 7766804582 item 1 (2026-12-16, asked by lead-planner-u24): "file it now". The SEAT-START-CONTEXT plan (b9ea3b83f, investigation) measured a fresh seat at about 61-65k tokens. The skill list is about 30.1k chars (about 10k tokens), the largest part after CLAUDE.md, and it is outside that ticket. Many listed skills (documents, pptx, xlsx, browser, widgets, morning brief and others) come from the user or from plugins, and rpg seats likely never use them. Filed by agent-working-planner-u24.

## Scope
1. A read-only report: one row per skill in a fresh seat's skill list. Each row gives:
   - the source: project `.claude/skills`, user `~/.claude/skills`, a plugin (named), or built-in;
   - the number of characters its entry adds to the list;
   - its uses in the last N days (default 30) across every seat's transcripts on this host, counted in every channel: `Skill` tool calls by skill name, user slash commands (`<command-name>` rows), and skills loaded by workflows or agents where the transcript shows it;
   - the date of its last use, and the seats that used it.
   Reuse the transcript reader in `tools/agent-monitoring/real_token_usage.py` and the existing skill-usage tooling (`skill_usage_metric.py`, the retro's `covered_by_other_channel` from TCK-20260927-RETRO-SKILL-FLAG-BLIND-TO-OTHER-CHANNELS), not a third parser.
2. A disable proposal: the skills with no use in the window. For each, the exact way to disable it (which settings file and key, or plugin toggle) and the characters it saves. Group the proposal by source, so the owner can answer per group.
3. Run it once on u24, and record the table and the proposal in the ticket.

## Out of Scope
Changing any setting, plugin or skill file. Every disable is a settings change and needs its own owner yes through lead-planner-u24 (#1093 7766804582); it is applied after this ticket, never by it. Project skills that are routed by tags (the tag registry) are not proposed for disabling on a zero count alone. Ubuntu's host: optional rerun, not required.

## Acceptance Criteria
1. The report lists every skill in a fresh seat's list, with source, chars, uses, last use and seats. Its total of chars matches the measured skill-list size within 5%.
2. Uses are counted from all three channels. A test covers each channel with a fixture transcript, and a skill used only by slash command is not proposed.
3. The proposal names, for each skill, the exact setting that disables it and the chars it saves, and it changes nothing.
4. The u24 run's table and proposal are in the ticket; the PR states the total proposed saving in chars and tokens.

## Related Tickets
TCK-20261215-SEAT-START-CONTEXT-SHORTER-CLAUDE-MD-AND-HIDDEN-ROLE-CARDS (source measurement), TCK-20260805-SKILL-USAGE-METRIC, TCK-20260810-SKILL-USAGE-RETRO-TRACKING, TCK-20260927-RETRO-SKILL-FLAG-BLIND-TO-OTHER-CHANNELS, TCK-20261212-REAL-TOKEN-USAGE-DROPS-TOOL-USE-ON-LATER-TRANSCRIPT-LINES (#1137). overlap scan: none duplicate (search_docs 12-16: the earlier skill metrics count monitoring rows for the retro, not the start-context cost or disables).

## Related Docs
docs/agent-monitoring/README.md ("Skill Usage Metric"), docs/plans/agent_infrastructure/session_layer_working_process.md.

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20260805-SKILL-USAGE-METRIC/, agent-working/staging_artifacts/TCK-20261215-SEAT-START-CONTEXT-SHORTER-CLAUDE-MD-AND-HIDDEN-ROLE-CARDS/investigation.md (on the seat-start-context branch until it lands).

## Related Code Areas
tools/agent-monitoring/{real_token_usage,skill_usage_metric,generate_retro}.py, tests/tools/.

## Assumptions / Open Questions
- A skill's list entry size is read from the seat's first-message system text, or from its SKILL.md description, whichever the plan shows matches the real list.
- The 30-day window may miss seasonal skills (for example, the retro skill). The proposal lists each skill's last use so the owner can judge.

## Durable state, lifecycle and clocks
N/A: no src change. The report reads transcripts and writes only its output file.

## Problem
Every seat carries about 10k tokens of skill descriptions on every message, and no one knows which skills are used.

## Approach
Count real uses per skill from transcripts, across all channels, and list the unused ones with the exact disable for each, for the owner to decide.

## Revert Path
Revert the PR; nothing else changes.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
