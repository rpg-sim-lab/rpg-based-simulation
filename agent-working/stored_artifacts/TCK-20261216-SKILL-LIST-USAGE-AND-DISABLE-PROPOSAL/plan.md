---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261216-SKILL-LIST-USAGE-AND-DISABLE-PROPOSAL
artifact_type: plan
phase: done
date: 2026-12-22
tags: [skills, agent-monitoring, process-improvement]
---

# Plan

1. `tools/agent-monitoring/skill_list_report.py` (read-only): parse the newest initial `skill_listing`; classify each name by source; scan transcripts once for the three channels, deduplicated by row uuid; print a table and a disable proposal grouped by source.
2. No use in the window means proposed, except tag-routed project skills, listed separately.
3. Disable instructions come from the Claude Code settings docs, checked before they are written; the tool changes nothing.
4. Tests in `tests/tools/` with fixture transcripts, one per channel.
5. One u24 run (`--days 30`); table and proposal into the ticket. Usage text in `docs/agent-monitoring/README.md`.

Transcript prose is never printed or stored: only skill names, dates, seat titles and counts.
