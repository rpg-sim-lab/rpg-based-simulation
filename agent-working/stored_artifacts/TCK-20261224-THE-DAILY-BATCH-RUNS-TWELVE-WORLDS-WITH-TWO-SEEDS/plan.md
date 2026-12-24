---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261224-THE-DAILY-BATCH-RUNS-TWELVE-WORLDS-WITH-TWO-SEEDS
date: 2026-12-24
tags: [testing]
---

# Plan: the daily batch, 12 worlds x 2 seeds

1. **Config.** 12 worlds, seeds 42 and 43. Remove `baseline_run_ids`, `cleared_run_ids`, `trial_text_figures`. New
   `known_losses: {world: ticket}`.
2. **Job split.** `shard_matrix`: one job per world with all its seeds (12 jobs, `--workers 2`, so both cells run side by side). The `half`
   key leaves the job and artifact names.
3. **Alarms** (`nightly_batch_compare.py`). Remove the extinction rule, the death and person-days t-test, their helpers and the spread
   table. Keep: a person eating from a person's body, and hard-law ERROR (it exists today; ticket 2 takes it over).
4. **Crash against not run.** A cell with a `no-data` document is an alarm that names the harness `reason` (`run_error`, `metric_error`,
   `harness_error`). A cell with no document reads "not run", is red, is not an alarm, and no count is shown for it.
5. **Lists.** One table, a row per world and seed: people's deaths, all deaths, person-days, species with no body left, wall seconds (from
   the harness `.cost.json`, for criterion 1), and the world's known-loss ticket. A world alive or dead is listed the same way; nothing is
   flagged from these columns.
6. **Kept.** Comparison with the last good batch (changed hashes, new person pairs, merges link), the manual `reference_run_ids` input, the
   skip-if-unchanged rule, the `repeat` command. Last good = newest compared batch with every cell run and no alarm.
7. **Docs.** Runbook rewritten for the daily batch (no baseline, no clearing procedure); `standard_behaviour_kit.md` lines 14 and 83 and
   `behaviour_kit/default.yaml` line 18 state that 8024911069 replaced 7709730784.
8. **Tests.** Rewrite the three `test_nightly_batch_*` files to match: a large death rise raises no alarm (control: an eaten person does),
   a `no-data` cell alarms, a missing cell reads "not run", no job has one seed with an idle worker.
9. **Dispatch.** After CI: one dispatch on the branch, not a batch. Run times and survivors go to you and into the ticket.

## Questions
- Which ticket goes beside each of the four known-loss worlds? I find `crowded_frontier` and `frontier_living_world` in
  TCK-20261219-GOBLINS-AND-SMALL-PLANT-EATERS..., `crowded_frontier` in TCK-20261214-RESTED-ORCS..., and none for `urban_political` or
  `highland_traverse` in the listed tickets.
- `behaviour_kit/default.yaml` still runs `@slow`. I only correct the comment unless you want the marker changed.
