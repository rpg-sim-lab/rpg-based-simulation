---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-CONTEXT-PILOT-LIVE-COMPACTION-CHECK-AND-REPORT
artifact_type: plan
phase: inprogress
date: 2026-12-22
tags: [process-improvement]
---

# Plan: CONTEXT-PILOT live check and report

## 1. Script

`tools/agent-monitoring/context_pilot_report.py`, committed. There because it sits beside `token_report.py` and `real_token_usage.py`, reuses their transcript finder, is tested in `tests/tools/`, and the report must be rerunnable after the study folder in `/mnt/data2` is gone. Read-only: stdout, plus `--json PATH` if given.

Arguments: `--since` (default `2026-12-22T09:58:00Z`), `--until` (default now), `--seats` (default `testing-planner,testing-implementer`), `--context-seats` (default `testing-implementer-2`), `--transcripts`, `--repo-root`, `--json`.

## 2. Measures

A seat is matched by the exact `agent-name` of the transcript. Request rows follow the ticket: one per `requestId` (else message id), no `isSidechain`, no context 0, its ITE weights.

| Output | Rule |
|---|---|
| compactions per seat | `compact_boundary` rows in the window |
| idle or window-triggered | idle when the gap from the previous assistant row is 45 minutes or more |
| `preTokens` | from `compactMetadata`; for window-triggered, shown as the difference from 250k and from 283k |
| ITE: before | requests from the first one at or over 250k (in the segment since the previous boundary) to the boundary; 0 when none crossed |
| ITE: compaction call | estimated (section 3), shown as its own column |
| ITE: after | see section 4 |
| mid-ticket | a run record with the same `session_id` contains the boundary time; printed as `mid-ticket <id>` or `no run record`, for the hand check against dispatch messages |
| `precompact` rows | counted by `state` and `reasons`, from every worktree's and the main checkout's `data/*/*precompact.jsonl`, deduplicated |
| `/clear` baseline | the study's 0.55M (0.32M + 0.23M), printed as the constant it is |

Every window-triggered compaction with trigger `auto` is compared with `/clear` and counted in the totals, with "before" 0 when it never crossed 250k (the 283k window can fire just under it); how many never crossed is printed. Idle ones and trigger `manual` replace no `/clear`: listed apart. With no window-triggered one by the end date, the report says the question is unanswered.

The table also prints pilot totals, the window end condition (10 compactions or 2026-12-29T10:00Z), and `testing-implementer-2` apart.

## 3. Compaction call estimate

Output = 5 x (characters of the `isCompactSummary` row / 4); only the length is taken. Input = `preTokens` x 0.1 when the cache was warm, x 2 when cold. Warm or cold comes from the last request before the boundary and the gap to the boundary, not from the idle label: a 1h write and a gap under 60 minutes is warm; a 1h write and 60 minutes or more is cold; a 5m write is warm up to 5 minutes and cold after; no 1h/5m split on that request is unknown, and both figures are printed. The case is stated per compaction. The report says this is an estimate and prints totals with and without it.

## 4. Where the after side ends

The requests after the boundary up to the last one that reads the handover note or `rules_in_force.md`, looking at the first 10 requests; at least one. A read is the Read tool, or Bash with `cat`, `head`, `tail` or `sed` (without `-i`) naming the file; a write is not a read. Printed next to it: all of the first 10 requests, as an upper bound. If the comparison with `/clear` differs between the two, the report says so. The `/clear` start-up figure (0.23M) is the study's first turn, a close but not identical definition; the report says so.

## 5. Validation

1. Unit tests on made-up transcripts (`test_plan.md`).
2. Old transcripts with compactions: boundary count and `preTokens` compared with a direct count of the same files.
3. `/clear` side: there is no `sessions.json` in the study folder. `parse.py`'s output, if needed, is written to a folder of this seat's, not the study's. The script's crossing function is run over the study's window (12-12 16h to 12-17); if the study's sessions cannot be selected exactly, that is stated with the numbers obtained. Nothing is tuned towards 0.32M and 11.

## 6. Live check (after the first live compaction)

On the first `compact_boundary` of either seat after 09:58Z: look for the SessionStart attachment after it, then for reads of the note and the rules page in the following requests. Record present or missing for each, and send the planner the result with `preTokens`. About one look a day; no loop. Tell the planner at once if a seat passes 275k with no compaction. Lost open items are testing-planner's to compare; the report quotes the planner's result.

## Not doing

No change to the window, the seats, the hook or settings. No message to the testing seats. No change to `token_report.py`.
