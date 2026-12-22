---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261222-A-NIGHTLY-BATCH-RUN-ON-GITHUB-COMPARES-DEATHS-AND-EXTINCTIONS-FOR-THE-ONE-WEEK-TRIAL
artifact_type: plan
tags: [testing]
---

# Plan (one week's use; no `src/` change, reader unchanged, daily gate unchanged)

## Files
- `.github/workflows/nightly-batch.yml`
- `tools/test_architecture/nightly_batch/config.yaml`: worlds, seeds 42-49, ticks 7200, `baseline_run_ids: []`, `cleared_run_ids: []`. Harness-readable.
- `tools/test_architecture/cause_tally.py`: **shared**, standard library. Death rows -> `[cause, victim, killer, count]`, the `species/culture` name, the check against `cause_record_reader.deaths`. The kit table will load this file by path instead of writing its own.
- `tools/test_architecture/nightly_batch_metrics.py`: `compute`, and `pool` returning nothing.
- `tools/test_architecture/nightly_batch_compare.py`: comparison, rules, report, reference lookup, shard configs.
- `docs/testing/nightly_batch_runbook.md`; tests in `tests/tools/`.

## 1. References
- Each run uploads `nightly-batch-summary` (sha, seeds, per-cell counts), retention 30 days.
- **Last good batch**: the newest scheduled run on main whose summary has every cell measured and either no alarm or its run id in `cleared_run_ids`. An alarmed night never becomes the reference by itself.
- **Baseline**: `baseline_run_ids` in the config (a list, so that 16 seeds can be one side). Set and moved by a one-line PR, which is the written record. Until set, the report says "no baseline".
- **Skip rule**: scheduled runs skip when `git diff <sha of newest completed batch> HEAD -- src data config` is empty.
- A dispatch takes `ref`, `seeds` and optional `reference_run_ids`; its summary is never picked up as last good.
- A missing or expired reference artifact reads "no reference", red.
- Commits measured by a dispatch must contain this tool (all merges after it do); no overlay of tools onto old commits.

## 2. Running before the merge
A temporary `push: branches: [testing-nightly-batch]` trigger. First run with a temporary override (1 seed, 500 ticks) to shake out the workflow; then the full batch; then `gh run rerun` of that run for the repeat on the same commit (summary downloaded first; uploads use `overwrite`). The trigger and override are removed before the PR is ready, and a test asserts the workflow has no `push` trigger.

## 3. Person count
The metrics module reads every species in the content and takes those with the trade trait (`TRADES_TRAIT`, what `is_person` reads). A record species not in the content makes the cell not measured. Two checks in every cell: for each entity in the final state, `is_person(entity)` equals the species answer; each attack row's person flags agree.

## 4. Body-days
A body lives from its `body` row's tick (0 when that tick is 1, i.e. present at the start) to its first death row (`REMOVED` also ends it, and is not a death), else to the last tick. Summed as integer ticks; printed as days using the calendar's ticks per day from data. A footer with `unknown_deaths > 0` makes the cell not measured. A body born at tick 1 would be counted one tick long; accepted.

Per cell also: deaths by cause, victim, killer; bodies alive and body-ticks per species; species present at the start with no body left; person-on-person kill pairs; a person eating from or looting food off a person's body (two separate counts); final state hash.

## 5. Hard-law break
The module reads `hard_law_violations.jsonl` from the run directory: count by law and severity, with first tick and entity. Any ERROR turns the report red and is listed with its cell. It refuses (not measured) when the observability mode is OFF, so that no file never reads as no break by mistake. A CI test plants a violation in a real kernel run and expects it in the cell.

## 6. Shards and time
6 shards: 3 worlds x 2 halves of the seed set, `--workers 2`, each with a generated config (the harness has no seed filter; its `harness_hash` is not used here). Estimate, not measured: 5-8 min per cell on a runner, so **15-20 min per shard plus 3 min setup**, job timeout 90 min. Runs before the merge: 1 smoke (3 cells), 1 full batch (24), 1 repeat (24) = 51 cells.
Schedule `17 17 * * *` UTC (00:17 local), clear of the other schedules; GitHub may start it hours late.

## Comparison rules (decisions for testing-planner)
- Extinction: in one world, a species is lost in a share of seeds at least 5/8 higher than in the reference. With 8 v 8 that is 5 more seeds; with 8 v 16 the shares are compared.
- Deaths: per world, one-sided 1% Student t-test with pooled variance on people's deaths (up) and person-days (down); the t value is computed in the standard library. Unpaired by seed.
- **Zero spread on both sides**: equal means, no alarm; any worse mean, alarm (the test's limit). Say if you want a minimum difference instead.
- A not-measured cell: red, and that world is not judged. Never 0, never a survivor.
- Red also: a person eating from a person's body, a new person-on-person pair, a hard-law ERROR. Changed hashes are listed, not red (the report cannot know what a PR declared).

## Acceptance map
AC1: run 2. AC2: the rerun. AC3, AC4: tests. AC5: test over every species. AC6: `cause_tally` check in every cell. AC7: the spread table in the report. AC8: no gate file touched.

## Approved changes (testing-planner, 2026-12-22; these override the text above)
Rulings: zero spread with a worse mean alarms; a species lost is a share up by 5/8 or more; changed hashes are listed, not red (the planner compares with PR bodies).
1. A dispatch input marks a run as a batch (early batch at 3 behaviour merges): accepted only for a commit on main with the config's own seeds. It then counts for last good and the skip rule. Repeats and searches never do.
2. `cleared_run_ids` is a map from the cleared run to its fresh-seed run; the last-good side loads both. Tested, as is the baseline list.
3. A new person-on-person pair is one seen in neither last good nor baseline.
4. If the first full batch shows a hard-law ERROR, a person eating from a person's body, or cells with unknown deaths: stop, send the planner the cells.
5. All shard documents carry the one asked-for sha, else red. The sha comes from the documents, never from the run's headSha.
Repeat on one commit: every cell's counts and final hash compared; a difference goes to the planner with both hashes, both artifacts kept, no third run.
