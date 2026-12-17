---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261116-SDLC-CLOSURE-RECORD-AND-EVIDENCE-LAYERS
artifact_type: plan
tags: [ai, agent-monitoring, observability]
---

# Plan — TCK-20261116-SDLC-CLOSURE-RECORD-AND-EVIDENCE-LAYERS

## Plan Status
PLAN STAGE. No code until agent-working-planner-u24 says yes (dispatch conditions a to e, ticket Implementation Notes). Evidence for each choice is in `investigation.md`.

## 1. L1 location: one file per close
Path: `agent-working/agent-monitoring/closures/<ISO week of close_ts>/<ticket_id>.c1.json`. In this ticket `N` is always 1 (a redone close is not built; the `c<N>` suffix and the `closure_id` keep room for it). One JSON object, keys sorted, LF bytes, trailing newline.
**Refusal across weeks (planner review P1).** The week is in the path, so create-only on the path alone would not refuse a second close in another week. `write_for_close` therefore first globs `closures/*/<ticket_id>.c*.json` across every week directory; if any file matches it returns `exists` and writes nothing. Only then does it write a tmp file in the target directory and create the record with `os.link` (fails with `FileExistsError` if two writers race inside one week; that is also `exists`). A residual window remains only for two processes closing the same ticket in the same instant across a UTC week boundary; it is accepted and named here, and a duplicate there is a visible second file for the reader to report, not a silent overwrite.
Why not a per-week shard family: no concurrent appends, AC1's refusal is a filesystem fact, condition 6 is a path test on the PR's tree, and none of the shard conflict patterns (modify/delete against week close, union duplication, batch-id edge cases, truncation) apply.
Record fields (schema version 1):
`schema` (1), `closure_id` (`<ticket_id>#c<N>`), `ticket_id`, `tier`, `close_ts` (UTC), `base_sha` (merge-base with origin/main, or null), `session_ids` (sorted distinct: the closer plus every `session_id` among the tool rows the closure claimed), `seat_roles` (the same sessions mapped to a role, `unresolved` when not known), `run_ids` (the ticket's run id and `execution_id`), `gate_verdicts` (list of `{gate_verdict_id, gate_id, verdict, outcome|null}` for this ticket from the week's verdict shards, outcome from the latest outcome row), `approval_refs` (list of `ISSUE#COMMENT`, possibly empty), `supersedes` (null; unwritten, reserved), `writer` (`hand` or `pipeline`).
No PR number, head SHA, or CI field: §29a "no self-reference". Secrets and message text never enter a record. Absent optional facts are `null` or `[]`, never guessed.

## 2. The L1 write hook (every failure warns and continues)
- New module `tools/agent-monitoring/closure_record.py`: `build_record(...)`, `write_for_close(...) -> "written" | "exists" | "failed"`, `read_records(root)`, `find_for_ticket(root, ticket_id)`. The function never raises: any exception becomes `"failed"` plus one stderr line starting `WARNING: closure record`.
- Hand path: `record_hand_orchestrated_closure.py` calls it right after the run and event rows are written, before the working_log duplicate check, so a re-run after a partial failure still records. New optional repeatable `--approval-ref ISSUE#COMMENT` (validated shape, `ERROR` before anything is written on a malformed ref, like `--review-ref`). `exists` prints `NOTE: closure record already exists for <ticket>, not written again` and the exit code is unchanged (condition a).
- Pipeline path: Finalize already calls `record_run.py` (its CLI). The hook lives **only in `record_run.main()`**, the CLI entry. It fires when the parsed run row has `execution_mode == "pipeline"` and `final_status == "DONE"`, and calls `write_for_close(writer="pipeline")` inside its own try/except. The discriminator is the row's explicit `execution_mode`, not the workflow name: hand closes also carry workflow `implement-ticket` (`vocabulary.infer_workflow` maps every `TCK-...` id there), so keying on the workflow would mis-label or double-write them (planner review P2). The hand tool imports `record_run` only for `validate_record` and `compute_duration_s` and never calls `main()`, and its run rows carry `execution_mode: "hand"`. So a hand close reaches exactly one writer, with `writer=hand`. `.claude/workflows/implement-ticket.js` is not edited (unowned here; no prompt text changes).
- `work close` (when it exists) calls `write_for_close` too; nothing here depends on it.
- The close must not become non-zero or slower for RPG seats: one directory create, one small file, one `git merge-base` with a 5 s timeout.

