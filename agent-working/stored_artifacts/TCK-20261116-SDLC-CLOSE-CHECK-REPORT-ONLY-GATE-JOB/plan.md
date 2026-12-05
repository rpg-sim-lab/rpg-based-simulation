---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261116-SDLC-CLOSE-CHECK-REPORT-ONLY-GATE-JOB
artifact_type: plan
tags: [ai, delivery, governance, testing]
---

# Plan

Step 1 deliverable, revised 2026-12-04 to fold in the planner's review R1-R9 (`/mnt/data2/tmp-u24/gate_job_plan/planner_plan_review_651b359a6.md`, sha256 prefix ce6f1bea; summary in investigation.md, "Planner review") and the owner's answers (#715 7300604743). `[Rn]` marks text that a review item changed. No code until the planner has reviewed this round. Numbers refer to the dispatch's nine questions. Evidence is in investigation.md.

## Shape
- New module `tools/gate_checks/post_close_check.py` (agent-working): pure functions plus a CLI with one mode, `ci`. `done_checker_static.py` and its tests stay unchanged; the module imports its reusable functions. `[R5]` The replay is not a mode of this module: it is a one-off kit (§8).
- Every line it prints has one of: `pass`, `flag`, `missing`, `recorded`, `skipped (<reason>)`, `NA (<reason>)`, `unknown (<reason>)`. An error reading anything is `unknown`, never `pass` (AC9).
- Exit 0 whatever the findings. An unhandled exception exits non-zero, so a crash shows as a red job.

## 1. Architecture verdict record
- **Reuse, no new record (planner R2: reuse as proposed).** For a PR that changes `src/`, a closing ticket has a record when it has either (a) an events row `phase: Architecture-Verify`, `agent: architecture-reviewer`, `status: ok|failed`, or (b) a gate-ledger row `gate_id: Architecture-Verify:verdict`.
- `[R2]` **Multi-ticket PR (planner ruling; the designer may reopen it):** the line prints `recorded n of m closing tickets` and lists both sets. It reads `recorded` only when n >= 1, and a PR where n < m never prints a bare `recorded`. n = 0 prints `missing`.
- `[R2]` Rows by any other agent (`claude`, `implementer`, `architecture-reviewer-shadow`, `self-review`, the orchestrator) are not counted but are named as `self-recorded`. Folded `skipped` rows and `Review` events are not counted and not named.
- `[R2]` A review in a PR comment is not read; the line says so.
- The line prints who, status or verdict, and the ticket. It does not judge the diff or the value: `failed` and `NEEDS_CHANGES` are still recorded, with the value shown. The record is self-reported and not bound to a head SHA; the line says so.
- **When recorded:** at close, on the branch (`--events` in `record_hand_orchestrated_closure.py`), or in any later commit pushed to the PR. `record_review.py` is not used.
- **Day one (owner, #715 7300604743 item 2: "Ship it, decide after M1"):** the line ships reading `missing` on src PRs (0 of the last 25 src-changing closes carry a record). There is no change to RPG practice during M1, and no docs line asks seats to start recording. Whether to add reviews or delay the clock is decided when M1 ends.
- A PR that changes `src/` and closes no ticket reads `missing`.

## 2. The test-scope floor: two lines
Required directories for both lines: `expected_test_dirs_for` over the changed files (reused unchanged). CI results are PR-wide, so each closing ticket gets the PR's directory results on a sub-line.

### 2a. From CI lanes (kept)
- Covering jobs for directory D: `parse_job_pytest_paths` tokens equal to D, a parent of D, or `tests`, over the jobs that run on a PR. Split lanes: when several jobs name D with ignore globs (the two tools lanes), **all** must pass. D passes only if each covering job passed or has an accepted skip.
- A job that names only files or subdirectories of D gives `partial`; none gives `not in any PR lane`.
- Per D: `ran, passed` | `flag: <lane> failed|cancelled` | `skipped (unchanged re-sync; passed on <sha>)` | `flag: skipped, unexplained` | `flag: not in any PR lane` | `unknown`.
- Skip reasons, from `NEEDS_JSON` (`needs.<job>.result` and the two gates' outputs):
  - `pr_content_unchanged == 'true'` and the job reads `resync-gate`: unchanged re-sync. The step walks earlier `Tests` runs of the PR's branch (`actions: read`), newest first, at most 10, to the first run where that job concluded `success`, and prints that SHA. A failure there is a flag; none found is `unknown`.
  - its `changed-files` flag is not `'true'`: no affected path.
  - `scenario-lane` with `run_perf_cert_arena == 'true'`: covered by perf-cert-arena, judged by that job.
  - anything else: `unexplained`.
- `[R9a]` A lane is `unknown (no result)` when it is in the parsed `test.yml` job list but absent from NEEDS_JSON. The check runs against the parsed job list, not against the JSON's keys.
- `[R4]` A single lane `cancelled` in a run that is not itself cancelled (for example a timeout) is that lane's result only; the API reads still happen.
- Printed limits: lanes deselect `slow` and `extra_slow`; N changed `src/` files have no mapping (the count and up to 5 names).
- Layer 2: when `tools/`, `.claude/workflows/` or `.claude/agents/` change, the results of `tools-a-e`, `tools-f-z` and `agent-orchestration`, with the same skip reasons. Condition 7 flags when a changed `src/` path's directory is not `ran, passed` or an accepted skip.

### 2b. `[R1]` From the closer's recorded run (new)
- Why: the miss behind OD-5 condition 1 (#931, `od5_evidence_pack.md:45`) was a hand-scoped run before the push, which CI then caught. A floor read from CI lanes cannot fire on it by construction.
- Per closing ticket: required directories against the run commands recorded in that ticket's `## Test Summary`, using `_directory_is_covered` (whole directory). A command naming `tools.delivery.ci_lanes` counts as `ci_lanes run claimed`.
- Values per directory: `named` | `partial (files only)` | `not named` | `no command recorded`.
- The line says it is self-reported. No Test Summary text is printed, only directories and values.
- The replay counts 2a and 2b separately. 2b is expected to be noisy; the replay measures how noisy.

## 3. The job
- `needs`: all 21 other jobs. **Exclusion list: empty.** `simq-grade-drift` is skipped on a PR at once, so it costs no wait there. `[R9b]` `code-health-sarif` is `continue-on-error`, so the summary prints its line as `continue-on-error, result not meaningful`. `typecheck`, `code-health` and the two gate jobs are ordinary needs. The exclusion-list mechanism stays in the drift test, with zero entries.
- `[R9c]` The dispatch's "6 informational jobs" was the planner's error (review R9c); every job is treated by name.
- Job-level `if: always()` is the only job condition.
- `[R4]` **Steps and cancellation:** the first step, before checkout and `uv sync`, has `if: cancelled()`: it prints "run cancelled: nothing checked" and does nothing else. Every other step has `if: ${{ !cancelled() }}`. Why: `always()` keeps a superseded run alive in a `cancel-in-progress` group, so a re-push would wait for it. With the first step alone running on cancel, the wait is seconds, not minutes.
- On non-`pull_request` events, one step prints "nothing checked on <event>" and the others are skipped by step `if`.
- **Wait cost:** the job starts when the slowest lane ends (8 green runs: 359-717 s wall) and adds its own queue, checkout, `uv sync` and run time. That cost is not measured yet; it is measured from the first PR run and written in the close. `timeout-minutes: 10`.
- **Ceiling (owner, #715 7300604743 item 1: "Yes, raise to 22 (Recommended)"):** `MAX_JOB_COUNT` 21 to 22 in `tests/static/test_ci_xdist_in_critical_path_jobs.py`, for this one aggregate job only. No retiring ticket is claimed. If the job is dropped, the ceiling returns to 21. `[R8]` No workflow commit was made before that answer, and the answer is now in.
- Environment: checkout with `fetch-depth: 0` (pinned SHA), the same pinned `setup-uv`, one `uv sync --locked --no-install-project --no-group lint`.
- Values reach the script only through `env:`: `NEEDS_JSON: ${{ toJSON(needs) }}`, event name, base and head SHA, PR number, repository, token. No `${{ }}` inside `run:`.
- Output: the markdown summary goes to `$GITHUB_STEP_SUMMARY`. Ticket text is never printed raw: only ids, enum values and evidence cut to one line, with markdown and a leading `::` neutralised, so ticket text cannot become a workflow command.
- Header lines: head SHA, every needed job's result, governing paths, and "report-only; this code and its path list come from the PR itself (§28a residual)". `[R9f]` Wherever the job, docs or ticket say "required", the words "owner practice" go with it ("required by owner practice while M1 is deferred"); no text names a required check without them.

## 4. Which tickets a PR closes
- `base = merge-base(base.sha, head.sha)`. A ticket is **closed by the PR** when a file named `TCK-*.md` exists under `agent-working/tickets/done/` (any depth) at head and **no file of that name** exists under `done/` at base. The rule uses names, not git's rename detection.
- So: moves from todos/inprogress count, with or without edits; a flat-to-folder move inside `done/` does not; an epic folder moving into `done/` counts its not-previously-done tickets; done files merely edited do not. `SEQUENCE.md` and other non-ticket files are ignored.
- Disposition closure: see §5a. Epic tier: condition 2 `NA (epic)`, floors `NA (epic)`.
- No closed ticket: the ticket conditions print one "no ticket closed" line; lanes, layer 2, governing paths and the arch line still print.

## 5. Conditions
| §28 | Reuse | New or replaced | Known false-positive shapes |
|---|---|---|---|
| 1 | `check_ticket_finalized`; `check_ticket_location_consistency` + `validate_file` on the done path | none | none from registries: they are read from the code checkout and are append-only, so an old ticket's tags are still registered |
| 2 | `check_migration_complete` with dirs injected, **only for non-disposition tickets** (§5a) | disposition src test from the PR diff | stored artifacts kept under another id (shared investigation folders) |
| 3 | `check_working_log_exactly_one_row` (csv and data root injected) | none | a row still in an unmerged shard of another branch reads as no row |
| 4 | `check_ticket_field_values_valid` (ticket path injected) | none | old tickets with free-text priority, replay only |
| 5 | the section parsers and `_prose_docs_paths` | post-close judge: artifacts from `stored_artifacts/`, touched set = PR diff; the reverse direction compares with the **union** of all closing tickets' declarations; `docs/REGISTRY.yaml` excluded | ride-along docs edits (planner filings, hygiene) that no closing ticket declares; a required doc changed in an earlier PR; hotfix has no forward half |
| 7 | §2a | | a known-red lane; a lane failing on an unrelated flake; unmapped src (silent, not a flag) |
| 8 | `gate_ledger.load_rows`, `resolved_view`, `unresolved`, filtered to the closing ids | none | a failed hand `cli:done_checker_static` run later passed under the other gate id (no derived outcome); only the closing tickets' rows count |
- Condition 6 prints `off until TCK-20261116-SDLC-CLOSURE-RECORD-AND-EVIDENCE-LAYERS`. No workaround line.
- The tree: CI judges the checked-out merge ref; the diff is base...head.

### 5a. `[R6]` Tree root, git and cwd
- `check_migration_complete` calls `_disposition_migration_result` first (`done_checker_static.py:1189-1192`), which calls `_git_touched_paths` (698, `git status` plus the ticket's own commits since `origin/main`). Injecting directories does not avoid it. So the module reads `## Disposition` itself first, with `parse_body_section` and `check_disposition_fields`, on the ticket file it already resolved:
  - fields present and invalid: condition 2 `flag (disposition fields invalid)`;
  - valid and the PR diff has no `src/`: conditions 2 and 7 `NA (disposition)`;
  - valid, `src/` in the PR diff and the PR closes other tickets: `unknown (src in a mixed PR)`; with no other closing ticket: `flag (disposition with src)`.
  - In every one of those cases `check_migration_complete` is **not called**. It is called only for tickets with no `## Disposition` section, and then it returns before any git read.
- Every reused function that reads git or a cwd-relative path, and how the root is set:

| Function (done_checker_static.py unless named) | Reads | Root |
|---|---|---|
| `check_ticket_finalized` (1226), via `_ticket_file_candidates` (861) | `TICKETS/{done,inprogress,todos}` relative to cwd | the module runs every check inside `with _in_tree(root):` (chdir, restored in `finally`) |
| `_find_ticket_file` / `_resolve_ticket_body_path` (871, 879) | same | same |
| `check_migration_complete` (1189) | `STAGING_ARTIFACTS`, `STORED_ARTIFACTS` defaults | dirs passed explicitly as `root/...`; never called for a disposition ticket |
| `_disposition_migration_result` (1158), `_git_touched_paths` (698) | `git status`, `git log` in cwd | **never called** by the module |
| `check_working_log_exactly_one_row` (1264) | `TICKETS/working_log.csv`, `AGENT_MONITORING/data` | both passed explicitly |
| `check_ticket_field_values_valid` (491) | ticket path | passed explicitly |
| `validate_file` / `check_ticket_location_consistency` (validate_frontmatter) | ticket path; tag and layer registries from the code checkout (`tag_registry._DEFAULT_ROOT`, `layer_registry._DEFAULT_ROOT` = the tools' own repo) | path explicit; registries come from the code, not the tree (append-only, see the §5 table) |
| `gate_ledger.load_rows` | `AGENT_MONITORING/data` | root passed explicitly |
- In CI the root is the checkout, so the chdir is a no-op. Tested on a tree that is not a git repository (test plan T16): no check reads git, and a git-dependent path would show as `unknown`.

## 6. Governing paths
`tools.sessions.classify.is_governing_path` over the PR's changed files (classify.py:48-64). No second list.

## 7. OD-12, permissions, forks
- Only when the PR closes at least one ticket. `GET /repos/{repo}/pulls?state=open&per_page=100`, then `GET /pulls/{n}/files?per_page=100` for each other open PR, paged. Another PR "also closes" X when a file named `X.md` under `done/` has status `added`, or `renamed` from outside `done/`. Cap: 50 other PRs.
- `unknown` on: any API error or non-200, a rate-limit response, more than 50 open PRs, or a PR at the files endpoint's 3000-file limit. `none found` only after every page was read.
- Limit: it compares file names only, and cannot see a closure not yet pushed.
- `permissions`: `contents: read`, `pull-requests: read`, `actions: read` (the last only for the re-sync walk in §2a). No `pull_request_target`, no `workflow_run`, no secrets beyond `github.token`.
- Fork and Dependabot PRs get a read-only token, which is all the job needs; if a read is refused, that line is `unknown`.

## 8. E1-replay `[R5]`
- **A one-off kit, not main code (owner rule 11-27):** `replay_close_checks.py` on branch `evidence/close-check-replay-kit`, cited by commit SHA. It imports `tools.gate_checks.post_close_check` from main and adds only selection, tree materialisation, the Actions reads and the report. Test T15 lives on that branch with it. The report (stored artifact) and its PR list come in this PR.
- **Before it runs:** the lead's S9 record naming the kit SHA, and a host go from rpg-planner.
- **Selection:** walk `origin/main --first-parent` from the SHA recorded at replay start; take the newest 50 commits that close at least one ticket by §4's rule (parent as base) and have a `(#N)` subject. Today's window reaches back to 2026-11-19.
- **Tree:** per commit, `git archive` of only the needed paths (the closed tickets, their stored artifacts, other copies of those ids, working_log.csv, monitoring shards) into a `tempfile.TemporaryDirectory(dir="/mnt/data2/tmp-u24")`. The tool removes it itself, so nothing is left to delete. Nothing is checked out in the worktree. The squash tree stands in for the head (stated in the report). Registries come from the kit's code checkout (§5a).
- **Lane results:** `gh pr view N` for the head SHA and commits; `runs?head_sha=` for the newest `pull_request` run of test.yml; its jobs with `filter=latest`. Retention is 90 days, so the window should be readable; any missing run or job is `unknown`.
- **Skip reasons historically:** the gates' outputs are not in the jobs API. Path skips are recomputed with `ci_lanes.resolve` on the PR diff and marked `inferred`. A re-sync skip is inferred from an earlier PR commit whose run passed that lane; otherwise `unknown`. The workflow parsed is the one at that commit.
- **OD-12:** `unknown (open PR set at that time is not replayable)`.
- **Cost:** about 3 to 10 API calls per PR, under 500 in all (limit 5000/h); stop and report on a rate-limit response. No test runs, no heavy job.
- **Report:** per condition and layer: flags, each judged true or false positive with the reason (by hand), premature closes, unresolved verdicts. Floor lines 2a and 2b are counted separately (R1). Per flagged close, which of the four pipeline-only checks were missing: floor (2a and 2b), capped-pytest (the Test Summary names the capped helper; self-reported), independent review (a Review `ok` event or review ref), architecture verdict (§1). How often the floor and verdict lines fired and which firings were false.

## 9. Files
- New (this PR): `tools/gate_checks/post_close_check.py`, `tests/tools/test_post_close_check.py`, the replay report under `stored_artifacts/`.
- Not in this PR: the replay kit and T15 (branch `evidence/close-check-replay-kit`).
- Edit (agent-working): `tools/delivery/ci_lanes.py` (add the gate job to `GATE_JOBS`) and its test.
- `[R9d]` Unchanged: `tools/gate_checks/done_checker_static.py`. The close shows `git diff --stat origin/main -- tools/gate_checks/done_checker_static.py` empty.
- Edit (other owners, in the final workflow commit only): `.github/workflows/test.yml` (testing-planner); `tests/static/test_ci_xdist_in_critical_path_jobs.py` (21 to 22, owner-approved, §3), `test_ci_step_summary_reporting.py` (job-name set), `test_ci_registry_resync_skip_jobs.py` (`_references_gate` must mean "skips because of the gate", i.e. the `if`, or exclude the gate job by name, without loosening `SKIP_JOBS`). `route` gives `tests/static/` to rpg, so rpg-planner sees the diff too.
- Docs (unowned): `docs/guides/delivery_process.md`, `docs/testing/migration_ci_lanes.md`.

## Order
1. Pure condition set, the two floors, the arch line and OD-12, with tests (T1-T14, T16).
2. The replay kit on its evidence branch; the S9 and host go; the run; the report into this PR.
3. The workflow diff and the other owners' test edits last. The diff is shown to testing-planner, rpg-planner and the owner (through lead-planner-u24) **before commit**.

## Evidence for AC2 and AC5 `[R7]`
Planner ruling, dated in the ticket's Implementation Notes: no throwaway PRs. Before merge: this PR's own run, plus `ci` mode run locally against three merged PRs' real diffs (docs only; tools only; src and tests), with their real lane results as NEEDS_JSON. After merge: the first natural docs-only, tools-only and src PRs are quoted on the epic. The ticket closes with that stated as a known gap.

## Clock (AC7) `[R9g]`
The 2 weeks start on the first day main carries both lines. The close says plainly that the clock has **not** started; the planner records the date after merge.

## Scope guards
No fail-on-finding, no ruleset, no closure record, no workaround line, no CLAUDE.md edit, no RPG practice change, no full pytest, no pytest without rpg-planner's slot. `[R9e]` Main was merged in first (2026-12-04, clean; REGISTRY regenerated by the driver).
