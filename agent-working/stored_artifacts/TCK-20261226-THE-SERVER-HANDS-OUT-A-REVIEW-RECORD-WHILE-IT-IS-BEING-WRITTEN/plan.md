---
status: historical
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261226-THE-SERVER-HANDS-OUT-A-REVIEW-RECORD-WHILE-IT-IS-BEING-WRITTEN
artifact_type: plan
phase: done
date: 2026-12-26
tags: [api-design]
---

# Plan (accepted by rpg-planner-ubuntu, 2026-12-26)


Route: GET /api/v1/observability/history/runs/{run_id}/review-record?offset=0&max_bytes=262144, in run_reports.py (already behind require_admission and the API key). Plain `def`, so file reads run off the event loop. The reading itself is a small pure module in src/observability/reporting (path, chunk, footer), tested without a server.
Answer: the file's own bytes (application/x-ndjson), whole lines only. Headers: X-Next-Offset, X-File-Size, X-Record-State open|closed, X-Close-Reason (shutdown|size_cap), X-Idle-Seconds (now - mtime; how a killed run shows, it never gets a footer), X-Later-Files (review_record_2.jsonl exists; only the first file is served).

Hand-over, world and speed: no new path. The recorder already appends and flushes per drain; the route only reads the file and never touches the engine, kernel or recorder. State cannot change in a pinned run (held by test). On a live unpinned server the reader spends some CPU, and tick time feeds the governor, the same caveat the record itself has; the watched run measures it.

Outside input: run_id through sanitize_id; then the resolved real path must lie under the real runs folder (a symlink is refused); offset and max_bytes are integers with bounds. No file name from outside.
Size: default 256 KiB, at most 1 MiB per answer; one line longer than that is sent whole (header and key rows grow with the world), up to 16 MiB, else an error. The file itself stays under the recorder's size_cap_mb (200). Rate: the existing bucket (30, refill 3/s, per key, shared with the key's other calls); a late reader of 100 MB catches up in about a minute at 1 MiB, 2 a second.
Age: no age limit on serving: a completed run is served as long as its folder exists; retention owns deletion. X-Idle-Seconds lets the page call a silent open file stalled.

Cases: bad id 400. Unknown run 404. Run folder without a record 404, saying how to turn it on (--review-record / OBS_REVIEW_RECORD=1). Empty file (kernel built, no tick yet) 200, empty, open. offset = size 200 empty. offset past size 416. offset not at a line start 400. Finished run: all rows, then closed + reason. World reset: the old file gets its footer (closed), the new run has a new id.
"The run on this server now": no new route; /health already gives engine.run_id and needs no key.

Tests: a real kernel writes while a reader follows offset to offset: joined bytes equal the closed file, no half line ever; each case above; symlink and ../ refused; state hash equal with and without a reader (pinned); the HTTP surface pin gets the one new route. Security review of the route (ticket AC 7).
Design-fit: not triggered: one read route over an existing file; no durable record, no shared mechanism, no new writer.

## The planner's four points for the code
1. State and chunk agree: the size is taken once, the chunk is read up to it, and closed is said only when the footer lies inside it; a reader stops at closed and next offset = size.
2. A half line at the end: 200, no bytes, the same offset.
3. No check/use gap: the run folder and the file are opened from their parent's descriptor without following links.
4. The long-line exception reads one line, never the file, and counts against the admission bucket.
