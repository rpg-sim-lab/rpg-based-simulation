---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-MONITORING-ROWS-OUT-OF-GIT
artifact_type: investigation
tags: [process-improvement, agent-monitoring]
---

# Investigation

Read-only inventory by a subagent (grep and targeted reads), then code read while implementing.

- Hook-written kinds are most of the volume: W51 `tools` was 17,395 of 18,721 shard rows.
- CI, `closure_view` and the done-checker read committed runs, events, gate verdicts, working-log shards and closures.
- Every writer of the moved kinds goes through `tools/agent-monitoring/writer.py` (`post_tool_hook`, `manual_actions`,
  `context_size`, `seat_notes`, `reset_boundary`, `boundary`, `guard`, `advisory_once`).
- `generate_retro` rebuilds the shared SQLite index when a source is newer, so the compare command gives it its own.
- `tools/agent_codex_posttool_adapter` writes a bare `tools.jsonl` outside `data/`; it is not mirrored.
