---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261116-SDLC-CLOSE-CHECK-REPORT-ONLY-GATE-JOB
artifact_type: investigation
tags: [ai, delivery, governance, testing]
---

# Investigation

agent-working-implementer-u24, 2026-12-01. Base: c05decfde (origin/main b7ae07560 plus the hygiene commits). Ticket text and SEQUENCE.md from e55e5759e. Evidence labels: **ran** (a read-only command or direct python, no pytest), **read** (source read), **not checked**.

## 1. The workflow today (read, ran)
- `.github/workflows/test.yml` has 21 jobs. No always-run aggregate job exists. Events: `pull_request`, `push` to main, `schedule`, `workflow_dispatch`; concurrency `test-${{ github.ref }}` with `cancel-in-progress: true`; no workflow-level `permissions`.
- 14 jobs have a job-level `if`: 12 skip on a re-sync through `resync-gate` (tests/static/test_ci_registry_resync_skip_jobs.py:16-29), plus `simq-grade-drift` (main, schedule, dispatch only, test.yml:1081) and `code-health-sarif` (same-repo PRs only, `continue-on-error: true`, test.yml:1185-1190).
- Of the 12, five are also path-filtered through `changed-files` outputs: `frontend` (742), `docker-build` (771), `perf-cert-arena` (913), `scenario-lane` (1019, also skipped when perf-cert-arena runs), `migration-lanes` (1044).
- The ticket's dispatch mentions "the 6 informational or event-limited" jobs. I could not derive one set of six from the file, so the plan covers every job by name instead.
- `tools-a-e` (347) and `tools-f-z` (400) both name the literal `tests/tools` with complementary `--ignore-glob`s (comment at 354-358).

## 2. Existing close checks (read)
- `run_static_precheck` (done_checker_static.py:1039-1057) is pre-close: `ticket_location` wants `inprogress/` (424), `working_log_no_row_yet` wants no row (433).
- Reusable on a closed ticket with paths injected: `check_ticket_finalized` (1226-1261), `check_migration_complete` (1189-1223, takes `staging_dir`, `stored_dir`), `check_working_log_exactly_one_row` (1264-1309, one row per status), `check_ticket_field_values_valid` (491, takes `ticket_path`), `check_frontmatter_valid` (448, takes `ticket_path`, `staging_dir`).
- Not reusable as they are:
  - `check_docs_to_update_coverage` (885-1009) reads `STAGING_ARTIFACTS` by default and takes the touched set from `git status` and from commits that name the ticket id (936-975). After a squash merge the subject is the PR title, and in CI the tree is clean. Its parsers are reusable (546-807).
  - `_disposition_migration_result` (1158-1186) takes src changes from the same git lookup.
- `check_data_runs_clean`, `ticket_location`, `working_log_no_row_yet` and the temporal-week check have no post-close meaning. §28 does not list them.
- `done_checker_static.py:42` imports `yaml`, so a CI step that imports it needs the locked environment.

## 3. The test-scope floor (read, ran)
- `expected_test_dirs_for` (test_scope_coverage_static.py:166-203) maps a changed path to one directory; `_directory_is_covered` (206-217) wants the bare directory as a command token.
- CI lanes list paths; `parse_job_pytest_paths` (ci_workflow_test_coverage.py:55-74, 92-118) returns each job's `tests/...` tokens. It drops `--ignore=` words and does not read `--ignore-glob` patterns.
- Ran, over every tracked file under `src/`, `tools/`, `codebase/`: 38 distinct expected directories. 37 are covered whole by at least one `test.yml` job; none only partly; one (`tests/agent_codex_pilot_entrypoint/`) is in no job and has no tests. `tests/tools/` is covered by `tools-a-e` and `tools-f-z` together.
- 320 of 892 `src/` files have no mapping (deliberate for `src/ai`, `src/systems` and others, lines 76-103).
- **Consequence.** A floor judged from CI lanes will rarely fire: CI already runs 37 of 38 directories on a PR. It fires when a covering lane failed, was cancelled or skipped, or for the unlisted directory. It says nothing for unmapped files, and it cannot see `-m "not slow and not extra_slow"` deselections (e.g. test.yml:366). The pipeline's floor judges the closer's own command (module docstring 13-15), which CI lane results do not reproduce. Whether rpg's #931 miss would fire on lane results was **not checked**; the replay answers it.