## 3. L2: the derived view
New `tools/agent-monitoring/closure_view.py build`. Read-only; writes only to stdout or `--out`; never to a tracked path by default. Not committed.
Inputs, in order: (a) L1 files from `--ref <git ref>` (read as blobs with `git ls-tree` and `git show`, so the retro can read origin/main) or the working tree by default; (b) `working_log.csv` row for the ticket; (c) runs and gate_verdicts shards for run, verdict and outcome facts; (d) git: `git log --diff-filter=A --format=%H%x09%s -- <L1 path>` on the ref gives the squash commit, and `(#N)` at the end of its subject gives the PR number, no API call; (e) `gh`, read-only, through an injected `run_command` (the `pr_status.py` pattern): per distinct PR, `gh pr view N --json number,state,mergedAt,mergedBy,mergeCommit,headRefOid,reviews,latestReviews`, and `gh api repos/{owner}/{repo}/commits/<headRefOid>/check-runs --paginate`. No token appears in any output.
Output: JSONL, one row per `closure_id`, rows sorted by `closure_id`, keys sorted, no wall-clock field. A row holds the L1 facts plus `pr`, `head_sha`, `merge_sha`, `merged_by`, `review_ids`, `ci` (`{total, success, failure, pending}` from check-runs) and `links` (booleans: ticket, session, pr, ci, decision). A fact that cannot be read is `null` with a `missing` list entry naming the reason (`no_l1`, `no_pr`, `gh_unavailable`, `no_fixture`); never a guess.
Determinism: same inputs, same bytes. Offline: `--gh-fixture <dir>` replaces `run_command` with a fixture reader keyed by the sanitised command (a missing fixture is `no_fixture`, not an error). A close with no L1 (before this ticket) appears with `no_l1` and `links.ticket` false; AC2 tests this. Condition: the test twice-builds and compares bytes.

