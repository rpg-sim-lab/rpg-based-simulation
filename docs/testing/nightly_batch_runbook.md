---
status: active
layer: testing
authority: P1
audience: developer
---

# Nightly batch runbook (one-week long-run trial)

The trial's rules are in #634 comment 7952322902 (approved on #1093, comment 7952409049). This page is how to work the tool:
`.github/workflows/nightly-batch.yml`, config `tools/test_architecture/nightly_batch/config.yaml`.

## What a run does

3 worlds x 8 seeds x 7,200 ticks. Each cell is compared with the last good batch of main and with the fixed baseline. Red means an alarm, a
cell that was not measured, or a reference that should be there and could not be read. A changed final hash is listed, never red.
The nightly run is skipped when `src/`, `data/` and `config/` are unchanged since the last completed batch. Allow 50 minutes per batch.

## Taking the baseline

After the workflow is on main, take a 16-seed baseline there: one dispatch with `batch` set and the default seeds (42-49), and one dispatch with
seeds 50-57 (not a batch) on the same commit. Put both run ids in `baseline_run_ids` in one PR. The comparison with the last good batch stays
8 seeds against 8.

## Dispatches

| Purpose | `ref` | `seeds` | `batch` | `reference_run_ids` |
|---|---|---|---|---|
| Early batch (3 behaviour merges before the night) | empty | empty | yes | empty |
| Repeat after an alarm, new commit | the alarmed commit | 8 fresh seeds | no | the reference commit's fresh run |
| Repeat after an alarm, reference commit (run this one first) | the reference commit | the same 8 fresh seeds | no | that commit's own batch |
| Changed `urban_political` hash, once on the same commit | the commit | empty | no | the batch that showed it |

Only a commit that contains this tool can be run. A run with `batch` is accepted only from main with the config's seeds and no
`reference_run_ids`.

Runs dispatched from main share one concurrency group, and GitHub keeps only one waiting run there: a third cancels the second. Dispatch the
next run only when the previous one has started, and check that none reads "cancelled". Do not re-run an older batch once a newer one exists:
the re-run uploads its summary again and becomes the newest batch.

To compare two repeats of one commit cell by cell, download both `summary.json` files and run
`python -m tools.test_architecture.nightly_batch_runs repeat first.json second.json`. A cell that differs goes to testing-planner with both
hashes; keep both artifacts and do not run a third time to get a match.

## After the first alarm

1. Run the reference commit, then the alarmed commit, on the same 8 fresh seeds.
2. If the alarm is not confirmed, add `<alarmed run id>: <fresh run id of the alarmed commit>` to `cleared_run_ids`. The alarmed batch then
   counts as last good with all 16 seeds, and both commits keep their 16 seeds in any further look.
3. If it is confirmed, the planner takes over (each merge is then run).

## New person-on-person pairs

A new pair is listed, not a stop (owner decision, #1093 comment 7958564976, for the trial week). The report lists it under "New person pairs
(read by hand)" with world, seed, first tick, killer, victim, cause and count, and stays green. Each morning rpg-planner reads the list and
notes each pair as chance, expected or defect; a defect stops behaviour merges. The link to the merges since the last good batch is at the end
of the report. A person eating a person, a hard-law ERROR, the extinction rule and the deaths rule still alarm.

## Moving the baseline

Only when a confirmed shift is accepted: put both run ids (16 seeds, taken as above) of the commit that contains the shift in
`baseline_run_ids`, in a PR whose body says what moved and who accepted it. testing-planner asks for it; testing-implementer writes it.
Run artifacts are kept 30 days; a baseline run that has expired makes every report red until the list is updated.
