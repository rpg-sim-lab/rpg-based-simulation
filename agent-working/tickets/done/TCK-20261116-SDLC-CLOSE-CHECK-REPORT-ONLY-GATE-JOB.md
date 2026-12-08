---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261116-SDLC-CLOSE-CHECK-REPORT-ONLY-GATE-JOB
phase: done
date: 2026-11-16
tags: [ai, delivery, governance, testing]
---

# TCK-20261116-SDLC-CLOSE-CHECK-REPORT-ONLY-GATE-JOB

## Title
One always-run CI gate job runs a post-close check on every PR that closes a ticket, report-only, covering the project tests, the agent-working tool tests and the gate ledger.

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
SDLC Phase 2, filed by agent-working-planner on 2026-11-16. Dispatch go: owner, #715 7300145763 (2026-12-01), to the u24 agent-working seats. Ubuntu released its 2026-11-17 claim (#634 7300295764, owner #715 7300295321).

**Recheck by agent-working-planner-u24, 2026-12-01, against origin/main b7ae07560** (changes are marked "12-01" below):
- `test.yml` has 21 jobs, 14 with a job-level `if`. No always-run aggregate job exists. Not rechecked: the rulesets, and the expected replay counts.
- The filed "no job-level `if`" contradicts plan §28a and cannot work: a job with `needs` and no `if` is SKIPPED when a needed job fails or is skipped, and several always skip.

The owner's decisions on the SDLC decision pack are recorded at #715 6910853925:
- OD-4, in the owner's words: "the test (deep layer testings, not just the project tests but the agent working gates". agent-working-designer confirmed lead-planner's reading of it as three layers.
- OD-13: one always-run gate job, the designer's recommendation.
- OD-12: advisory claims, plus detection of a ticket closed in two open PRs.

Plan: `docs/plans/agent_infrastructure/AI_FIRST_SDLC_ARCHITECTURE_EVOLUTION_PLAN.md`:
- §28: the post-close condition set;
- §28a: the always-run gate job;
- §39: Phase 2, items 3, 8 and 10.

Under the owner's 11-15 rescope (#715 6889309909, 6889318166), Phase 1 (authority separation) is deferred. It is no longer a prerequisite. Instead, "required" means **required by owner practice**: the owner has bypass and M1 is deferred, so a red gate job is information for the owner, not a barrier. This ticket must say so wherever it uses "required".

## Scope
1. **Post-close condition set.** Add a set to `tools/gate_checks/done_checker_static.py` (or a sibling) that judges a ticket already in `done/`. The existing Part A assumes the ticket is still in progress. The set covers §28 conditions 1-5, 7 and 8:
   - in `done/` with `status: historical` and `phase: done`, and no copy in `todos/` or `inprogress/`;
   - standard-tier artifacts complete in `stored_artifacts/<id>/`;
   - exactly one working-log row;
   - Tier and Priority canonical;
   - docs-to-update coverage;
   - src paths changed imply their test lanes ran and passed in this PR;
   - no unresolved blocking `gate_verdict` for the ticket.

   Condition 6 (a closure record exists) stays off until TCK-20261116-SDLC-CLOSURE-RECORD-AND-EVIDENCE-LAYERS lands, and is listed as such.
