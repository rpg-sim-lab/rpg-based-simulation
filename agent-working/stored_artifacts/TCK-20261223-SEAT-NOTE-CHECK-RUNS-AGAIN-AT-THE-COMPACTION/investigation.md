---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-SEAT-NOTE-CHECK-RUNS-AGAIN-AT-THE-COMPACTION
artifact_type: investigation
phase: done
date: 2026-12-25
tags: [process-improvement, agent-monitoring]
---

# Investigation: the note check runs again at the compaction

Measured 2026-12-25 on u24, read only, with scratch scripts that print times, sizes and counts and no message text. Source: the `precompact` rows in the monitoring data and the transcripts of the same sessions on this host (92 compactions that have an earlier `precompact` row). Ubuntu seats' transcripts are not on this host.

## The defect
- The gap between the `precompact` row and the compaction is 0.5 to about 150 minutes, wider than the 5 to 34 the ticket names. Only five of the 92 compactions had a dispatch sent inside the gap (8 dispatches). Commits in the gap were not counted.
- `compact_reconcile_line` (SessionStart, `source: compact`) checks only the "older than the rules page" flag, so nothing after the compaction compares the note with the seat's activity.

## Does `last_activity` still see earlier dispatches after a compaction?
Yes for dispatches made in the gap; not always for older ones.
- The session keeps its id and its transcript file: 694 of the 696 `compact` rows in the binding history have a transcript named after the session and an earlier binding of the same session. The compaction appends a boundary row; earlier rows stay.
- For each of the 92 compactions the transcript was cut just before the first assistant row after the boundary, the longest the file can be when SessionStart runs. All gap dispatches lie inside the last 2 MiB. The gap is at most 495 KB, and at most 658 KB follows the boundary.
- 23 of the 92 had any earlier dispatch in the transcript. With the 2 MiB tail the newest one was read back exactly in 9 and lay outside the tail in 14. One stretch between compactions is about 2 MB, so 2 MiB covers less than one stretch.
- Consequence for the second check: a dispatch just inside the tail at `PreCompact` can be outside it at SessionStart. The row would then go from `stale` to `current` with the note untouched. That is possible by the sizes above; no case was looked for.
- Outside the tail by tail size: 2 MiB 14, 4 MiB 10, 8 MiB 8, 16 MiB 4 (of 23). Read time on the largest transcript here (171 MB): 4, not measured, 16 and 26 ms.

## Idle seat
- Rows with a compaction after about 54.5 idle minutes show the check 0.5 to 0.7 minutes before it (testing-planner 12-22 19:36Z and 12-24 21:09Z, rpg-implementer-2 12-24 11:42Z, testing-implementer-2 12-24 11:44Z, rpg-implementer 12-24 21:59Z and 12-25 00:28Z). The summary took 30 to 40 s (`durationMs`), against about 30 ms when it was precomputed.
- Nothing happens between the two checks, so both read the same note, commit and dispatch and give the same state, provided the tail does not lose the dispatch (above) and the rules page has not changed on `origin/main` in between. If the page changed, `stale` is the right answer.
- The check depends on file times and activity times, not on the time of the check, so running it twice in a minute cannot by itself change the result.

## Where the check runs and what it costs
- `bind()` calls `compact_reconcile_line` after the card and the note are composed. The function catches every exception. `append_row` catches its own.
- The role hook took 472 ms (median) and 4.7 s (longest) in the 92 compactions. Its settings entry sets no timeout.
- The whole check (rules page, own commit, transcript, note) took 21 to 41 ms in five in-process runs; `load_page` is 11 to 26 ms of that and already runs today. The new part is about 10 ms, about 25 ms with an 8 MiB tail.

## Other findings
- The existing test file for this line uses `agent-working-implementer-u24` as its seat. Since #1343 that is a listed seat, and two of its tests expect silence for a missing note and for a note without a `Reconciled against:` line. Those stay true only for a seat outside the list, so the test seat must change.
- `context_pilot_report.py` counts every `precompact` row by seat, state and reasons. A second row per compaction would double its counts unless it separates them.
- `PreCompact` is wired for `auto` only. SessionStart also runs after a manual `/compact`, so such a compaction gets an after-row with no earlier row.
- On `compact`, `start_lines` already prints one "your note is stale" line per rules flag. The extended line repeats those reasons, as the present line does.
- Known limit, unchanged: `_last_own_commit` reads the reflog of the worktree the session runs in. A seat that commits in another worktree while its session stays in the seat tree is not seen, by either check. This ticket's own work is such a case.
