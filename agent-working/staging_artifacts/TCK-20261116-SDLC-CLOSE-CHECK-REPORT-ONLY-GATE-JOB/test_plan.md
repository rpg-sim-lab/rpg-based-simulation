---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261116-SDLC-CLOSE-CHECK-REPORT-ONLY-GATE-JOB
artifact_type: test_plan
tags: [ai, delivery, governance, testing]
---

# Test plan

Offline, `tmp_path` trees, API and git faked. Runs only in a slot from rpg-planner, each run teed to a `.out` under /mnt/data2/tmp-u24 and cited. No full suite.

## New: tests/tools/test_post_close_check.py
| # | Test | AC |
|---|---|---|
| T1 | Each of conditions 1-5, 7, 8: one passing and one flagging temp tree. 6 prints "off". | 1 |
| T2 | Closed-ticket rule: todos-to-done, inprogress-to-done with heavy edits, flat-to-folder move inside done/ (not closed), edited done file (not closed), epic folder move, non-ticket files. | 1, 2 |
| T3 | Disposition and epic closures give NA; a disposition with src in a mixed PR gives unknown. | 1 |
| T4 | Docs coverage: union across closing tickets; REGISTRY excluded; a ride-along doc is flagged (the documented false-positive shape). | 1 |
| T5 | Floor: one covering lane; split tools lanes (one failed gives a flag, both passed passes); partial; not in any PR lane; unmapped src counted. | 5 |
| T6 | Skip reasons: unchanged re-sync with a prior passing SHA; the walk finds a failure (flag); finds nothing (unknown); path skip; scenario covered by perf; unexplained. | 5, 9 |
| T7 | Arch line: architecture-reviewer event; gate row; closer's own `ok` and folded skip give missing; src with no closing ticket gives missing; no src gives no line. | 5 |
| T8 | OD-12: found; none found; API error, rate limit, over the cap give unknown, never "none". | 9 |
| T9 | Gate ledger: only closing tickets' unresolved rows count; derived outcomes resolve. | 1 |
| T10 | A missing or malformed NEEDS_JSON, a missing lane entry and a failed git read give unknown. Exit 0 with findings; an injected crash exits non-zero. | 9 |
| T11 | Untrusted text: a ticket title with `::error::`, backticks and pipes cannot become a workflow command or break the table. | 2 |
| T12 | Workflow shape, from the parsed real test.yml: the gate job's only job `if` is `always()`; `needs` plus the exclusion list equals all other jobs (the drift test), shown to fail on a synthetic added job; no `${{` in any `run`; permissions exactly the three reads. | 8 |
| T13 | With a faked NEEDS_JSON holding a failed lane and a skipped lane, the run still reports both and exits 0. | 8 |
| T14 | Non-pull_request event prints the one line and checks nothing; a cancelled need skips API reads. | 2 |
| T15 | Replay on a two-commit synthetic repo: selection, materialised tree, missing run gives unknown, OD-12 unknown. | 3, 6 |

## Existing files to run
- Unchanged and must pass: tests/tools/test_done_checker_static.py, test_test_scope_coverage_static.py, test_gate_ledger.py, test_ci_workflow_test_coverage.py, test_ci_split_tools_jobs.py, test_delivery_pr_status.py, test_delivery_ci_triage_classifier.py, **test_agent_working_paths_guard.py** (every time tests/tools changes).
- Edited: tests/tools/test_delivery_ci_lanes.py.
- With the workflow commit: tests/static/test_ci_xdist_in_critical_path_jobs.py, test_ci_step_summary_reporting.py, test_ci_registry_resync_skip_jobs.py, test_ci_uv_install.py, test_ci_narrow_path_filtered_jobs.py, test_ci_slow_workflow_shape.py, test_workflow_actions_pinned_by_sha.py, test_workflow_run_blocks_take_github_context_via_env.py; tests/unit/tools/test_impact_report.py, test_registry_resync_skip.py. Confirm the exact list by grepping for `test.yml` again then.
- Run the touched CI lanes list with `tools.delivery.ci_lanes --list` before the S10 ask.

## Evidence outside pytest
- AC2: two real PR runs (docs only; tools only) quoted from their step summaries. They need pushes, so they come after the S10; the docs-only one needs a second PR, to be agreed with the planner.
- AC3, AC6: the replay report and its PR list.
- AC5: the summary of a PR that touches src and tests. This ticket's own PR touches no src, so it needs an RPG PR after merge, or a stated gap.
- Revert evidence: new tests run with the module absent fail by construction; for ci_lanes, main's file in a scratch copy off the root disk.

## Proof Plan
| AC | level | proof kind | oracle source | expected effect | selected commands |
|---|---|---|---|---|---|
| 1 | unit | pass and flag trees | §28 conditions | each condition flips on its defect | pytest tests/tools/test_post_close_check.py tests/tools/test_done_checker_static.py |
| 8 | unit | parsed-YAML shape | test.yml | an added job fails the drift test | pytest tests/tools/test_post_close_check.py -k workflow |
| 9 | unit | fault injection | AC9 text | every failed read prints unknown | pytest tests/tools/test_post_close_check.py -k unknown |
| 2, 5 | integration | real PR runs | CI step summary | three layers, both OD-5 lines, no red from findings | gh run view |
| 3, 6 | analysis | replay | merged history and Actions API | counts with judged false positives | python3 -m tools.gate_checks.post_close_check replay |
| 4, 7 | review | text | ticket and docs | report-only and clock rule stated | reviewer read |
