---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-CONTEXT-STARTUP-INVENTORY
artifact_type: investigation
phase: done
date: 2026-12-22
tags: [process-improvement, agent-monitoring]
---

Written at close (2026-12-22), from the ticket and the diff; no such file existed while the work was done.

# Investigation

- `token_report.py` and `real_token_usage.iter_transcript_files` already read the transcripts; the new script reuses them and adds no second attribution path.
- Startup sources are transcript attachments (instructions, SessionStart hook text, skill and agent listings) and the first assistant usage row.
- Not covered: sub-agent transcripts, `/mnt/data2/rpg-wt-*` project dirs, tokens per source (bytes stand in).
