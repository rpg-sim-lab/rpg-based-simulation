---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261218-A-STANDARD-BEHAVIOUR-KIT-RUNS-BASE-AGAINST-HEAD-IN-ONE-COMMAND-WITH-ONE-REPORT
artifact_type: plan
phase: done
date: 2026-12-18
tags: [testing]
---

# plan for TCK-20261218-A-STANDARD-BEHAVIOUR-KIT-RUNS-BASE-AGAINST-HEAD-IN-ONE-COMMAND-WITH-ONE-REPORT

Written at close (the plan was the ticket's Scope and docs/plans/test_architecture/standard_behaviour_kit.md, approved with notes by lead-planner-u24 on 2026-12-18; this file records what was built).

## Modules (tools/test_architecture/behaviour_kit/)
| module | role |
|---|---|
| config.py, default.yaml | load and validate the matrix (rpg-planner's ruling), stage order, anchor sample; sha256 of the file bytes |
| preflight.py | full-sha check, work-root rule, uv.lock vs installed mypy and pytest (STOP), host gate (rc 9), repo snapshot, helper blob shas |
| runner.py | `Command`, the pass rule (non-empty `.out`, last line is the summary, rc allowed), clean env |
| static_stage.py | ruff, code health, mypy through `mypy_baseline filter`, import contracts, each on base and head; head-minus-base is a FINDING |
| stages.py | registry; cells, tests and simq report "not yet automated: hand step" |
| cleanup.py | new `data/runs` ids by `done_checker_static.py --clean-data-runs`, mypy caches, worktrees |
| rerun.py | report-only rerun verdict (lead Q3) |
| report.py, model.py, cli.py | report.md/json, exit codes 0/1/2/9, orchestration |

## Decisions
- Nothing imports `src`; every child process goes through `runner.run_process`, which tests replace.
- A STOP in one stage skips no hand-step stage but the kit reports; the static stage compares only when all eight commands passed.
- Report-only code-health entries are notes, not FINDINGS (q94 treats them as non-failing).
- Host paths come from `--host-gate` / `BEHAVIOUR_KIT_HOST_GATE` and `--work-root`; none is tracked.
