---
status: historical
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261226-THE-SERVER-HANDS-OUT-A-REVIEW-RECORD-WHILE-IT-IS-BEING-WRITTEN
artifact_type: investigation
date: 2026-12-26
tags: [api-design]
---

# Investigation

- The recorder appends through `RowFile` and flushes per drain, so a second process or thread can read whole lines while the run goes (`docs/observability/review_record.md`); a live file has no footer yet and a killed run never gets one.
- Run reports are served by `src/api/routes/run_reports.py`, behind `require_admission` (API key and a bucket of 30, refill 3/s, per key).
- `sanitize_id` is the run-id check of the history API. It does not guard against links inside the runs folder, so the reader opens without following them.
- `/health` already gives `engine.run_id`, so the server's current run needs no new route.
- Longest line of the one real record looked at: 3.6 KB (header); the committed fixture: 13.7 KB.
- No websocket, format or recorder change is needed.