2. **The three OD-4 layers,** each reported as its own line:
   - (1) the project test lanes for the paths the PR touches (condition 7);
     - a sub-line under (1), the **test-scope floor**, **required** (OD-5 condition 1, #715 6911091662). For each ticket the PR closes, it reports whether the tests that ran cover every test directory the changed paths require (reuse `tools/gate_checks/test_scope_coverage_static.py::expected_test_dirs_for`). It is a finding line in the step summary. The pipeline enforces this floor, but the hand path does not; rpg's #931 is the one real miss on record;
   - an **architecture verdict line**, **required** (OD-5 condition 2), for PRs that touch `src/`. It reports whether an architecture verdict is recorded for the PR, as `recorded` or `missing`, and does not judge the diff. Decide the record's form in this ticket's plan, from what exists: the gate ledger, `record_review`, the architecture-reviewer agent's output. Architecture-Verify has no hand-path stand-in;
   - (2) the agent-working tool tests (`tools-a-e`, `tools-f-z`, `agent-orchestration`) when `tools/`, `.claude/workflows/` or `.claude/agents/` change;
   - (3) the gate ledger: no unresolved blocking gate verdict for any ticket the PR closes (condition 8).
3. **OD-12 detection line:** a ticket closed by this PR that another open PR also closes is reported, not blocked.
4. **One always-run gate job** in `.github/workflows/test.yml`:
   - It has no path filter. Its only job-level condition is `if: always()`, with `needs` on every other job of the workflow (§28a; 12-01 correction). A drift test compares the job list with `needs`, with a reasoned exclusion list.
   - It runs on `pull_request` only as a step condition; on push, schedule and dispatch it concludes with one line saying nothing was checked.
   - Permissions are least privilege: `contents: read`, `pull-requests: read` (OD-12 line), and `actions: read` only if reading prior runs needs it. No `pull_request_target`, no `workflow_run`.
   - PR-controlled text (titles, bodies, branch names, ticket text) reaches the step through `env:` or files, never by `${{ }}` inside `run:`.
   - It prints the head SHA, the result of every needed lane, and the governing paths the PR touches (§28a), reusing the single definition from TCK-20261031-GOVERNING-FILE-EDITS-VISIBLE-TO-OWNER.
   - Each skipped lane is reported with its stated reason (unchanged re-sync, no affected path, or `unexplained`).
   - It reads the other lanes' results and runs the condition set on the tickets the PR adds to `done/`. Legacy tickets the PR merely touches are out of scope.
   - It is **report-only**: it writes the step summary and does not fail the PR on a close-check finding. A crash of the check itself is shown as a crash.
   - The workflow-file edit is a governing change, and `test.yml` is testing's file. The exact diff goes to testing-planner and to the owner, through lead-planner-u24, **before commit**.
5. **E1-replay:**
   - Run the condition set read-only over the last 50 merged PRs that closed a ticket.
   - Report per condition and per layer: flags, the ones judged false positives (with the reason), and the expected ~5 unresolved verdicts and 1-2 premature closes (§39 Phase 2 item 8).
   - For each flagged close, also record which of the pipeline-only checks the hand close lacked: the test-scope floor, the capped-pytest enforcement, an independent review verdict, and an architecture verdict on `src` PRs. Report how often the floor line and the verdict line would have fired, and which firings were false positives. The 2-week clock and the Phase 4 gate rest on these counts.
   - The replay is a read-only tool run, not a heavy run.

## Out of Scope
- (12-01) The workaround-flag line: TCK-20261116-WORKAROUND-FLAG-REPORT-ONLY owns its function and its line. Closure records: TCK-20261116-SDLC-CLOSURE-RECORD-AND-EVIDENCE-LAYERS, which has no owner go.
- (12-01) Any fail-on-lane-failure behaviour from §28a. Report-only means a needed lane's failure is printed; that lane's own red is what the PR shows.
- Making the gate job blocking or a named required check. After a report-only window of at least 2 weeks, the owner decides from the measured false-positive rate (§39 Phase 2 item 9). That needs its own ask.
- Rulesets and M1/M2 (deferred).
- The `work close` CLI: TCK-20261116-SDLC-WORK-CLOSE-CLI.
- The outcome-movement condition (OD-4 option C). It is not in the owner's decision. Raise it with the RPG seats if wanted.
- Dropping any of the three layers. If the owner meant only one, the others drop at the end of the report-only window, by the owner's decision on the replay report.

## Acceptance Criteria
1. The post-close set exists with tests for each condition, pass and fail, using temp trees. Existing done_checker tests pass unchanged.
2. The gate job runs on every PR (shown by one PR that touches only docs and one that touches only `tools/`), reports the three layers and the OD-12 line, and never fails the PR on a finding.
3. The E1-replay report over 50 merged closing PRs is committed as a stored artifact. It gives counts per condition and layer, and lists every flag judged a false positive with its reason. It also gives the per-close count of missing pipeline-only checks.
4. The ticket and the docs (`docs/guides/delivery_process.md`, "PR Lifecycle") say plainly that the job is report-only, and that "required" means owner practice while M1 is deferred.
5. Both OD-5 lines, the test-scope floor and the architecture verdict, appear in the gate job's step summary on a PR that touches `src/` and tests.
6. The E1-replay reports, per flagged close, how often the floor line and the verdict line would have fired, and which firings were false positives.
7. The ticket states the Phase 4 clock rule: the 2 weeks start on the first day the check carries both lines (`SDLC_DECISION_RECORD.md`, "2026-11-16 (later)"), and the close records that date.
8. (12-01) The drift test fails when a job is added to `test.yml` without being in `needs` or in the exclusion list, and a test shows a failed and a skipped needed lane each still let the gate job run and report (the `if: always()` and `needs` shape is asserted from the parsed YAML).
9. (12-01) A failed GitHub API read or a missing lane result is reported as `unknown`, never as a pass.

## Related Tickets
- TCK-20261031-EPIC-AI-FIRST-SDLC-EVOLUTION
- TCK-20261116-SDLC-CLOSURE-RECORD-AND-EVIDENCE-LAYERS (switches on condition 6)
- TCK-20261116-SDLC-WORK-CLOSE-CLI
- TCK-20260705-GATE-DET-DONE-CHECKER (Part A)
- TCK-20261116-SDLC-RETIRE-PIPELINE-WORKFLOWS (Phase 4, gated on this ticket's two OD-5 lines)

## Related Docs
- docs/plans/agent_infrastructure/AI_FIRST_SDLC_ARCHITECTURE_EVOLUTION_PLAN.md (§28, §28a, §39 Phase 2)
- docs/plans/agent_infrastructure/SDLC_DECISION_RECORD.md
- docs/guides/delivery_process.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261116-SDLC-CLOSE-CHECK-REPORT-ONLY-GATE-JOB/ (plan.md, investigation.md, test_plan.md, replay_report.md)

## Related Code Areas
- tools/gate_checks/done_checker_static.py
- tools/agent-monitoring/gate_ledger.py
- .github/workflows/test.yml (the `changed-files` and `resync-gate` jobs show the existing patterns)

## Assumptions / Open Questions
- Whether the org repo offers an organization-level required workflow (OD-13 C) is not checked. It matters only if M1 or M2 is reopened.
- A sync-only push skips lanes as `pr_content_unchanged`. The job must read a skip as "ran on the prior content head", not as a pass, and say which it was.
- OD-4, OD-6, OD-11, OD-12 and OD-13 are recorded in `docs/plans/agent_infrastructure/SDLC_DECISION_RECORD.md` (section "2026-11-16"), filed with this ticket.

- (12-01) **Order of work:** pure condition set and tests, then the replay, then the workflow diff last. The replay decides nothing in the code. Its window is the last 50 merged ticket-closing PRs at the start of the replay, and the PR list is committed with the report.
- (12-01) **Historic replay limits, to be stated not hidden:** a squash-merged PR's tree stands in for its head; a past lane result comes from the Actions API where retention allows, else `unknown`; a test command in a ticket is self-reported.
- (12-01) No full `pytest tests/`, and no pytest at all without rpg-planner's slot.

## Durable state, lifecycle and clocks
N/A: no src change. Tooling, CI workflow and docs. The clock here is OD-5's: it starts on the first day main carries both required lines, and the close records the date.

## Problem
Closing a ticket on the hand path is certified by bookkeeping only, and nothing on the PR shows whether its tests covered the changed paths, an architecture verdict exists, or a gate verdict is unresolved.

## Approach
A post-close condition set in tools, a report-only always-run CI job that prints it for tickets the PR closes, and a read-only replay over 50 merged PRs to measure false positives.

## Revert Path
Revert the PR: the job and condition set go away. No state, ruleset or required check depends on it.

## Implementation Notes
- 2026-12-04, planner ruling (review R7, agent-working-planner-u24, `/mnt/data2/tmp-u24/gate_job_plan/planner_plan_review_651b359a6.md`): AC2 and AC5 are shown without throwaway PRs. Before merge: this PR's own run, plus `ci` mode run locally against three merged PRs' real diffs (docs only; tools only; src and tests) with their real lane results as NEEDS_JSON. After merge: the first natural docs-only, tools-only and src PRs are quoted on the epic. The close states that as a known gap.
- 2026-12-04, owner answers (#715 7300604743): `MAX_JOB_COUNT` 21 to 22 for this one aggregate job (no retiring ticket; back to 21 if the job is dropped); the architecture line ships reading `missing`, no RPG practice change during M1, decision after M1.
- 2026-12-04, Order item 1 (module and tests; planner point c): checked each reused function's signature before passing it a root (read).
  - Root passed explicitly: `check_working_log_exactly_one_row(csv_path, data_root)`, `gate_ledger.load_rows(data_root)`, `check_ticket_field_values_valid(ticket_path)`, `check_migration_complete(staging_dir, stored_dir)`, `shard_paths(data_root, kind)`.
  - Run under `_in_tree(root)` because they take no root: `check_ticket_finalized` (`_ticket_file_candidates` reads cwd-relative `TICKETS`) and `check_frontmatter_valid`, which gets relative paths (its `check_ticket_location_consistency` reads the path's directory). The tag and layer registries inside `validate_file` come from the code checkout either way.
  - Never called: `_disposition_migration_result`, `_git_touched_paths`, `check_docs_to_update_coverage` (git reads). `done_checker_static.py` is not edited.
  - "info" is a header-only line state (head SHA, closing tickets, governing paths, limits); no condition uses it.
- Known limit (planner, 2026-12-04, review of a7b1df737): floor 2b's bare-line rule still reads prose that starts with the command word as a command, e.g. "Result: pytest run passed" gives `not named` instead of `no command recorded`. Not changed now; the replay will show whether it matters.
- 2026-12-04, replay run 1 (kit b6fb87acd, S9 #1045 7416825528 + 7417023148) exposed two defects the code review missed, fixed per planner ruling (a):
  - D1: the re-sync walk flagged the first earlier run that had the lane, even when that run had itself skipped it (a PR re-synced twice). It now steps over skipped and cancelled runs; only `failure` flags; still at most 10 runs.
  - D2: the re-sync walk ran before the path skip, so a path-filtered lane that was not affected was walked. Order is now: no affected path, covered by perf, re-sync walk (only for a lane that would have run), event-limited.
  - Run-1 outputs are kept as replay_report_draft_run1.md / replay_lines_run1.jsonl under /mnt/data2/tmp-u24/gate_job_replay/ for the before and after.
- Known choice (planner, 2026-12-05): the re-sync walk steps over an earlier `timed_out` conclusion like `skipped`, though it is closer to a failure. Replay run 2 (kit 83bf21958) shows no `timed_out` in any lane flag or detail; the walk does not store the conclusions it steps over, so this is "none flagged", not "none stepped over".

- Order item 3 (workflow), draft v2 sha256 2f59ebd05159f648 (/mnt/data2/tmp-u24/gate_job_code/item3/): testing-planner YES on test.yml; rpg-planner YES on tests/static; owner go on the job via lead-planner-u24 (#1045 7439011294 item 2: "Yes, add it (Recommended)"; first real run's duration reported, follow-up if over ~2 min; revert = delete the job and set MAX_JOB_COUNT back to 21). MAX_JOB_COUNT 21 -> 22 is the owner's (#715 7300604743 item 1).
- **Test predicate change (rpg-planner's S10 condition):** `tests/static/test_ci_registry_resync_skip_jobs.py::_references_gate` changes a test predicate. Before: a job "references the gate" if its `if` or its `needs` names resync-gate. After: if its `if` names resync-gate, or it needs resync-gate under any condition other than exactly `always()` (a wrapping `${{ }}` stripped first). Why it is not a weakening: SKIP_JOBS and KEEP_JOBS are unchanged; every job in test.yml today that names the gate names it in its `if`, so the predicate gives the same answer for all 21 existing jobs; the only job it now excludes is close-check, which needs the gate only to run after it under `always()` and so cannot be skipped by it. A future job that needs the gate under the default `success()` is still caught.
- **Test expectation edit (rpg-planner's S10 condition, beside the predicate note above):** `tests/static/test_ci_step_summary_reporting.py::test_no_cross_job_aggregate_step_or_job_added` pins the exact job-name set, and its message asks for a new job to be added there deliberately. `close-check` is added (fix draft sha256 79a6880ebdaafb8f, rpg-planner YES). Its comment says it IS a cross-job aggregate by design. Correction: this pin change is an owner ask, not covered by the job's go alone and not an S8 CI fix; the owner approved the exemption separately (#1045 7439377010, "Yes, exempt it (Recommended)"), and the comment cites both 7439011294 item 2 and 7439377010. It adds nothing to the fast-lane reporting the test pins (no step in any _FASTLANE_JOBS job, no JUnit file, no base-branch collection). Test name kept. Plan §9 listed this edit; it was missed from draft v2 and caught by the host run on 98c12476d (13:48Z: 1 failed, 147 passed in tests/static).
- Review F4 (agent-working-planner-u24, full line-by-line review in place of the designer pass): T9's second half was tautological. It computed the expected state with gate_ledger itself, and its outcome row was keyed `kind` instead of `row_kind`, so gate_ledger read it as a non-blocking verdict row and the test passed whatever happened. Fixed: the outcome row now has the shape gate_ledger.record_outcome writes (`row_kind: outcome`, ts, gate_verdict_id, outcome, followup_verdict_id, note), and the line must be literally PASS. A mutant with the `kind` key must go red.

## Test Summary
- Module and ledger (gate 16dbf75b3 and before): tests/tools/test_post_close_check.py, done_checker_static, gate_ledger, paths guard, ci workflow coverage and test-scope static tests; outputs in /mnt/data2/tmp-u24/gate_job_code/*.out. Mutants M0-M6 (+M0b) in gate_job_code/mutants/, each killed.
- Item 3 (98c12476d, host run 13:48Z): tests/static CI set 147 passed + 1 red (the pinned job-name set, fixed in f74457401); tools set 329 passed; unit/tools 37 passed; generate_agents --check drift 0. Rerun of tests/static/test_ci_step_summary_reporting.py on f74457401: 13 passed.
- Review F4 (421f13e4e): test_post_close_check.py 71 passed; the `kind`-key mutant goes red on T9 only (f4_mutant/{real,mutant,gate}.out, gate rc 0).
- E1 replay (AC3, AC6): run 2, kit 83bf21958, S9 #1045 7417680648, 50/50, rc 0; judged in replay_report.md.
- PENDING (filled at the PR run): AC2 (a docs-only and a tools-only PR, plus this PR's own run), AC5 (both OD-5 lines in a src+tests PR's step summary), the first real run's duration.

## Files Changed
- tools/gate_checks/post_close_check.py (new), tools/delivery/ci_lanes.py
- .github/workflows/test.yml (close-check job)
- tests/tools/test_post_close_check.py (new), tests/tools/test_delivery_ci_lanes.py
- tests/static/test_ci_xdist_in_critical_path_jobs.py, tests/static/test_ci_registry_resync_skip_jobs.py, tests/static/test_ci_step_summary_reporting.py
- docs/guides/delivery_process.md, docs/testing/migration_ci_lanes.md
- agent-working/tickets/todos/ai-first-sdlc-evolution/SEQUENCE.md
- agent-working/stored_artifacts/TCK-20261116-SDLC-CLOSE-CHECK-REPORT-ONLY-GATE-JOB/ (plan, investigation, test_plan, replay_report)
- agent-working/agent-monitoring/data/2026-W49/ shards

## Completion Summary
A report-only post-close check (conditions 1-8, floors 2a/2b, the architecture line, OD-12) runs as the always-run `close-check` gate job after all 21 other jobs and never fails a PR. The E1 replay over 50 merged closing PRs is judged in replay_report.md (7 of 17 condition-5 reverse flags are false positives of a named shape; follow-up TCK-20261205-CLOSE-CHECK-DOCS-REVERSE-FALSE-POSITIVES). Owner approvals: #1045 7439011294 item 2 (the job), 7439377010 (the pinned job-set exemption). Docs v4 (#1045 7441626060) say the job is report-only and that "required" is owner practice while the systemic_foundation milestone runs.
- PENDING at the PR run: the Phase 4 clock start date (AC7: first day the check carries both lines), the first real run's duration (follow-up if over about 2 min), AC2/AC5 evidence.
