---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261222-A-NIGHTLY-BATCH-RUN-ON-GITHUB-COMPARES-DEATHS-AND-EXTINCTIONS-FOR-THE-ONE-WEEK-TRIAL
phase: done
date: 2026-12-22
tags: [testing]
---

# TCK-20261222-A-NIGHTLY-BATCH-RUN-ON-GITHUB-COMPARES-DEATHS-AND-EXTINCTIONS-FOR-THE-ONE-WEEK-TRIAL

## Title
A nightly batch run on GitHub compares people's deaths and extinctions with the last good batch and a fixed baseline, for the one-week trial

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 8; src 0; layers 0

## Request Summary
Source: owner decision #1093 7952409049 (2026-12-22), question 3: testing-planner may build the workflow for the nightly batch run and the small reader for causes of death; the PR comes to the owner's merge. Trial text: #634 comment 7952322902 (sections 3 and 4 are the contract). The decision is the exception to 7609112756.
Status: OPEN, dispatched by testing-planner. The trial week starts only when this is on main and has produced its baseline, and the lead announces it.

## Scope
1. **A batch workflow of its own** (new file under `.github/workflows/`, own config): crowded_frontier, frontier_living_world, urban_political x 8 seeds x 7,200 ticks, sharded, through `rpg_gate_harness` with its own config. Nightly on main, clear of the other schedules, skipped when no `src/`, `data/` or `config/` file changed since the last completed batch; and by dispatch with a commit and a seed set, so that a repeat on 8 fresh seeds or a search over the merges uses the same path.
2. **A metrics module for the harness** (`--metrics-module`; under `tools/test_architecture/`) that turns each run's cause record into counts: deaths by cause, victim kind and killer kind; bodies alive and body-days lived per kind; each kind present at the start that is gone at the end; people-on-people kill pairs; food taken from a person's body; the final state hash. "People" = every body with the `is_person` property, all kinds together. `REMOVED` rows are not deaths.
3. **A comparison** of one batch with another, given explicitly: the extinction rule and the deaths rule of the trial text, and the lists beside them (deaths and body-days per kind, causes, new people-on-people pairs, changed hashes). It takes any number of seeds per side, so 8 against 16 works. The nightly summary shows it against the last completed batch on main and against the trial-start baseline.
4. **A short runbook** in the docs: what to dispatch after a first alarm, how a cleared alarm keeps all 16 seeds, how the baseline moves after an accepted shift, and who writes it down.

## Out of Scope
- `src/`, the daily RPG gate (`rpg-gate-report.yml`, its config, baselines and known list) and the SimQ nightly.
- `cause_record_reader.py` is rpg-planner's: import it, do not change it.
- Automation of the steps after an alarm. testing-planner dispatches repeats and searches by hand during the week.
- Automatic dispatch at 3 behaviour merges: testing-planner does it by hand.
- Any use as a required PR check.

## Acceptance Criteria
1. One full batch on GitHub is green, with 24 of 24 cells measured. Its wall time per shard and peak memory are written in the ticket.
2. A second batch on the same commit gives equal counts and equal final hashes in every cell. A difference is reported with its cell, not explained away (rpg-planner is tracing a possible one in urban_political).
3. A missing, refused or footer-less cause record, or a cell that did not run, makes the comparison say "not measured" and turns the report red. It never counts as zero deaths or as a survivor.
4. The two rules are tested on made-up counts, on both sides of each threshold: deaths up, body-days down, 8 v 8 and 8 v 16, zero spread, a kind lost in 4 against 5 more seeds.
5. The person count is tested against `is_person` for every species in the content, so a new species cannot drop out silently.
6. The deaths total per cell equals `cause_record_reader deaths` on the same file, `REMOVED` rows set apart.
7. The spread per world of people's deaths and of body-days lived is printed from the first batch, beside the figures in the trial text (5 seeds, 5,000 ticks, an eating group). The trial text requires this.
8. The daily gate's files and `harness_hash` are unchanged.

