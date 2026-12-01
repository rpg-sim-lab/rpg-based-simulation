---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261116-SDLC-CLOSE-CHECK-REPORT-ONLY-GATE-JOB
artifact_type: plan
tags: [ai, delivery, governance, testing]
---

# Plan

Step 1 deliverable. No code until the planner has reviewed this. Numbers refer to the dispatch's nine questions. Evidence is in investigation.md.

## Shape
- New module `tools/gate_checks/post_close_check.py` (agent-working): pure functions plus a CLI with two modes, `ci` and `replay`. `done_checker_static.py` Part A and its tests stay unchanged; the module imports its reusable functions.
- Every line it prints has one of: `pass`, `flag`, `missing`, `recorded`, `skipped (<reason>)`, `NA (<reason>)`, `unknown (<reason>)`. An error reading anything is `unknown`, never `pass` (AC9).
- Exit 0 whatever the findings. An unhandled exception exits non-zero, so a crash shows as a red job.

## 1. Architecture verdict record
- **Proposal: reuse, no new record.** For a PR that changes `src/`, the line is `recorded` when a ticket the PR closes has either (a) an events row `phase: Architecture-Verify`, `agent: architecture-reviewer`, `status: ok|failed`, or (b) a gate-ledger row `gate_id: Architecture-Verify:verdict`. Otherwise `missing`.
- Not counted: rows whose agent is the closer (`claude`, `implementer`), folded `skipped` rows, and `Review` events.
- The line prints who, status or verdict, and the ticket, per closing ticket, and names closing tickets without one. It does not judge the diff or the value: `failed` and `NEEDS_CHANGES` are still `recorded`, with the value shown.
- **When recorded:** at close, on the branch (`--events` in `record_hand_orchestrated_closure.py`), or in any later commit pushed to the PR. So it can read `recorded` on the first run. `record_review.py` is not used: it records Review, after the PR exists.
- **Expected on day one:** `missing` on every src PR (0 of 25 src commits in the last 50 closing commits). Seats must start recording it; the docs line says how. The record is self-reported and not bound to a head SHA; the line says so.
- A PR that changes `src/` and closes no ticket reads `missing`.
- **Designer decision needed:** whether one recorded ticket is enough for a multi-ticket PR. Proposed: the PR line is `recorded` if at least one closing ticket has it, with the others listed, because a squash diff cannot assign `src/` paths to tickets.

