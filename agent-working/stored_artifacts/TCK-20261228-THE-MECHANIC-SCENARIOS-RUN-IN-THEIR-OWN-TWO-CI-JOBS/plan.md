---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261228-THE-MECHANIC-SCENARIOS-RUN-IN-THEIR-OWN-TWO-CI-JOBS
artifact_type: plan
date: 2026-12-28
tags: [testing]
---

# Plan

1. `.github/workflows/test.yml`
   - `perf-cert-arena`: remove the step "Run: tests/mechanic_scenarios" and the step "Merge JUnit XML"; the serial step writes `reports/junit/perf-cert-arena.xml` itself. Remove `tests/mechanic_scenarios` from the base collection. Shorten the comments that explain the parallel step; keep the "p95" sizing text and the ticket that lowers the limit. `timeout-minutes` stays 15.
   - `scenario-lane`: `if` keeps the fail-open form but uses only `run_scenario_lane == 'true'`, without `run_perf_cert_arena`. Add `timeout-minutes: 15` and `strategy: {fail-fast: false, matrix: {half: [0, 1]}}`; name `Scenario lane (${{ matrix.half }})`. The run step picks its files: all `test_*.py` under `tests/mechanic_scenarios`, sorted, every second one (`awk -v half="$HALF" 'NR % 2 == half'`), passed to `pytest ... -n auto --dist loadgroup`. It fails when the list is empty. One junit file per half. `HALF` comes from `env`, as other steps do.
   - `changed-files`: call `scenario_lane_paths` without `--perf-covers`; fix the comment.
2. `tools/test_architecture/scenario_lane_paths.py`: remove `--perf-covers` and the `perf_covers` argument.
3. `tools/gate_checks/post_close_check.py`: remove the "covered by perf-cert-arena" branch. `tools/delivery/ci_lanes.py` and `tools/test_architecture/impact_report.py`: only if they hold the same rule. Look at how each reads a job with a matrix.
4. Tests: every test that names the old rule (grep `perf_covers`, `perf-covers`, `covered by perf`, `mechanic_scenarios` in `tests/static`, `tests/tools`, `tests/unit/tools`). Change expectations to the new rule; do not delete a routing case. New tests are in test_plan.md.
5. Docs: grep `docs/` for sentences that say the perf job runs the scenarios and correct them. Dated reports and closed plans stay.
6. `TCK-20261224-THE-PERF-CERT-ARENA-JOB-CAP-..` in todos: one line in its Request Summary: the 20 runs count from this ticket's merge.
7. Ticket: Implementation Notes, Files Changed.

Do not raise a limit, mark a test slow, or touch a scenario.

## Changes made while building

- Step 1, selection: the command is `pytest tests/mechanic_scenarios "${SKIP[@]}"`, where `SKIP` ignores the other half's files, instead of
  passing this half's files. The lane parsers (close check, lane forecast, impact report) read a job's test paths from the command text and
  would otherwise not see the scenario job. With `HALF` unset (a local lane run) all files run.
- Step 1, job name: stays `Scenario lane`. GitHub appends ` (0)` / ` (1)`, which `matches_api_name` already handles; a `${{ }}` name would not match.
- Step 3: the close check's unchanged-re-sync walk now reads every matrix leg, not the first. `impact_report` shows the scenario job's trigger
  state from the classifier instead of `always-on`, because it is now the only job the scenario level recommends.
