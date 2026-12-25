---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-HEADLESS-WORKER-LOG-PRUNING-ROSTER-FIELDS-AND-START-TRIMS
artifact_type: plan
date: 2026-12-25
tags: [process-improvement, agent-monitoring]
---

# Plan

Written by agent-working-planner-u24. Decisions are fixed; where the code goes is yours to choose, in the files the ticket names.

## 1. Prune old run logs
- New command `headless_cli prune-logs [--older-than-days N] [--apply]`; default 14 days; without `--apply` it only lists what it would remove, with sizes.
- For a closed run whose `ended_at` is older than the age, remove everything in its run folder except `run.json` and `report.json`.
- Never touch: an open, stalled or orphaned run; a run folder whose `run.json` cannot be read or has no valid `ended_at`; anything outside the run folder. A symlink inside the folder is unlinked, never followed.
- Only the seat that is the run's `planner` may prune it; others are skipped and counted. Refuse when `HEADLESS_RUN_ID` is set: a worker never prunes.
- Each pruned run adds one line to `pruned.jsonl` in the runs root: time, run id, ticket id, bytes, seat. Check that the code that lists runs ignores that file. A second run finds nothing to do and writes no line.
- No real `--apply` in this ticket: the planner does the first one.

## 2. Roster fields
- Optional `lifetime` (`seat`, the default, or `disposable`) and `phases` (list of phase names) under `placement`, beside `max_sessions`.
- The validator reports `bad-field` for: an unknown `lifetime`; a phase that the headless limits file does not name; `phases` on a role that is not `disposable`; a `disposable` role without phases, or with `max_sessions` below 2 (slot 1 is the long-lived seat).
- No role gets the fields here. `start` does not read them yet. Generated cards must not change.

## 3. Shorter SessionStart for a worker
- When `HEADLESS_RUN_ID` names a run the state root knows, print only the role card, the binding result and any warning that the writer lease was not taken. Leave out the handover note, reread lines, open runs, issues, freshness, transit, disk, graphify and sync lines.
- An unknown run id gives the full text, as today. An interactive seat's text stays byte-identical.
- Measure before and after on the same worker payload, at 4 characters per token, and put both numbers in the ticket.

## 4. `wait --through-quiet`
- With the flag, `stalled` does not end the wait; only `ended_at` or a missing run does. Without it, nothing changes.

## 5. Rule text
Replace the refused-call line of the worker rules with: "A refused command may be repeated only in a form these rules already name. Anything else that is refused: report `blocked`, never work around it."

## 6. Plan folder
Read plan.md and test_plan.md from `stored_artifacts/<ticket>/` first, then `staging_artifacts/<ticket>/`, each file on its own.

## Docs
Update the section "Headless workers" of the cross-session guide: the two new options, the rule, the plan folders. No file path with a line number.

## Order
One commit for items 1 and 4, one for 2, one for 3, one for 5, 6 and the guide. Each with its tests.

## Revert
Revert the PR. Pruned logs do not come back; run records stay.

## Departures (build run)
- Item 1: a closed run with status `stalled` is kept too, the narrower reading of "never touch a stalled run".
- Item 3: the build run's measurement command was refused and was not retried in another form. The planner measured it on 2026-12-25 (startup payload, empty temporary state root, no handover note): before 2547 characters, about 636 tokens; after 1724 characters, about 431 tokens.
- Item 2 (CI fix): the planned words `seat` and `disposable` did not match the two existing readers of `lifetime` (host-queue identity, Stop advisory), and CI caught it. The values are now `long_lived` (default) and `per_ticket`, named once in `roster.py`; section 2 above has the old words.