## 4. Architecture verdict records (read, ran)
- Three existing forms:
  1. **Events shard**: a row with `phase: Architecture-Verify`, `status: ok|failed` and an `agent`. `record_hand_orchestrated_closure.py` writes it at close from `--events`, with a per-event agent (line 464). When the closer narrates nothing it folds in `skipped` (line 275). Corrected 2026-12-04 (planner review R3): over every `*events.jsonl` shard at 651b359a6 there are 448 `ok|failed` rows (446 distinct by run_id, seq, agent); 415 name `architecture-reviewer`, 13 `claude`, 9 `implementer`, 6 `architecture-reviewer-shadow`, 3 the orchestrator, 1 `self-review`. The plan-stage figure (215, 190 architecture-reviewer) came from a filter I did not state: it kept only rows whose `execution_id` starts with `claude-`, which drops the 233 older rows that have no `execution_id` field. Either way the latest `architecture-reviewer` row is 2026-11-15, before the window below, so the 0-of-25 result stands (output: /mnt/data2/tmp-u24/gate_job_plan/arch_row_filters.out; script arch_row_filters.py beside it).
  2. **Gate ledger**: `gate_id: Architecture-Verify:verdict`, written by the pipeline (implement-ticket.js:1516; verdicts `APPROVED|NEEDS_CHANGES|BLOCKED`). Only 2 such rows exist (2026-10-09, 2026-11-15). The CLI is `gate_verdicts.py record-batch` (239-251), described as pipeline use.
  3. **record_review.py**: writes a `Review` event only, only after the PR review comment exists, and refuses hotfix (docstring lines 2-19). It is not an architecture verdict.
- The `architecture-reviewer` agent's output itself is not a stored record; forms 1 and 2 are how it is stored.
- **Ran, the key fact:** in the newest 50 closing commits on main (b7ae07560, back to 2026-11-19, by the closing rule in plan §4), 25 changed `src/`, closing 31 tickets. **None of the 25** has a counted record on any closed ticket: no `Architecture-Verify` event from `architecture-reviewer` and no gate row (output: /mnt/data2/tmp-u24/gate_job_plan/arch_record_count.out). On the first replay the verdict line reads `missing` for all of them, whatever reviews happened in PR comments or #715.

## 5. Which tickets a PR closes (ran)
- Over the first-parent history, the newest 50 closing commits hold 63 tickets; 25 of the commits change `src/`. In a first pass (added files and renames into `done/`) no closed file in this window was nested under `done/<folder>/`.
- Git rename detection can report a moved and edited ticket as add plus delete, and an epic folder move renames inside `done/`. A name-based rule avoids both (plan §4).

## 6. Gate ledger (ran)
- `unresolved()` (gate_ledger.py:170-172) is blocking with neither an explicit nor a derived outcome; `derive_outcomes` (114-141) pairs only the same ticket and gate id. `list --unresolved` shows 12 rows today, several from `Finalize:...run_finalize_selfcheck`.

## 7. Governing paths (read)
- One definition: `tools/sessions/classify.py:48-64` (`GOVERNING_PATHS_EXACT`, `GOVERNING_PATH_PREFIXES`, `is_governing_path`). `pr_render.render_governing_section` already uses it.

## 8. GitHub API (ran)
- Core rate limit 5000 per hour. Actions retention setting: 90 days. The jobs endpoint returned 21 jobs with conclusions for a PR merged 2026-11-19 (run 44519464789). Unfiltered run paging stops at 1000 results (oldest reached 2026-10-09), so lookups go by head SHA.
- 2 open PRs today, at most 18 changed files.

