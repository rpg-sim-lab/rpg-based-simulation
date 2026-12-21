---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261220-SIMQ-RUNS-EVERY-ANCHOR-NIGHTLY-ON-MAIN-AND-NAMES-THE-MERGES-BEHIND-A-MOVE
artifact_type: test_plan
phase: open
date: 2026-12-21
tags: [calibration, corpus]
---

# test plan for the SimQ nightly

New file `tests/tools/test_simq_nightly.py, tests/tools/test_simq_nightly_issue.py, tests/static/test_ci_simq_nightly_workflow_shape.py` (pure, fixture rows and a tmp git repo; no engine run, no src import beyond the comparator). One test per ticket case.

| AC | test |
|---|---|
| 2 | `test_grade_change_beyond_band_is_pin_move`, `test_score_exactly_at_tolerance_is_not_a_move`, `test_score_just_above_tolerance_is_a_move`, `test_status_flip_listed_in_own_section`, `test_pin_move_present_last_night_is_known`, `test_move_new_tonight_is_new`, `test_move_vs_previous_night_within_pins_is_new`, `test_no_previous_rows_reports_against_pins_only_and_is_not_new` |
| 3 | `test_merge_range_drops_docs_only_merge` and `test_merge_range_flags_scorer_merge` on a tmp repo with first-parent merges (docs-only, src, `src/simulation_quality`, anchors file) |
| 4 | `test_exit_code_red_on_new_or_run_failure_green_on_known_only` (exit-code function of `compare`); the workflow demo is two dispatch runs |
| 5 | `test_confirm_median_move_over_k1_k8` on fixture rows for two shas |
| 6 | static: `simq-grade-drift` absent from test.yml, no second job runs `simq-full-audit`; the three dependent files pass (`tests/static/test_ci_step_summary_reporting.py`, `tests/tools/test_post_close_check.py`) |
| 7 | `test_baseline_picks_newest_successful_scheduled_run` (fixture runs JSON: a failed run and a dispatch run are skipped), `test_no_artifact_starts_new_baseline_and_is_green`, `test_confirm_dispatch_leaves_baseline_unchanged` (artifact names and the upload `if:` checked on the workflow YAML) |
| 8 | `test_new_move_posts_once`, `test_same_move_next_night_posts_nothing` (marker fingerprint) |
| 1 | `test_plan_shards_cover_every_anchor_key_once`; counts 81 keys / 891 rows asserted against grade_anchors.json; wall time read from the dispatch run |

Workflow static tests (in the same file or tests/static): triggers are only schedule and workflow_dispatch; concurrency has no cancel-in-progress; no `${{ }}` in `run:` bodies; every action is SHA-pinned; permissions are minimal per job; the baseline artifact upload is guarded to `schedule`.

Run scope before the push (no engine run, so no slot ask): `tests/tools/rpg_measure/`, `tests/tools/test_post_close_check.py`, `tests/static/test_ci_step_summary_reporting.py`, `tests/architecture` role/roster checks, `codebase.health check`, mypy baseline filter. A local src-importing run (the real recipe on one 200t key) needs an rpg-planner slot, asked first.

_Written before any code, 2026-12-21._

Added after review (2026-12-21): `test_partial_baseline_row_is_pins_only_no_baseline_row` (a run_failure or missing baseline row, and a missing shard); `test_improved_move_into_pins_listed_own_section`; `test_same_sha_runs_byte_identical_rows` (AC9, fixture comparison; the real two-run proof is a post-merge dispatch for the 200t keys); `test_failed_scheduled_run_with_artifact_is_baseline`; `test_post_step_only_on_scheduled_main` (static); `test_shard_failure_marks_planned_keys_run_failure`; `test_all_shards_check_out_the_planned_sha`; rpg_gate wrapper tests `tests/unit/tools/test_rpg_gate_workflow_support.py` and `tests/static/test_ci_rpg_gate_workflow_shape.py` pass unchanged after the core is lifted.
