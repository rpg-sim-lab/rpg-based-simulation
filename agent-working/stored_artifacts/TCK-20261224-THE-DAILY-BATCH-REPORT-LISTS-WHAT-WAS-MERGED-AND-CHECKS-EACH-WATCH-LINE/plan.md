---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261224-THE-DAILY-BATCH-REPORT-LISTS-WHAT-WAS-MERGED-AND-CHECKS-EACH-WATCH-LINE
phase: open
date: 2026-12-24
tags: [testing]
---

# Plan (ticket text at 144eef597; fenced lines ignored)

## Answer 1: can events be dropped
Yes from the file the metrics step reads: under queue pressure the recorder samples or drops INFO events, and a full queue drops more.
The recorder's `event_count_by_type` counts every offered event **before** any drop, and `shutdown` does not clear it. So the counts come from
it, not from the file: `rpg_gate_run.RunArtifacts` gets an optional `event_stats` filled from `kernel.event_recorder.get_stats()`. The cell stores
`events` (by type), `rows` (cause-record rows by type; an incomplete record is already refused) and `events_lost` (shed and queue drops), and the
report names a cell with lost events. A cell without `events` is "not read".

## Answer 2: where the carried list lives
In summary.json, as you propose, with one change: read it from the **newest earlier batch**, not the last good one. The last good batch does not move
while batches are red, so ages would stand still. The merge range still starts at the last good batch. summary.json holds `watch.open`
(PR, line, age) and `watch.done`, so a line already settled does not return while its PR is still in the range.

## Changes
1. New `nightly_batch_watch.py` (standard library): read lines (HTML comments and code fences removed, optional list marker, `Watch:`), parse,
   judge per world, carry, render. PR text: one line, cut to 200 characters, inside a code span with backticks removed.
2. `nightly_batch_runs.py`: `pull_body(n)` beside the existing GitHub calls; range and PR numbers ("(#n)" in the subject); report section.
3. `simq_nightly.merge_range`: a `scope` argument, default unchanged; the batch passes src/, data/, config/.
4. `nightly_batch_metrics.py` and `rpg_gate_run.py`: the counts above.
5. Workflow, report job only: `pull-requests: read`, `fetch-depth: 0`.
6. Runbook; tests in `tests/unit/tools/test_nightly_batch_watch.py` (six results, malformed, failed read, not read, carry sequences, old summary).

## Readings to confirm
- A name is known if a cell or the reference counted it, or it is a string literal in src/ (there is no event registry). Weakness: a mistyped name
  equal to some other literal reads "never happened".
- World counts are summed over its seeds. Seen anywhere beats "not read" from another cell.
- A line with no bracket, a malformed line and an unknown name are listed once and not carried: no run can show them.
- `wrong=` without `count=` is malformed; a missing "Wrong if:" is malformed.

## AC1 and AC6
AC1: the list from git on bfb9d6e15..98e397773, names in the ticket. AC6: one real cell by a host kit (rpg-planner approves); size and time stated.

## After plan review and code review (testing-planner)
`wrong=` without `count=` is allowed; "seen and fine" needs every cell read; rows are `record:<kind>`; the name is printed beside "never happened".
An unreadable earlier summary is skipped, and when none can be read no `watch` key is written. A body never read is dropped after 7 batches.
`events` and `rows` stay in the repeat comparison.
