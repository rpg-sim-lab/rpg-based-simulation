---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261208-THE-DAILY-RPG-GATE-REPORTS-GOAL-VARIETY-PER-WORLD
phase: open
date: 2026-12-08
tags: [testing, cognition]
---

# TCK-20261208-THE-DAILY-RPG-GATE-REPORTS-GOAL-VARIETY-PER-WORLD

## Title
The daily RPG gate reports goal variety and cognition metrics per world, and posts only when they change

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Delivery routes adopted by the owner (#1045 7506452892): effort moves into detection. `rpg-gate-report.yml` already runs daily (cron "23 5"): 3 worlds × 5 seeds × 5000 ticks, one shard per world, invariant checks V1..V8, 13–30 min wall. It does not report what bodies are doing.

`tools/rpg_measure/cognition_metrics.py` (TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE) gives goal time share, survival vs ambition share, variety and directives from a saved replay. It is stdlib-only and byte-deterministic. The gate's `arm_child` runs write no replay chunks.

Lead plan, accepted: one measured dispatch first, under its own S9, before the change is committed.

## Scope
1. Turn on replay output for ONE seed per world in the shard (the lowest seed), then run `cognition_metrics` on it inside the shard.
2. The aggregate job diffs each world's `cognition_metrics.json` against a stored baseline json. It posts a comment only when a number changes, through the existing `rpg_gate_issue` path.
3. Report only. The diff is information, never a red, until rpg-planner and the owner set bands from measured spread.
4. Before committing: one `workflow_dispatch` on a branch with replay on, under a short S9. Record the measured extra wall and billed minutes.

## Out of Scope
- Bands or pass lines. They are owner and rpg-planner calls, from measured spread (see TCK-20261206-SINGLE-TRIAL-200T-CORPUS-GRADE-VERDICTS-FLIP-ON-SMALL-TRAJECTORY-CHANGES for the method).
- The 3-world baseline values themselves (rpg-planner's TCK-20261207-A-GOAL-VARIETY-BASELINE-ON-THE-THREE-GATE-WORLDS).
- Any change to `cognition_metrics.py` or the replay writer (RPG observability, rpg-planner). Ask before touching.

## Acceptance Criteria
- [ ] AC1: the measured dispatch run id, its extra wall and billed minutes, and the S9 id are recorded here. Estimate before measuring: +5–10 min wall a day, about 15–25 billed min.
- [ ] AC2: with replay on, the gate verdicts are unchanged for the same sha (same validity results as a replay-off run).
- [ ] AC3: the aggregate posts only on a changed number (tested with fixture jsons) and never fails the job on a diff.
- [ ] AC4: rpg-planner has reviewed the stored baseline's provenance (which run and sha).

## Related Tickets
- TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE
- TCK-20261207-A-GOAL-VARIETY-BASELINE-ON-THE-THREE-GATE-WORLDS (rpg-planner)
- TCK-20261115-THE-GATE-REPORTS-WHETHER-EACH-WORLDS-OUTCOMES-STAY-IN-THEIR-BANDS

## Related Docs
- `tools/rpg_measure/README.md` (goal-variety section)

## Related Stored Artifacts
- `agent-working/stored_artifacts/TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE/`

## Related Code Areas
- `.github/workflows/rpg-gate-report.yml`
- `tools/test_architecture/rpg_gate_harness.py`, `rpg_gate_issue.py`
- `tools/rpg_measure/cognition_metrics.py` (called, not changed)

## Assumptions / Open Questions
- Replay writing does not change the trajectory (AC2 checks this).
- Waits for rpg-planner's baseline ticket before the stored baseline is chosen.

## Durable state, lifecycle and clocks
A stored baseline json per world. It is replaced only by a reviewed commit.

## Problem
Behaviour drift such as goal variety or ambition share is invisible between hand reviews.

## Approach
Reuse the daily gate run. Add a replay on one seed and the existing metrics tool, then diff and post only on change.

## Revert Path
Revert the workflow change. The gate runs as before.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