## 2. The test-scope floor from CI
- Required directories: `expected_test_dirs_for` over the PR's changed files (reused unchanged).
- Covering jobs for directory D: `parse_job_pytest_paths` tokens equal to D, a parent of D, or `tests`, over PR-eligible jobs. Split lanes: when several jobs name D with ignore globs (the two tools lanes), **all** must pass. Rule: every covering job counts; D passes only if each one passed or has an accepted skip.
- A job that names only files or subdirectories of D gives `partial`; none gives `not in any PR lane`.
- Per D: `ran, passed` | `flag: <lane> failed|cancelled` | `skipped (unchanged re-sync; passed on <sha>)` | `flag: skipped, unexplained` | `flag: not in any PR lane` | `unknown`.
- Skip reasons, from `NEEDS_JSON` (`needs.<job>.result` and the two gates' outputs):
  - `pr_content_unchanged == 'true'` and the job reads `resync-gate`: unchanged re-sync. To say it "ran on the prior content head", the step walks earlier `Tests` runs of the PR's branch (`actions: read`), newest first, at most 10, to the first run where that job concluded `success`, and prints that SHA; a failure there is a flag; none found is `unknown`.
  - its `changed-files` flag is not `'true'`: no affected path.
  - `scenario-lane` with `run_perf_cert_arena == 'true'`: covered by perf-cert-arena, judged by that job.
  - anything else: `unexplained`.
- Printed limits: lanes deselect `slow` and `extra_slow`; N changed `src/` files have no mapping (the count and up to 5 names); CI results are PR-wide, so the per-ticket sub-line lists each closing ticket with the PR's directory results.
- **For the planner and designer:** as investigation §3 shows, this line will rarely fire. OD-5 condition 1 is the floor "the pipeline enforces", which judges the closer's command. If they want that too, a second column "ticket's Test Summary names the directory (self-reported)" is cheap with `_directory_is_covered`. It is **not in this plan** unless asked.
- Layer 1 is the same per-directory table. Layer 2: when `tools/`, `.claude/workflows/` or `.claude/agents/` change, the results of `tools-a-e`, `tools-f-z`, `agent-orchestration`, with the same skip reasons. Condition 7 flags when a changed `src/` path's directory is not `ran, passed` or an accepted skip.

## 3. The job
- `needs`: all 21 other jobs. **Exclusion list: empty.** Reasons per odd job: `simq-grade-drift` is skipped on a PR at once, so it costs no wait there; on main and nightly the gate waits for it. `code-health-sarif` is `continue-on-error`, so it reports success even when it fails; the summary prints it as `advisory, result not meaningful`. `typecheck`, `code-health` and the two gate jobs are ordinary needs. The exclusion-list mechanism stays in the drift test, with zero entries.
- `if: always()` is the only job-level condition. Steps: on non-`pull_request` events, one step prints "nothing checked on <event>" and the others are skipped by step `if`.
- **Cancelled runs:** `always()` also runs on a cancelled run, including one cancelled by `cancel-in-progress`. When any need is `cancelled`, the step prints "run cancelled or a lane cancelled: those lanes are unknown", lists them as `cancelled`, skips the API reads and exits 0.
- **Wait cost:** the job starts when the slowest lane ends (8 green runs: 359-717 s wall) and adds its own queue, checkout, `uv sync` and run time; not measured, to be measured from the first PR run and written in the close. `timeout-minutes: 10`. It is the 22nd job on a plan that runs 20 at once, but it starts after the others, so it does not compete with them.
- Environment: checkout with `fetch-depth: 0` (pinned SHA), the same pinned `setup-uv`, one `uv sync --locked --no-install-project --no-group lint`.
- Values reach the script only through `env:`: `NEEDS_JSON: ${{ toJSON(needs) }}`, event name, base and head SHA, PR number, repository, token. No `${{ }}` inside `run:`.
- Output: the markdown summary goes to `$GITHUB_STEP_SUMMARY`. Ticket text is never printed raw: ids, enum values and evidence cut to one line with markdown and leading `::` neutralised, so ticket text cannot become a workflow command.
- Header lines: head SHA, every needed job's result, governing paths, and "report-only; 'required' means owner practice while M1 is deferred; this code and its path list come from the PR itself (§28a residual)".

## 4. Which tickets a PR closes
- `base = merge-base(base.sha, head.sha)`. A ticket is **closed by the PR** when a file named `TCK-*.md` exists under `agent-working/tickets/done/` (any depth) at head and **no file of that name** exists under `done/` at base. Names, not git's rename detection.
- So: moves from todos/inprogress count, with or without edits; a flat-to-folder move inside `done/` does not; an epic folder moving into `done/` counts its not-previously-done tickets; done files merely edited do not. `SEQUENCE.md` and other non-ticket files are ignored.
- Disposition closure: conditions 2 and 7 `NA (disposition)` when the fields are valid and the PR changes no `src/`; with `src/` changes in a PR that also closes other tickets it is `unknown`, not a flag.
- Epic tier: condition 2 `NA (epic)`, floor `NA (epic)`.
- No closed ticket: the ticket conditions print one "no ticket closed" line; lanes, layer 2, governing paths and the arch line still print.

## 5. Conditions
| §28 | Reuse | New or replaced | Known false-positive shapes |
|---|---|---|---|
| 1 | `check_ticket_finalized`; `check_ticket_location_consistency` + `validate_file` on the done path | none | a tag or layer registered later than an old ticket (replay uses that commit's registries) |
| 2 | `check_migration_complete` with dirs injected | disposition src test from the PR diff | stored artifacts kept under another id (shared investigation folders) |
| 3 | `check_working_log_exactly_one_row` | none | a row still in an unmerged shard of another branch reads as no row |
| 4 | `check_ticket_field_values_valid` | none | old tickets with free-text priority, replay only |
| 5 | the section parsers and `_prose_docs_paths` | post-close judge: artifacts from `stored_artifacts/`, touched set = PR diff; reverse direction compares with the **union** of all closing tickets' declarations; `docs/REGISTRY.yaml` excluded | ride-along docs edits (planner filings, hygiene) that no closing ticket declares; a required doc changed in an earlier PR; hotfix has no forward half |
| 7 | §2 above | | a known-red lane; a lane failing for an unrelated flake; unmapped src (silent, not a flag) |
| 8 | `gate_ledger.load_rows`, `resolved_view`, `unresolved`, filtered to the closing ids | none | a failed hand `cli:done_checker_static` run later passed under the other gate id (no derived outcome); only the closing tickets' rows count |
- Condition 6 prints `off until TCK-20261116-SDLC-CLOSURE-RECORD-AND-EVIDENCE-LAYERS`. No workaround line.
- The tree: CI judges the checked-out merge ref; the diff is base...head.

## 6. Governing paths
`tools.sessions.classify.is_governing_path` over the PR's changed files (classify.py:59-64). No second list.

## 7. OD-12, permissions, forks
- Only when the PR closes at least one ticket. `GET /repos/{repo}/pulls?state=open&per_page=100`, then `GET /pulls/{n}/files?per_page=100` for each other open PR, paged. Another PR "also closes" X when a file named `X.md` has status `added`, or `renamed` from outside `done/`, under `done/`. Today that is 3 calls (2 open PRs); cap 50 other PRs.
- `unknown` on: any API error or non-200, a rate-limit response, more than 50 open PRs, or a PR at the files endpoint's 3000-file limit. `none found` only after every page was read.
- Limit: it compares file names only, and cannot see a closure not yet pushed.
- `permissions`: `contents: read`, `pull-requests: read`, `actions: read` (needed only for the re-sync walk in §2). No `pull_request_target`, no `workflow_run`, no secrets beyond `github.token`.
- Fork and Dependabot PRs get a read-only token, which is all the job needs; if a read is refused, that line is `unknown`.

## 8. E1-replay
- **Selection:** walk `origin/main --first-parent` from the SHA recorded at replay start; take the newest 50 commits that close at least one ticket by §4's rule (parent as base) and have a `(#N)` subject. The list (SHA, PR, tickets) is committed with the report. Today's window reaches back to 2026-11-19.
- **Tree:** for each commit, `git archive` only the needed paths (the closed tickets, their stored artifacts, other copies of those ids, working_log.csv, monitoring shards, registries) into a scratch directory under /mnt/data2, so the real functions run on that tree. Nothing is checked out in the worktree. The squash tree stands in for the head (stated).
- **Lane results:** `gh pr view N` for the head SHA and commits; `runs?head_sha=` for the newest `pull_request` run of test.yml; its jobs with `filter=latest`. Retention is 90 days, so the whole window should be readable; any missing run or job is `unknown`.
- **Skip reasons historically:** the gates' outputs are not in the jobs API. Path skips are recomputed with `ci_lanes.resolve` on the PR diff and marked `inferred`. A re-sync skip is inferred by finding an earlier PR commit whose run passed that lane; otherwise `unknown`. The workflow at that commit is the one parsed.
- **OD-12:** `unknown (open PR set at that time is not replayable)`.
- **Cost:** about 3 to 10 API calls per PR, under 500 in all (limit 5000/h); stop and report on a rate-limit response. No test runs, no heavy job.
- **Report** (stored artifact): per condition and layer, flags, each judged true or false positive with the reason (judged by hand), premature closes, unresolved verdicts; per flagged close, the four pipeline-only checks lacked: floor (this tool), capped-pytest (the ticket's Test Summary names the capped helper; self-reported), independent review (a Review `ok` event or review ref), architecture verdict (§1). How often the floor and verdict lines fired and which were false.

## 9. Files
- New: `tools/gate_checks/post_close_check.py`, `tests/tools/test_post_close_check.py`.
- Edit (agent-working): `tools/delivery/ci_lanes.py` (add the gate job to `GATE_JOBS`) and its test.
- Edit (other owners, in the final workflow commit only): `.github/workflows/test.yml` (testing-planner); `tests/static/test_ci_xdist_in_critical_path_jobs.py` (**a ceiling raise, 21 to 22**; the owner's rule asks each raise to name a retiring ticket, and no ticket retires a job, so it goes to the lead as such), `test_ci_step_summary_reporting.py` (job-name set), `test_ci_registry_resync_skip_jobs.py` (`_references_gate` must mean "skips because of the gate", i.e. the `if`, or exclude the gate job by name, without loosening `SKIP_JOBS`). `route` gives `tests/static/` to rpg, so rpg-planner needs the diff too.
- Docs (unowned): `docs/guides/delivery_process.md`, `docs/testing/migration_ci_lanes.md`.

## Order
1. Pure condition set and floor/arch/OD-12 functions, with tests.
2. Replay mode and its report.
3. Workflow diff and the other owners' test edits last. The diff is shown to testing-planner, rpg-planner and the owner (through lead-planner-u24) **before commit**.

## Clock (AC7)
The 2 weeks start on the first day main carries both lines. The close records that date; it is unknown until the merge, so the close names the PR and the planner fills the date after merge.

## Scope guards
No fail-on-finding, no ruleset, no closure record, no workaround line, no CLAUDE.md edit, no full pytest, no pytest without rpg-planner's slot.