## 9. Wait cost (ran)
- 8 recent green PR runs: wall time 359 to 717 s; the longest job 333 to 526 s. A job that needs all others starts after the last one, so it adds its own queue and run time to the end. That time is **not measured**.

## 10. Tests and files a new job touches (read, ran `route`)
| File | What breaks or changes | Owner |
|---|---|---|
| `.github/workflows/test.yml` | the new job | testing-planner |
| `tests/static/test_ci_xdist_in_critical_path_jobs.py:30,42` | `MAX_JOB_COUNT = 21`; a 22nd job fails it unless raised | rpg (`route`) |
| `tests/static/test_ci_step_summary_reporting.py:425-450` | pins the exact job-name set | rpg |
| `tests/static/test_ci_registry_resync_skip_jobs.py:32-38` | `_references_gate` counts any job whose `needs` names `resync-gate` as skipping on a re-sync; the gate job must need it and never skips | rpg |
| `tests/static/test_ci_uv_install.py:30-36` | each Python job runs exactly one locked `uv sync` | satisfied if the job does |
| `tools/delivery/ci_lanes.py:45,114-160` | every job but `changed-files` and `GATE_JOBS` is a lane; a job that needs `changed-files` without reading an output is a `problem`; `if: always()` is not a known atom | agent-working |
| `tests/tools/test_delivery_ci_lanes.py:44-55` | pins both | agent-working |
| `docs/testing/migration_ci_lanes.md:177-191` | table of jobs that skip on a re-sync | unowned |
| `docs/guides/delivery_process.md` | AC4 text | unowned |
- To run and confirm unchanged: tests/static/test_workflow_run_blocks_take_github_context_via_env.py, test_workflow_actions_pinned_by_sha.py, test_ci_narrow_path_filtered_jobs.py, test_ci_slow_workflow_shape.py (line 175 loops all jobs); tests/unit/tools/test_impact_report.py (compares with `core_rpg_report.parse_lanes`, core_rpg_report.py:293) and test_registry_resync_skip.py. Whether `parse_lanes` lists a job with no pytest step as a lane is **not checked**.

## Planner review, 2026-12-04 (read)
- Source: agent-working-planner-u24's review of plan stage 651b359a6, `/mnt/data2/tmp-u24/gate_job_plan/planner_plan_review_651b359a6.md` (sha256 prefix ce6f1bea, dated 2026-12-01): APPROVE WITH CHANGES R1-R9. Owner answers on #715 7300604743: the `MAX_JOB_COUNT` raise 21 to 22 is approved for this one aggregate job, and the architecture line ships reading `missing` with no RPG practice change during M1.
- Folded into plan.md and test_plan.md (marked `[Rn]` there): R1 second floor line from the closer's run (plan §2b, T17); R2 multi-ticket and self-recorded wording (§1, T7); R3 count corrected (§4 above); R4 cancel step shape (§3, T6, T12); R5 replay as a kit on `evidence/close-check-replay-kit` (§8, T15); R6 disposition branch and the root of every git or cwd read (§5a, T3, T16); R7 AC2/AC5 evidence (plan "Evidence for AC2 and AC5", test plan; ruling dated in the ticket); R8 ceiling (owner answer, §3); R9a-g (§2a, §3, §9, Clock, Scope guards; T10, T13, T18).
- New fact found while folding R6 (read): the tag and layer registries are read from the tools' own repo root (`tag_registry._DEFAULT_ROOT`, `layer_registry._DEFAULT_ROOT`), not from cwd. So the replay uses the current registries, not each commit's, and the plan-stage false-positive note for condition 1 was wrong. Both are append-only, so an old ticket's tags stay registered and no false flag follows.
- Main merged into this branch first (R9e): 5dc90134c, clean, REGISTRY regenerated by the driver (bda57393d).

## Docs Requiring Update
- `docs/guides/delivery_process.md`: "PR Lifecycle" states the job is report-only and what "required" means (AC4).
- `docs/testing/migration_ci_lanes.md`: add the gate job to the re-sync table.
