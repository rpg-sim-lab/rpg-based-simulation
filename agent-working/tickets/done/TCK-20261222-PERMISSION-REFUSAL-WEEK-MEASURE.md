---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-PERMISSION-REFUSAL-WEEK-MEASURE
phase: done
date: 2026-12-22
tags: [ai, governance, delivery]
---

# TCK-20261222-PERMISSION-REFUSAL-WEEK-MEASURE

## Title
Record permission refusals and owner-only waits for one week (manual_actions `refusal` rows), with backfill and a 12-29 summary

## Status
DONE

## Tier
hotfix

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
Owner decision #1093 7933868484 (2026-12-22, via lead-planner-u24): measure permission refusals for one week before any permission-policy change. It is a speed-up measurement, so it is allowed under the process freeze.

For each refused or owner-only action, record:
- the seat and the host;
- the action type: push, live_install, delete, settings or other;
- the time refused and the time the owner's sentence was typed;
- the wait in minutes.

The source is the Rule A reports (#1093 7933612626) that seats send to their planner and host lead.

On 12-29 the planner sends lead-planner-u24 the counts by type and the wait totals, plus any narrow standing-allow candidate: frequent and low-risk, e.g. feature-branch pushes, never main. No policy change before then; the 12-22 decline of a push allow stands.

## Scope
1. `tools/agent-monitoring/manual_actions.py`: add a `refusal` subcommand.
   - Arguments: `--seat --host --type {push,live_install,delete,settings,other} --refused-at <ISO> [--kind {refused,owner_wait}] [--reported-at <ISO>] [--approved-at <ISO>] [--note <text>]`.
   - It writes one row to the week's `manual_actions.jsonl` with `category: "permission_refusal"`, `source: "refusal"`, the fields, `report_lag_min` (refused to reported; the lag Rule A fixes) when `--reported-at` is given, and `wait_min` (refused to approved) when `--approved-at` is given (lead 12-22).
   - A second call with the same seat, type and refused-at and an `--approved-at` writes a closing row. The summary pairs the rows; nothing is edited in place.
   - `permission_refusal` is NOT added to `CATEGORIES`: those are owner repeated-instruction categories, and `count_by_category` already drops unknown categories, so the session-layer metric is unchanged.
   - `--kind owner_wait` marks an action that was asked and waited for owner approval with no refused call; `--refused-at` then holds the time asked. Default `refused` (lead 12-22: the two are counted separately).
2. A `refusals` subcommand, with refused and owner_wait rows totalled separately: `--since <date>` prints the count per type, the wait total and median per type, and any rows still open.
3. Tests in `tests/tools/` for the write, the pairing, the summary, and that `count_by_category` and the session-layer report are unchanged by refusal rows.
4. Backfill today's rows once the tool lands. The planner supplies the times:
   - u24: the C3b v6 live install, refused 2026-12-22, by agent-working-implementer-u24.
   - ubuntu: rpg-implementer-ubuntu's 8b push, refused 04:52, about a 4 h wait. The ubuntu rows come from the ubuntu lead.

## Out of Scope
- Any permission-policy change, or any edit to `.claude/settings.json`.
- A hook that records refusals automatically. That is a later candidate only if the week shows it is worth it.
- `post_close_check.py` and `route.py`, which ubuntu holds (TCK-20261218-PR-BATCHING-REPORT-CHECK).

## Acceptance Criteria
- [x] AC1: `manual_actions.py refusal ...` writes a `permission_refusal` row with every field listed. A later call adds `report_lag_min` and `wait_min`.
- [x] AC2: `manual_actions.py refusals --since 2026-12-22` prints, separately for refused and owner_wait rows, the counts by type, the wait total and median, and the open rows.
- [x] AC3: The session-layer counts are unchanged by refusal rows, shown by a test.
- [x] AC4: Today's u24 row and the ubuntu rows supplied are backfilled. Their times and sources are listed in the ticket.

## Related Tickets
- TCK-20261222-SEAT-COMMS-HOST-RUN-RULE-PER-HOST (carries Rule A, #1093 7933612626).
- TCK-20261004-SESSION-LAYER-M6A-MINIMUM-MEASUREMENT (manual_actions origin).
- TCK-20261219-SEAT-COMMUNICATION-EPIC.

## Related Docs
- `docs/guides/delivery_process.md` ("Refused or owner-only actions", from C3b).

## Related Stored Artifacts
- None.

## Related Code Areas
- `tools/agent-monitoring/manual_actions.py`, `tools/agent-monitoring/session_layer_report.py` (read only), `tests/tools/`.

## Assumptions / Open Questions
- Times are UTC ISO. A row without `--approved-at` stays open and is listed as such on 12-29.

## Durable state, lifecycle and clocks
Append-only monitoring rows in the week shard, closed by `week_close.py` like the other families. The clock is the given ISO times, not the write time.

## Problem
The owner wants evidence before any standing allow: how often seats are refused, for which actions, and how long they wait. Today a refusal is known only to its own window, so the wait goes unmeasured.

## Approach
Add a small `refusal` row type to the existing manual_actions family, with a summary subcommand. Backfill today's rows, then read the summary on 12-29.

## Revert Path
Revert the commit. The refusal rows stay in their shards and are ignored by every reader.

## Implementation Notes
Backfill rows collected by the planner (UTC):
- ubuntu | rpg-implementer-ubuntu | push (git push of 8b, with a PR-body render step in the same command) | refused 2026-12-21T21:52:03Z | reported 2026-12-22T01:49:20Z (3h57m, before Rule A) | approved: pending at 02:10Z. Source: the ubuntu lead's transcript scan, via lead-planner-u24.
- u24 | agent-working-implementer-u24 | live_install (C3b v6 into /mnt/data2/rpg-measure/lib) | refused 2026-12-22T01:52:04Z | reported 2026-12-22T01:54:07Z | approved 2026-12-22T02:02:29Z (owner typed the sentence). Source: the implementer.
- OWNER WAIT, not a refusal: ubuntu | push of aw-monitoring-week-close 23033d812 | asked 2026-12-22T02:21Z | approved and pushed 2026-12-22T03:23Z (62 min). Source: the ubuntu lead, via lead-planner-u24. Record with `--kind owner_wait`.
- ubuntu | rpg-planner-ubuntu | push (push and PR creation, branch rpg-ubuntu-simq-urban-political-stale-anchors) | refused 2026-12-22T03:57:01Z by auto mode | reported: time not given | approved 2026-12-22T04:11:02Z (14 min; asked in that seat's own window). Source: the ubuntu lead, via lead-planner-u24.

Backfilled 2026-12-22 with `manual_actions.py refusal` (rows in `agent-working/agent-monitoring/data/2026-W52/manual_actions.jsonl`): the four above, with the times and sources as listed. The 8b push row is open (no approval time known).

## Test Summary
- `rpg_light.sh` run of `tests/tools/test_manual_actions_refusals.py` and `tests/tools/test_session_layer_measures.py`: 62 passed (after the planner review fix: a close without `--kind` keeps the first row's kind; test added).
- `manual_actions.py refusals --since 2026-12-21`: refused push 2 (wait 14.0 min closed, 1 open), live_install 1 (10.4 min); owner_wait push 1 (62.0 min).

## Files Changed
- `tools/agent-monitoring/manual_actions.py`
- `tests/tools/test_manual_actions_refusals.py`
- `docs/agent-monitoring/schema.md`

## Completion Summary
`refusal` and `refusals` subcommands added; four backfill rows recorded. The 12-29 summary is the planner's. A `--since 2026-12-22` summary excludes the 8b row (refused 12-21 21:52Z); use `--since 2026-12-21` to include it.
