---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-CONTEXT-PILOT-LIVE-COMPACTION-CHECK-AND-REPORT
artifact_type: investigation
phase: inprogress
date: 2026-12-22
tags: [process-improvement]
---

# Investigation: CONTEXT-PILOT live check and report

Read before writing: the pilot plan and investigation (stored artifacts of TCK-20261217-CONTEXT-PILOT-NOTE-WARNING-AND-COMPACTION-FOR-TESTING-SEATS), `token_report.py`, `real_token_usage.py`, `seat_notes.py`, `session_start_hook.py`, and the study scripts in `/mnt/data2/tmp-u24/ctx_study_2026-12-17/`.

## What the transcripts carry (inspected, no message text read)

- A compaction is a `system` row, `subtype: compact_boundary`, with `compactMetadata`: `trigger`, `preTokens`, `postTokens`, `durationMs`. After it: a `user` row flagged `isCompactSummary`, then attachments.
- **The compaction call itself has no usage row** (checked at three boundaries of one transcript). Its cost must be estimated.
- `trigger` is `auto` on the rows looked at. It does not say idle or window, so the split uses the gap before it, as the ticket says.

## Records

- `precompact` rows: none exist yet on this host (2026-12-22 10:00Z).
- Run records carry `session_id`, `ticket_id`, `start_ts`, `end_ts`: enough for the mid-ticket flag, except the dispatch-message start, which is read by hand.

## Before the pilot window

- No compaction on a pilot seat after 09:58Z yet (scan at about 10:00Z).
- Seats on this host were already compacting before the pilot. One `testing-planner` session has 3 boundaries, `preTokens` 209933, 214358 and 316536, the last at 06:00:05Z. These are outside the window; the report may list them as prior observations, not as pilot results.

## Reuse

- `real_token_usage.iter_transcript_files` finds this repo's transcripts.
- `token_report.py` counts per seat and turn but keeps no order around a boundary and no cache 1h/5m split, so it does not give the ticket's ITE. It is not extended.
