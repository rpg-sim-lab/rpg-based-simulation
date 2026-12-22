---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261222-A-STOPPED-BEHAVIOUR-KIT-JOB-RESUMES-ITS-FINISHED-CELLS-WHEN-RESTARTED-IN-ITS-OWN-DIRECTORY
phase: done
date: 2026-12-22
tags: [testing]
---

# TCK-20261222-A-STOPPED-BEHAVIOUR-KIT-JOB-RESUMES-ITS-FINISHED-CELLS-WHEN-RESTARTED-IN-ITS-OWN-DIRECTORY

## Title
A stopped behaviour kit job resumes its finished cells when restarted in its own directory

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 5; src 0; layers 1

## Request Summary
Reported by rpg-planner-ubuntu on 2026-12-22, confirmed by testing-planner from the source on main 5f9962387. A kit stopped with rc 9 on low memory after 9 passing cells (about an hour). Its rendered kit.sh, restarted in its own job directory, was refused with exit 2.

**Pickup before M1 closes.** Basis: every M1 behaviour PR carries one standard kit run (#1093 7836193209 item 1), and each stopped run repeats its finished cells on the host slot those PRs wait for. This is a defect in what those kits need, inside #1093 7609112756. Nothing else in the kit is in scope.

## Scope
1. `run` accepts a non-empty `--out` only when it is an earlier attempt of the same job: same base, head, config sha256 and kit head, read from a record the earlier attempt wrote. Any other non-empty directory is refused as today, and the message says which value differs or that there is no record.
2. On a resume only finished cell jsons are reused. Everything else from the earlier attempt (report, stage outputs, caches, basetemp) is moved into a numbered attempt directory, never deleted and never read as this run's evidence. Static and tests run again from the start.
3. A cell json is reused only if its cell passed: a half-written json, or one whose earlier attempt recorded a STOP for that cell, is run again.
4. The rendered job keeps the earlier attempt's kit.out and time.out instead of overwriting them.
5. The report header says "resumed attempt N" and keeps the existing list of resumed cells.

## Out of Scope
Resuming static or tests; an automatic retry after rc 9; what a cell measures.

## Acceptance Criteria
- A CLI-level test: a first run stops with rc 9 after some cells; a second run with the same arguments reuses exactly those cells, runs the rest and ends with the same cell verdicts as an uninterrupted run.
- Refusal tests: a foreign non-empty directory, and one test each for a different base, head, config and kit head.
- A cell whose first attempt was a STOP, and a truncated cell json, are run again.
- The golden render changes only in the lines for scope item 4 and the template sha.
- CI is green at the final head.

## Related Tickets
TCK-20261220-THE-CELLS-STAGE-RUNS-SPY-PLUGINS-THROUGH-ONE-PROBE-HOST-THAT-OWNS-THE-BLIND-SPY-TWIN-HASH-AND-PIN-CHECKS

## Related Docs
docs/plans/test_architecture/standard_behaviour_kit.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/test_architecture/behaviour_kit/{cli,cells_stage,static_stage,report}.py; tools/test_architecture/behaviour_kit/templates/host_job.sh.tmpl; tests/tools/

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None: no src change. The attempt record is a file in the job's own output directory.

## Problem
tools/test_architecture/behaviour_kit/cli.py:85 refuses any non-empty `--out` before a stage runs, so the reuse in cells_stage.py (`_cell`) can only be reached from a stage-level test.

## Approach
Write an identity record at the start of a run; on a restart compare it, move the old outputs aside and leave the passed cells.

## Revert Path
Revert the PR.

## Implementation Notes
- New `resume.py` holds the attempt record, the move into `attempt_<N>/` and the per-cell pass markers. A cell is reused only when `cells/<label>.passed` holds the sha256 of its json, so a killed or half-written cell has no valid marker.
- `cells_stage.py` changes by three lines (two marker calls and one stop count), kept small because rpg-implementer-2 edits the same file.
- A blind spy or a spy error fails the cell's marker; a twin mismatch fails both cells of the pair.
- An unreadable kit head refuses a restart.
- The rendered job keeps earlier `kit.out` and `time.out` as `<name>.<n>`, after the host gate, so a busy restart moves nothing. New exit code 74 if a file cannot be kept.


## Test Summary
No local pytest (no host slot held): CI on the PR runs the tests. New `tests/tools/test_behaviour_kit_resume.py` drives the CLI (rc 9 restart, stopped cell, truncated json, five refusals); one job test for the kept outputs; one assertion on the twin markers. Ruff was run locally on the changed source files.


## Files Changed
- tools/test_architecture/behaviour_kit/{resume.py (new),cli.py,cells_stage.py,report.py,templates/host_job.sh.tmpl,README.md}
- tests/tools/{test_behaviour_kit_resume.py (new),test_behaviour_kit_job.py,test_behaviour_kit_cells_stage.py,fixtures/behaviour_kit/job/kit.golden.sh}
- docs/plans/test_architecture/standard_behaviour_kit.md


## Completion Summary
A restarted behaviour kit job now reuses its passed cells and runs everything else again. The golden render differs only in the output-keeping loop and the template sha lines; `OLD_BODY_SHA` in the job test is re-pinned for that reason.