## 4. L3: the week-close append
New `tools/agent-monitoring/closure_integration.py append --week W`, called by `week_close.py` after the fold and before the doc drift summary, skippable with `--no-integration`. It runs the L2 build on origin/main (or the local main ref), keeps rows whose PR is merged, and appends to `agent-working/agent-monitoring/data/<week being closed>/closure_integration.jsonl`: `closure_id, ticket_id, close_week, pr, merge_sha, merged_by, merged_at, final_head_sha, ci_result, check_attempts, review_ids`. Rules: append-only, never rewrites a line, dedupe on `(closure_id, merge_sha)`, rows ordered by `closure_id`. A closure whose PR is not merged yet, or whose facts could not be read, is skipped and picked up by a later week close (catch-up goes into the then-closing week's file, with `close_week` naming the original week). A closure with an existing row is not appended again. Failure: warn, the fold already done is kept, week close exit code unchanged. No post-merge bot: the append rides the retro or week-close PR as today. `gh` unavailable gives a warning and no rows.
(The L3 file sits under `data/*/*.jsonl`, so `merge=union` already applies; single writer per week keeps it conflict-free. Walkers of `data/<week>/` were checked for known-kind lists and unexpected-file checks: see investigation.md, "Decision 4 evidence". None folds, flags or refuses the new name.)

## 5. Condition 6 on, report-only
In `post_close_check.py` replace `CONDITION_6` with a real check for each ticket the PR moves to done: `recorded` when a `closures/*/<ticket>.c*.json` exists in the PR tree and parses with schema 1; `missing` when none exists; `unknown (read failed ...)` through the existing `_guard`. Still report-only: exit 0 whatever it finds, no job outcome changes, no workflow file edit (condition b). A ticket whose done/ move predates the record is not in the PR's changed set, so nothing reads as missing for old closes.

## 6. Schema and the compat reader
`docs/agent-monitoring/schema.md` gets a "Closure record (L1)", "Derived view (L2)" and "Integration rows (L3)" section: fields, types, the optional-field rule, week-directory layout, and the statement that closes before this ticket have no record. `closure_record.read_records` and `closure_view` tolerate a missing directory, an unparseable file (counted, skipped), an unknown `schema` (skipped, counted), and absent optional keys.

## 7. E5, after landing
Not a merge blocker. Proposal: the planner files a child ticket for the measurement (so this ticket can close at merge with AC4 named as deferred). Method: once at least 10 closes have an L1 record **and** a merged PR, with `close_ts` after the merge time of this PR, run `closure_view.py e5 --since <merge ts> --n 10 --ref origin/main`. It takes the first 10 by `close_ts` (not chosen by outcome), builds the chains, and writes `agent-working/stored_artifacts/<E5 ticket>/e5_chains.md` and `e5_chains.jsonl` (never `.json`: `.gitignore` drops stored_artifacts `*.json`). Each chain gets five links (ticket, session, PR, CI, decision); each missing link is named with its reason. The target (at least 95% complete chains) is reported, not tuned. Expected timing at 100 to 270 closes a week: within days of landing.

## 8. File list (code stage)
New:
- `tools/agent-monitoring/closure_record.py`
- `tools/agent-monitoring/closure_view.py` (build and e5)
- `tools/agent-monitoring/closure_integration.py`
- `tests/tools/test_closure_record.py`, `tests/tools/test_closure_view.py`, `tests/tools/test_closure_integration.py`
- `tests/tools/fixtures/closure_view/` (gh JSON fixtures)
- `agent-working/agent-monitoring/closures/` (runtime data; first record is this ticket's own close)
Changed:
- `tools/agent-monitoring/record_hand_orchestrated_closure.py` (hook, `--approval-ref`)
- `tools/agent-monitoring/record_run.py` (pipeline hook on a DONE row)
- `tools/agent-monitoring/week_close.py` (L3 call, `--no-integration`)
- `tools/gate_checks/post_close_check.py` (condition 6)
- `docs/agent-monitoring/schema.md`
- the existing test files for the closure tool, `record_run`, `week_close` and `post_close_check` (a few rows each)
- this ticket and its staging artifacts (moved to stored_artifacts at close), docs/REGISTRY.yaml (regenerated), monitoring shards.

Confirmations: no path under `src/`, `docs/mechanics/`, `docs/engine/` or `docs/parity_ledger/`; no CLAUDE.md change; no `.github/workflows` change; no `.claude/settings.json` change; no `.gitattributes` change; no `implement-ticket.js` change. The open M1 PR (#1154, branch rpg-places-s3-leads-without-coords) changes `src/`, `tests/unit`, its ticket files and its own monitoring shards; none of the paths above is among them (checked with `gh pr view 1154 --json files` on 2026-12-17).
Routing notes for the planner: `agent-working/agent-monitoring/closures/**` and `.claude/workflows/implement-ticket.js` are **unowned** by `route`, and `tests/tools/**` is split. The closures directory is data written by tools, like the existing shards. If the planner wants an ownership line for it, that is a registry edit outside this ticket.

## 9. Tier and sequencing
Standard. One PR, one batch. Order inside the batch: closure_record (+tests) → hook in the two writers → L2 → L3 + week close → condition 6 → schema.md → docs-registry. This ticket's own close writes the first record (the hook is in the tool that closes it).
Host use at code stage: scoped tests only (the new test files plus the four existing ones listed), after checking `lib/busy_gate.sh` and the rpg-planner slot; nothing heavy while R3a's SimQ re-pin holds the host.
