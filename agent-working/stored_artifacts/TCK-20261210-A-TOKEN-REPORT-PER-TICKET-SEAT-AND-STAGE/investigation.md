---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261210-A-TOKEN-REPORT-PER-TICKET-SEAT-AND-STAGE
artifact_type: investigation
tags: [delivery, process-improvement]
---

# Investigation: TCK-20261210-A-TOKEN-REPORT-PER-TICKET-SEAT-AND-STAGE

Method: read-only structural probes of the local transcripts (7 days to 2026-12-12 14:36, windowed by
record timestamp), printing counts, key names and ids only. Probes: /mnt/data2/tmp-u24/token_report/probe*.py.

## Existing tool
`tools/agent-monitoring/real_token_usage.py` (TCK-20260921-REAL-TOKEN-TELEMETRY) already reads the same
transcripts, by day, model, session, branch and tool. It keeps no turn, so it cannot give trigger, stage,
ticket or PR. Reuse: its transcript root and file walk. Its record parser is not reusable here.

Defect found in it: it dedupes by request and keeps only the first line's content blocks. In this window
10403 of 15199 `tool_use` blocks (68%) are on later lines, so its tool and Bash-family attribution misses them.
Its token totals are not affected.

## Record format, confirmed on real files
- 22 main and 15 subagent files. Assistant rows carry `message.id`, `requestId`, `message.usage`
  (`input_tokens`, `output_tokens`, `cache_creation_input_tokens`, `cache_read_input_tokens`), `timestamp`,
  `gitBranch`, `message.content[]`.
- 28354 usage lines, 16989 message ids, 9448 ids on more than one line. Usage is identical on every line of an
  id (0 differ), so first-line counting is exact. 0 ids appear in two files; `requestId` is 1:1 with `message.id`.
- Turn openers: user rows that are not tool results, with `turnOrigin` = peer 3459, task_notification 238,
  human 104, scheduled 8, system 3 (`origin.kind` is an older sibling field).
- Peer messages also arrive inside a running turn as `attachment` rows of type `queued_command`
  (997 peer, 68 task-notification, 10 human). The baseline trace ignores them.
- Seat name: `agent-name` and `custom-title` rows; 22 of 22 main files have both, none changes name.
  Subagent files sit under `<project>/<sessionId>/subagents/`.
- `pr-link` rows repeat the session's linked PR many times over; they are not per turn, so they are not used.

## Baseline trace
`/mnt/data2/tmp-u24/token_trace.py` (sha256 33bccf3d...) counts once per message id per file. My run at
14:36: 16992 calls, cache-read 4184.2M, fresh input 63.6M, output 10.7M; peer_message 14786 calls, bg_task
1165, user 1032, system 9. This agrees with the ticket as corrected (6103d1328).
It classifies a turn by the text of any non-tool-result user row, so compact summaries and command rows set
the trigger to `user`.

## Limits
Only this host's transcripts exist here; seats on the other host are not counted.
