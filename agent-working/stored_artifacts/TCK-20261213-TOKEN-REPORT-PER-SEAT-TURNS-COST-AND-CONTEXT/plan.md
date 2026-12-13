---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261213-TOKEN-REPORT-PER-SEAT-TURNS-COST-AND-CONTEXT
artifact_type: plan
tags: [agent-monitoring, process-improvement]
---

# Plan: TCK-20261213-TOKEN-REPORT-PER-SEAT-TURNS-COST-AND-CONTEXT

Read on main dc6ff05c2. Change is in `tools/agent-monitoring/token_report.py`, its test file and its README section.

## D1. What a turn is
The existing `Turn` object: it starts at a user row that carries a trigger and ends before the next one. A turn is counted only if it holds at least one assistant message with usage. A peer message arriving inside a running turn does not start a new turn (existing behaviour), so it is not counted as woken by a peer.

## D2. Turn-end context
The turn's last assistant message by timestamp (tie: later in the file): `input_tokens + cache_read_input_tokens + cache_creation_input_tokens`. No output tokens. Messages stay deduplicated by `message.id`; repeated lines of one id carry the same three fields.

## D3. Subagents
A file under `subagents/` already gives `turn.is_sub`. Those turns are excluded from turns, peer turns, tokens per turn and context. So that moving reads into subagents does not look like a free saving, the table has one more column: the seat's subagent tokens in the window.

## D4. Per-seat table
Seat = the session name (`scan.seat`), so sessions before and after a `/clear` add up. A name counts as a seat when the roster resolves it (`load_roster`); every other session is one row, `(other sessions)`, so a committed baseline holds no session titles. Columns: turns; peer turns and share; main tokens per turn, median and mean (all four usage fields); turn-end context median, p90 (nearest rank) and max; turns ending at or above 250,000 (count and share); subagent tokens. Plus an `all seats` row.

## D5. Window and compare
A turn belongs to the window that holds its last message. `--compare-at <iso>` (the ticket's "or an equivalent": `--compare-until` reads as a window end) prints each cell as `before / after`, where before is `--days` ending at the cut and after is the cut to `--until`. A turn at the cut is "after". Without it the output gains the single-window table.

## D6. JSON
`--json PATH` writes the dict the table is formatted from, as one line: `{since, until, cut, threshold, windows: {name: {seat: {...raw numbers}}}}`. One line, so it can be stored as `.jsonl` (`.gitignore` drops `stored_artifacts/**/*.json`).

## D7. Baseline
Stored as `agent-working/stored_artifacts/TCK-20261213-TOKEN-REPORT-PER-SEAT-TURNS-COST-AND-CONTEXT/seat_cost_baseline.jsonl` with the printed table beside it as `seat_cost_baseline.md`, window in the ticket. The window is the 7 days to the run, not "to the PR's merge": the merge time is not known before the PR. The same numbers can be rebuilt later with `--until <merge time>` while the transcripts exist.

## Files
token_report.py, tests/tools/test_token_report.py, docs/agent-monitoring/README.md, the ticket and baseline.

## Unresolved Questions
None.
