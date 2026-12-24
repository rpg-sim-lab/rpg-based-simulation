---
status: historical
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261222-THE-BEHAVIOUR-KIT-REPORT-LISTS-DEATHS-BY-KILLER-FROM-THE-CAUSE-RECORD
phase: done
date: 2026-12-22
tags: [observability]
---

# TCK-20261222-THE-BEHAVIOUR-KIT-REPORT-LISTS-DEATHS-BY-KILLER-FROM-THE-CAUSE-RECORD

## Title
The behaviour kit's report lists deaths by killer, read from the cause record

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R1

## Estimate
files 9; src 0; layers 0
Raised from 5: the table needs its own module plus the model, report, job help and two docs beside the probe, stage and config (testing-planner accepted, 2026-12-22).

## Request Summary
Source: owner decision #1093 7951759750 (2026-12-22), item C of 7946991212: BUILD, no src change, testing-planner's lane; the comment itself is the exception to 7609112756. Drafted by agent-working-planner-u24 (09184c774), re-scoped 2026-12-22 by testing-planner.
Status: OPEN. The plan can be written now; code starts after the Kit #2 PR merges.

## Scope
Kit #2 (TCK-20261218-THE-BEHAVIOUR-KIT-CELL-PROBES-RECORD-HASHES-HUNGER-ROWS-AND-PREDATION-PAIRS-IN-ONE-RUN, branch rpg-behaviour-probes) already adds `cells.cause_record`, one record directory per cell, and the refusal of a missing or incomplete record. It is off by default and prints no table. This ticket adds only:
1. The cause record is on by default in the kit; `--cause-record off` still turns it off.
2. One table in the kit report: deaths by cause, victim kind and killer kind, base beside head, per world and seed, taken from `cause_record_reader.deaths`.
3. A cell with a missing or refused record shows "not measured" with the reason, never 0. This includes a base commit older than #1192, which cannot write a record: with the default setting that must not stop the job. A spy that needs the record still stops the job, as in Kit #2.

## Out of Scope
`src/`. New probes or a second death counter. Any verdict or limit on the numbers. Changes to `cause_record_reader.py` (rpg-planner's; ask first if one is needed). Rebuilding anything Kit #2 has.

## Acceptance Criteria
1. One kit run on two commits that both have #1192 shows the table for both sides, and its totals equal the reader's own output on the same record files.
2. Tested: no footer, lost rows, no file, and a base older than #1192 each show "not measured" with the reason, and do not stop the job by default.
3. The final state hash of a cell is equal with the record on and off, in a real run.
4. The added wall time and record size per cell are measured, on and off on the same commit, and written in the ticket.
5. A run with `--cause-record off` prints no table and says that the record was off.

## Related Tickets
TCK-20261218-THE-BEHAVIOUR-KIT-CELL-PROBES-RECORD-HASHES-HUNGER-ROWS-AND-PREDATION-PAIRS-IN-ONE-RUN (must merge first), TCK-20261219-SEAT-COMMUNICATION-EPIC, TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES (#1192)

## Related Docs
docs/observability/cause_record.md, tools/test_architecture/behaviour_kit/README.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261222-THE-BEHAVIOUR-KIT-REPORT-LISTS-DEATHS-BY-KILLER-FROM-THE-CAUSE-RECORD/ (investigation, plan, test plan).

## Related Code Areas
tools/test_architecture/behaviour_kit/, tools/rpg_measure/cause_record_reader.py

## Assumptions / Open Questions
- Checked 2026-12-22 by testing-planner on rpg-behaviour-probes e97087c20 (not merged): the switch and refusals above exist there. main 5558e3d30 has neither.
- Kit #2 currently records an error for a bad record when the switch is on. The plan must say how the default setting is told apart from a spy that needs the record.
- The reader belongs to rpg-planner.

## Durable state, lifecycle and clocks
None: a run output, read once by the report.

## Problem
A reviewer of a behaviour PR cannot see who killed whom from the kit report and needs an extra probe or run: the report has no table (`tools/test_architecture/behaviour_kit/report.py:62`).

## Approach
Flip the default, call the reader per cell, add one table to the report.

## Revert Path
Set the default back to off and drop the table; the kit then reports as Kit #2 left it.

## Implementation Notes
Outside check (testing-planner, 2026-12-22): only q238's head (`02764455`, 23 human deaths) is checked, by run C in plan D5. Its base 12 stays unchecked, because `c04e5e299` writes no cause record.

## Test Summary
491 kit and static tests passed locally (light runner); CI on PR #1268 green.

Host job (plan D5): base `0c9347c21`, head `a166462ad`, seed 42, three worlds, 7200 ticks.
- A: the kit's cells stage, exit 0, no findings, no stops, "measured: 6 of 6 cells". On each of the 6 record files the reader's total, by-cause, by-victim and by-killer equal the cell's tally, and the table's rows and totals equal both. Base/head totals: crowded_frontier 33/25, frontier_living_world 42/55, urban_political 19/30. The three twins equal the spied cells on all 72 hashes and the final hash.
- B (cost, head tree, crowded_frontier 42): final hash `8f927f698d16dcd2` in all four runs. Wall time record off 387.02 s and 386.70 s, on 387.07 s and 386.83 s: the difference of the means (0.09 s) is smaller than the spread between repeats. Peak memory 179-194 MB with no on/off pattern. Record size 214,050 bytes for 25 deaths.
- Record size per cell in A: 120,605 to 239,914 bytes (30 to 55 deaths in the smallest and largest).
- C (`02764455`, frontier_living_world 42, record on): final hash `c5b1c24c8fda013b26650591b8a37ad1ecb6463434de3ec7e7bf75d0be29c701` as expected; human deaths 23 = human killers 19, spider 2, wolf 2.
- Missing footer, lost rows, no file, an older base and record off (AC2, AC5) are covered by unit tests, not by a host run.

Run history, and which environment ran what:
- q383 on `/mnt/data/venv-sync2` before a tool sync: hit its own 4200 s limit (my estimate was too low). 6 cells and 1 twin finished and were kept.
- q387 stopped in 4 s: `venv-sync2` had been synced and had mypy 2.5.0, while the commits under test lock 2.4.1.
- q388 on the main checkout `.venv`: resumed those 7, ran the other 2 twins from the start (the one cut off included), then B and C.
- The `.venv` package list at q388 equals `venv-sync2` before the sync, except the project's editable install. The sync changed only ast-grep-cli, ast-serialize, grimp, import-linter, librt, mypy, mypy-extensions, pyrefly and ruff. Lists: `testing-branch-scope/death_table_venv_{before,after}_sync.txt` and `death_table_v3_*/out/packages.txt` under `/mnt/data2/rpg-measure/`.

## Files Changed
New: tools/test_architecture/behaviour_kit/death_table.py. Changed: behaviour_kit/{cells_stage,job,model,report}.py, default.yaml, README.md; tools/rpg_measure/behaviour_probes/{cell_probe.py,spies/__init__.py}; docs/plans/test_architecture/standard_behaviour_kit.md; tests/tools/test_behaviour_kit_{cells_stage,resume}.py.

## Completion Summary
The kit now records each cell's deaths by default and prints them by cause, victim kind and killer kind, base beside head. A missing record reads "not measured", never 0. Recording changes no state hash and adds no measurable time.
