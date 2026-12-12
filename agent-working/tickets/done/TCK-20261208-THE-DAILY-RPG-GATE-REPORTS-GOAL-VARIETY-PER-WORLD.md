---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261208-THE-DAILY-RPG-GATE-REPORTS-GOAL-VARIETY-PER-WORLD
phase: done
date: 2026-12-08
tags: [testing, cognition]
---

# TCK-20261208-THE-DAILY-RPG-GATE-REPORTS-GOAL-VARIETY-PER-WORLD

## Title
The daily RPG gate reports goal variety and cognition metrics per world, and posts only when they change

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 14; src 0; layers 0

## Request Summary
Delivery routes adopted by the owner (#1045 7506452892): effort moves into detection. `rpg-gate-report.yml` already runs daily (cron "23 5"): 3 worlds × 5 seeds × 5000 ticks, one shard per world, invariant checks V1..V8, 13–30 min wall. It does not report what bodies are doing.

`tools/rpg_measure/cognition_metrics.py` (TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE) gives goal time share, survival vs ambition share, variety and directives from a saved replay. It is stdlib-only and byte-deterministic. The gate's `arm_child` runs write no replay chunks.

Lead plan, accepted: one measured dispatch first, under its own S9, before the change is committed.

## Scope
1. Replay output is already on in the gate's runs (see Implementation Notes): keep the runs (`--keep-runs`) and run `cognition_metrics` on the lowest seed's replay inside the shard.
2. The aggregate job diffs each world's `cognition_metrics.json` against a stored baseline json. It posts a comment only when a number changes, through the existing `rpg_gate_issue` path.
3. Report only. The diff is information, never a red, until rpg-planner and the owner set bands from measured spread.
4. Before committing: one `workflow_dispatch` on a branch with replay on, under a short S9. Record the measured extra wall and billed minutes.

## Out of Scope
- Bands or pass lines. They are owner and rpg-planner calls, from measured spread (see TCK-20261206-SINGLE-TRIAL-200T-CORPUS-GRADE-VERDICTS-FLIP-ON-SMALL-TRAJECTORY-CHANGES for the method).
- The 3-world baseline values themselves (rpg-planner's TCK-20261207-A-GOAL-VARIETY-BASELINE-ON-THE-THREE-GATE-WORLDS).
- Any change to `cognition_metrics.py` or the replay writer (RPG observability, rpg-planner). Ask before touching.

## Acceptance Criteria
- [x] AC1: the measured dispatch run id, its extra wall and billed minutes, and the S9 id are recorded here. Estimate before measuring: +5–10 min wall a day, about 15–25 billed min. Measured: run `49039252896`, about 20 s of added steps, at most +1 billed minute per job (Test Summary).
- [x] AC2: with the change, the gate verdicts are unchanged: the dispatch's validity results match main's scheduled run of the same simulation code. Control `49025027723`: 123 validity rows, 0 differ (Test Summary).
- [x] AC3: the aggregate posts only on a changed number (tested with fixture jsons) and never fails the job on a diff. Tests: `tests/unit/tools/test_rpg_gate_cognition.py`.
- [x] AC4: rpg-planner has reviewed the stored baseline's provenance (which run and sha). rpg-planner accepted it 2026-12-13: run `49039252896` on `95e56392d`, simulation code main `f737a204d`, seed 42, 5000 ticks, no `--state`; refresh steps in `tools/test_architecture/rpg_gate_cognition_baseline/README.md`. It is a reference and not a target: one seed per world, no band, survival-heavy on purpose as the "before" picture.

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
- Settled: the stored baseline is this ticket's own dispatch, reviewed by rpg-planner (AC4).
- Open: the day/night change will move the shares a lot (sleep, stabilize, recover), so expect a large diff on the first scheduled run after it merges. rpg-planner asks for a baseline refresh from that run, as a follow-up, sent to rpg-planner again.

## Durable state, lifecycle and clocks
A stored baseline json per world. It is replaced only by a reviewed commit.

## Problem
Behaviour drift such as goal variety or ambition share is invisible between hand reviews.

## Approach
Reuse the daily gate run. Add a replay on one seed and the existing metrics tool, then diff and post only on change.
Covers: every world the gate config runs; a world with no data is reported as such.

## Revert Path
Revert the workflow change. The gate runs as before.

## Implementation Notes
- Taken 2026-12-12 on testing-planner's dispatch, under the owner's exemption from the no-todo-pickup rule (#1093 7647520657). Plan and the two rewordings above approved by testing-planner the same day.
- Rule change since filing (owner 12-10, #1045 7580614369): #1045 is closed, so the run and its decision are recorded in this ticket; "S9 id" means these notes. testing-planner decides the `workflow_dispatch`.
- Source read, confirmed by the dispatch: the gate child builds its Kernel without `no_replay`, and the NORMAL policy allows replay, so every gate run already writes `data/runs/<run_id>/chunk_*.json`; the harness deletes the directory afterwards.
- `rpg_gate_harness.py` and `rpg_gate_run.py` are in `harness_hash`, so neither is edited (an edit would make every gate baseline stale).
- No end state is passed to `cognition_metrics`, so beliefs, known facts and the within-kind spread read "not available".
- The metrics have their own artifact (`rpg-gate-cognition-<world>`); the existing shard artifact is unchanged and no run directory is uploaded.
- A post is made when the set differs from the last posted one (from the baseline while nothing was posted), so a return to the baseline is reported. A world with no data is part of the set: posted once when it stops and once when it comes back. Nothing is posted while any world has no baseline.
- The diff against a stored baseline has not run on GitHub: run `49039252896` had no committed baseline. The first scheduled run after the merge is that check.
- This replaces scope 2's "existing `rpg_gate_issue` path" (testing-planner, 2026-12-12): the gate's tracker is closed whenever the gate has nothing to track (#669), which would drop a change. The posts go to a rolling issue of their own (label `rpg-gate-cognition`), created on the first post and never closed by the tool.

## Test Summary

Final: pass. `run_cognition_rerun.sh` (sha 757e08e4) at `95e56392d`, rc 0, rpg GO 06:16: `test_rpg_gate_cognition.py` 14 passed, mypy 0 new errors, code health OK. CI run `49039252896` matches main's gate on every validity row (AC2); its job is red for the same known rows as main.

Dispatch decision: testing-planner, 2026-12-13 (branch push and dispatch of `rpg-gate-report.yml`; no PR before the baseline commit).

- First run, `run_scope.sh` (sha 585cfaea) r2 at `1ad4e6acf`, not a pass: 4 tests failed at setup (the `_tree` helper wrote into a folder it never made). Fixed by one `mkdir`; no expectation changed. Every other step of that run passed.
- AC1: run `49039252896` at `95e56392d`. Added steps: goal variety 12, 3 and 2 s on the three shards, upload 1 s each, diff under 1 s; about 20 s, under the +5-10 min estimate; at most +1 billed minute per job by rounding. Job totals are not comparable with the control (1507 s, 45 billed min against 3093 s, 77): the control reran its fail rows (report job 1627 s against 31 s).
- AC2: control run `49025027723` (main, `f737a204d`, the main merged into the branch). Harness hash `7e04d52c1b68` in both; 18 gate documents equal apart from `sha`; verdict (red in both), counts (106 pass, 17 fail, 280 stale), reasons and run errors equal; 403 finding rows equal, 123 of them validity rows, apart from the `not_rerun` note the dispatch's 17 fail rows carry because main's report already held them.

## Files Changed

- `tools/test_architecture/rpg_gate_cognition.py` (new)
- `tools/test_architecture/rpg_gate_cognition_baseline/{frontier_living_world,crowded_frontier,urban_political}.json` (new, from run `49039252896`, seed 42)
- `.github/workflows/rpg-gate-report.yml`
- `tests/unit/tools/test_rpg_gate_cognition.py` (new), `tests/static/test_ci_rpg_gate_workflow_shape.py`
- `tools/test_architecture/rpg_gate_cognition_baseline/README.md` (new)
- `docs/plans/test_architecture/reference/rpg_gate_baseline_format.md`

## Completion Summary

The daily gate now measures goal variety on each world's lowest seed, shows it against a stored reference in the job summary, and on main's scheduled runs posts on its own rolling issue only when a number changes. Report only: no band, never red.
