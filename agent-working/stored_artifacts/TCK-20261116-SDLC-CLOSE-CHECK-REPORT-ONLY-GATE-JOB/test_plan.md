---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261116-SDLC-CLOSE-CHECK-REPORT-ONLY-GATE-JOB
artifact_type: test_plan
tags: [ai, delivery, governance, testing]
---

# Test plan

Revised 2026-12-04 for the planner's review R1-R9 (see plan.md). `[Rn]` marks a change. Offline, `tmp_path` trees, API and git faked. Runs only in a slot from rpg-planner, each run teed to a `.out` under /mnt/data2/tmp-u24 and cited. No full suite.

## New: tests/tools/test_post_close_check.py (this PR)
| # | Test | AC |
|---|---|---|
| T1 | Each of conditions 1-5, 7, 8: one passing and one flagging temp tree. 6 prints "off". | 1 |
| T2 | Closed-ticket rule: todos-to-done, inprogress-to-done with heavy edits, flat-to-folder move inside done/ (not closed), edited done file (not closed), epic folder move, non-ticket files. | 1, 2 |
| T3 | `[R6]` Disposition, read by the module itself: invalid fields flag; valid with no src gives NA for conditions 2 and 7; valid with src in a mixed PR gives unknown; valid with src alone flags. `check_migration_complete` is never called for a disposition ticket (spy). Epic gives NA. | 1 |
| T4 | Docs coverage: union across closing tickets; REGISTRY excluded; a ride-along doc is flagged (the documented false-positive shape). | 1 |
| T5 | Floor 2a (CI lanes): one covering lane; split tools lanes (one failed gives a flag, both passed passes); partial; not in any PR lane; unmapped src counted. | 5 |
| T6 | Skip reasons: unchanged re-sync with a prior passing SHA; the walk finds a failure (flag); finds nothing (unknown); path skip; scenario covered by perf; unexplained. `[R4]` One lane `cancelled` in a run not cancelled is that lane's flag, and the API reads still happen. | 5, 9 |
| T7 | `[R2]` Arch line: architecture-reviewer event; gate row; two closing tickets with one record print `recorded 1 of 2` and list both, never a bare `recorded`; zero of two prints `missing`; the closer's own `ok` row and a `self-review` row are named `self-recorded` and not counted; a folded skip is neither; src with no closing ticket gives missing; no src gives no line; the line says PR comments are not read. | 5 |
| T8 | OD-12: found; none found; API error, rate limit, over the cap give unknown, never "none". | 9 |
| T9 | Gate ledger: only closing tickets' unresolved rows count; derived outcomes resolve. | 1 |
| T10 | A missing or malformed NEEDS_JSON and a failed git read give unknown. `[R9a]` A job present in the parsed test.yml but absent from NEEDS_JSON gives `unknown (no result)`; the test removes a key and asserts against the parsed job list, and also shows that an extra unknown key in NEEDS_JSON adds no lane. Exit 0 with findings; an injected crash exits non-zero. | 9 |
| T11 | Untrusted text: a ticket title with `::error::`, backticks and pipes cannot become a workflow command or break the table. | 2 |
| T12 | Workflow shape, from the parsed real test.yml: the gate job's only job `if` is `always()`; `[R4]` its first step's `if` is `cancelled()` and comes before checkout and `uv sync`, and every other step's `if` contains `!cancelled()`; `needs` plus the exclusion list equals all other jobs (the drift test), shown to fail on a synthetic added job; no `${{` in any `run`; permissions exactly the three reads. | 8 |
| T13 | With a faked NEEDS_JSON holding a failed lane and a skipped lane, the run still reports both and exits 0. `[R9b]` The `code-health-sarif` line reads `continue-on-error, result not meaningful` whatever its result. | 8 |
| T14 | Non-pull_request event prints the one line and checks nothing. | 2 |
| T16 | `[R6]` On a `tmp_path` tree that is **not** a git repository, every condition runs and none reports a git error; a fake `git` on PATH that fails the test if invoked is never called; cwd is restored after the run, also when a check raises. | 1, 9 |
| T17 | `[R1]` Floor 2b (closer's run): a Test Summary naming the whole directory gives `named`; only files under it gives `partial (files only)`; another directory gives `not named`; no command gives `no command recorded`; `python3 -m tools.delivery.ci_lanes --run` gives `ci_lanes run claimed`; the line says self-reported; no Test Summary text appears in the output. | 5 |
| T18 | `[R9f]` Every rendered line containing "required" also contains "owner practice". | 4 |

## On the evidence branch (not in this PR) `[R5]`
- T15 (AC3, AC6): the replay kit on a two-commit synthetic repo: selection, a materialised tree in a TemporaryDirectory that is gone after the run, a missing run gives unknown, OD-12 is unknown, and 2a and 2b are counted separately.
Runs under the same slot rule, with its own `.out`, cited by the kit SHA.

## Existing files to run
- Unchanged and must pass: tests/tools/test_done_checker_static.py, test_test_scope_coverage_static.py, test_gate_ledger.py, test_ci_workflow_test_coverage.py, test_ci_split_tools_jobs.py, test_delivery_pr_status.py, test_delivery_ci_triage_classifier.py, **test_agent_working_paths_guard.py** (every time tests/tools changes).
- Edited: tests/tools/test_delivery_ci_lanes.py.
- With the workflow commit: tests/static/test_ci_xdist_in_critical_path_jobs.py (owner-approved 22), test_ci_step_summary_reporting.py, test_ci_registry_resync_skip_jobs.py, test_ci_uv_install.py, test_ci_narrow_path_filtered_jobs.py, test_ci_slow_workflow_shape.py, test_workflow_actions_pinned_by_sha.py, test_workflow_run_blocks_take_github_context_via_env.py; tests/unit/tools/test_impact_report.py, test_registry_resync_skip.py. Confirm the exact list by grepping for `test.yml` again then.
- `[R9d]` `git diff --stat origin/main -- tools/gate_checks/done_checker_static.py` is empty, shown in the Test Summary.
- Run the touched CI lanes list with `tools.delivery.ci_lanes --list` before the S10 ask.

## Evidence outside pytest `[R7]`
- AC2 and AC5 (planner ruling, dated in the ticket; no throwaway PRs):
  - before merge: this PR's own run (tools, docs and workflow), quoted from its step summary; and `ci` mode run locally against three merged PRs' real diffs (one docs only, one tools only, one touching src and tests), with their real lane results fetched as NEEDS_JSON. These are reads plus one local script run, so an S9 and a host go come first.
  - after merge: the first natural docs-only, tools-only and src PRs are quoted on the epic. The ticket closes with that stated as a known gap.
- AC3, AC6: the replay report and its PR list (stored artifact, this PR), produced by the kit.
- Revert evidence: the new tests run with the module absent fail by construction; for ci_lanes, main's file in a scratch copy off the root disk.

## Proof Plan
| AC | level | proof kind | oracle source | expected effect | selected commands |
|---|---|---|---|---|---|
| 1 | unit | pass and flag trees, non-git tree | §28 conditions | each condition flips on its defect; no git read | pytest tests/tools/test_post_close_check.py tests/tools/test_done_checker_static.py |
| 8 | unit | parsed-YAML shape | test.yml | an added job fails the drift test; cancel step shape holds | pytest tests/tools/test_post_close_check.py -k workflow |
| 9 | unit | fault injection | AC9 text | every failed read prints unknown | pytest tests/tools/test_post_close_check.py -k unknown |
| 2, 5 | integration | this PR's run plus local `ci` runs on 3 merged PRs | CI step summary; real lane results | three layers, both floors and the arch line, no red from findings | gh run view; python3 -m tools.gate_checks.post_close_check ci (local, env from the merged PR) |
| 3, 6 | analysis | replay kit | merged history and Actions API | counts with judged false positives; 2a and 2b separate | the kit on evidence/close-check-replay-kit |
| 4, 7 | review | text | ticket and docs | report-only, "owner practice", clock not started | reviewer read; T18 |