## Related Tickets
TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES (#1192), TCK-20261222-THE-BEHAVIOUR-KIT-REPORT-LISTS-DEATHS-BY-KILLER-FROM-THE-CAUSE-RECORD (same record, the kit's report)

## Related Docs
docs/observability/cause_record.md, docs/plans/test_architecture/

## Related Stored Artifacts
None.

## Related Code Areas
.github/workflows/rpg-gate-report.yml (pattern only), .github/workflows/simq-nightly.yml (pattern only), tools/test_architecture/rpg_gate_harness.py, tools/test_architecture/rpg_gate_run.py, tools/rpg_measure/cause_record_reader.py

## Assumptions / Open Questions
Checked 2026-12-22 by testing-planner on main 5558e3d30 (read, not run):
- The harness child inherits the environment, so `OBS_CAUSE_RECORD_DIR` reaches each run, and each run writes `cause_record_<run_id>.jsonl`.
- The record's `body` row has species, culture and kind group but **no person flag**; only attack rows have one. The person flag has to come from the species.
- `hunger` rows are samples of living bodies every N ticks; first appearance and death rows give exact lifetimes.
- A workflow file that is not on main yet cannot be started by `workflow_dispatch`. The demo runs before the merge need another trigger on the branch, removed before the PR is ready.
- Peak memory was 406 MB per cell at 5,000 ticks in the daily gate; the cause record has not been tried on GitHub.
Open for the plan: where the "last completed batch" and the baseline are kept (simplest: artifacts found by run id, retained for the whole trial, with the baseline's run id in the config); how a hard-law break shows in the batch.

## Durable state, lifecycle and clocks
None in the simulation. Batch artifacts must outlive the trial week.

## Problem
The one-week trial replaces most per-PR long runs with one batch per night, and nothing on main runs or judges such a batch (`.github/workflows/rpg-gate-report.yml:21` is 5 seeds, 5,000 ticks, without causes or an `is_person` count).

## Approach
Reuse the gate harness with a second config and a metrics module that reads the cause record; add one comparison tool and one workflow.

## Revert Path
Delete the workflow; the daily gate and today's rules are untouched.

## Implementation Notes
Full batch before the merge: GitHub run 51071236167 attempt 1, commit d655b09b9 (temporary push trigger, since removed), 24/24 cells measured, green.
Wall time per shard (minutes): urban_political 9.0 and 8.6, crowded_frontier 17.0 and 16.9, frontier_living_world 25.5 and 43.5; whole run 47 minutes
(plan estimated 15-20 per shard). Per cell 3 to 32 minutes; peak memory 147-343 MB. No hard-law row, no person eating a person, no unknown death;
one cell (crowded_frontier seed 44) has a person looting food from a person's body. Smoke before it: run 51070430801 (500 ticks, seed 42).

## Test Summary
CI `Tests` dispatched on 5a18ddc94 (run 51094642096): green. An earlier dispatch on 208455b43 (run 51091900255) was red: the report crashed with
`KeyError: 'species'` on a cell that was not measured. Fixed, with `test_a_batch_with_nothing_measured_still_reports`.
New tests: `tests/unit/tools/test_nightly_batch_{compare,runs,metrics}.py`. AC2: run 51071236167 attempts 1 and 2 on d655b09b9, 24/24 cells equal.
AC7: the report prints each world's spread and the shift it can catch 4 times in 5 beside the trial text's figures. From the first batch, people's
deaths: crowded_frontier 26%, frontier_living_world 50%, urban_political 71% (text: about 30, 30, 68). AC8: no gate file is in the diff.

Owner decision #1093 7958564976 (2026-12-22): a new people-on-people pair is listed, not a stop; review finding B1 is withdrawn. New pairs
are now read by hand (world, seed, first tick, killer, victim, cause, count), never red; the report links the merges since the last good batch.
Also from review: `batch` with `reference_run_ids` is refused; two runbook lines. Replay of the saved first batch (run 51071236167) against the
before-#1203 batch (run 51091756319): green, one pair listed, crowded_frontier seed 44 `human/merchant_league killed orc/orc_clan` (first tick
and cause "not recorded": those documents have three-item rows).

## Files Changed
.github/workflows/nightly-batch.yml; tools/test_architecture/{cause_tally,nightly_batch_metrics,nightly_batch_compare,nightly_batch_runs}.py;
tools/test_architecture/nightly_batch/config.yaml; docs/testing/nightly_batch_runbook.md; tests/unit/tools/test_nightly_batch_*.py.

## Completion Summary
The workflow, metrics, comparison and runbook are built. Added during review by testing-planner: batch dispatches, cleared alarms as a map,
species the extinction rule cannot fire for, townspeople outside bandit_company, a 16-seed baseline (#1093 7954786229, taken on main after the
merge; `baseline_run_ids` is empty until then). Known limit: the extinction rule cannot catch a species already lost in more than 3 of 8 seeds.
