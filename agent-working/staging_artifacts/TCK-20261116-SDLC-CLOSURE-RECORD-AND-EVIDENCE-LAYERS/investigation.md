---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261116-SDLC-CLOSURE-RECORD-AND-EVIDENCE-LAYERS
artifact_type: investigation
tags: [ai, agent-monitoring, observability]
---

# Investigation — TCK-20261116-SDLC-CLOSURE-RECORD-AND-EVIDENCE-LAYERS

Plan stage only (dispatch from agent-working-planner, 2026-12-17). Every claim below was read on branch agent-working-closure-record-layers (origin/main 3699fa408 plus the ticket commit). Nothing was run that is heavy; no tests were run.

## What exists today

| Fact | Evidence |
|---|---|
| The hand closure tool writes a run row, event rows and one working_log row. It writes each through a shared resolver to a **per-branch shard** `agent-working/agent-monitoring/data/<ISO week>/<batch id>.<kind>.jsonl`. | `record_hand_orchestrated_closure.py` main (resolve_write_target for runs and events), `monitoring_batch_identifier.resolve_write_target` |
| The tool exits 1 on a duplicate working_log row, after the run and event rows are already written. | same file, `_existing_row_for` branch |
| Its session facts: `CLAUDE_CODE_SESSION_ID` (the closer) and `Resolution.claimed`, the tool rows the closure claimed (each carries a `session_id`). Roles come from `session_role.stamp`. | `hand_closure_time.py`, `session_role.py` |
| Gate verdict rows carry `gate_verdict_id`, `ticket_id`, `session_id`, `verdict`, `blocking`; outcome rows reuse the id with an `outcome` (accepted, fixed_and_rerun, rerun_no_change, overridden, stopped). | `gate_verdicts.py` (`REQUIRED_FIELDS`, `OUTCOMES`) |
| Owner-approval comment ids are not recorded anywhere structured. They appear in free text: `--path-note` (required for owner_directed) and `--review-ref PR#COMMENT` (the planner review). | closure tool arguments |
| The pipeline (`implement-ticket.js`, Finalize) does **not** call the hand closure tool. Its monitoring-write agent calls `record_run.py` and `record_events.py` ("Step 3 — write run record"). | `.claude/workflows/implement-ticket.js` around the monitoring-write step |
| Week close folds every per-branch shard into the canonical per-week files, deletes the shards, and refuses the current or unfinished week. A shard that arrives after its week closed is folded by the next close (the "late-shard policy"). | `week_close.py` docstring, `CLOSE_KINDS` |
| Data shards use `merge=union` (`.gitattributes`: `agent-working/agent-monitoring/data/*/*.jsonl text eol=lf merge=union`). Union only collapses a duplicate when both sides' lines are byte-identical; CRLF and re-sorted rows break it. | `.gitattributes` comments |
| Close check condition 6 is a constant string: `CONDITION_6 = "off until TCK-20261116-SDLC-CLOSURE-RECORD-AND-EVIDENCE-LAYERS"`. | `tools/gate_checks/post_close_check.py:75`, used at line 211 |
| `pr_status.py` already has an injectable `run_command` (`CommandResult`, `default_run_command`) so every `gh` branch is tested without the network. | `tools/delivery/pr_status.py` |
| Squash merges: the commit subject on main ends `(#N)` (for example `(#1145)`). The PR number of a merged close is therefore readable from git with no API call. | `git log origin/main` |
| Close rate: working_log.csv shows 91 to 274 rows per week in W38 to W44 (earlier weeks; later rows still sit in pending shards). `agent-working/tickets/done/` holds 3450 entries. | working_log.csv, directory count |
| `.gitignore` drops `agent-working/stored_artifacts/**/*.json` (except manifest.json). A `.json` evidence artifact there never reaches the remote. | `.gitignore` lines 241-242 |

## Decision 1 evidence: where L1 lives

Option A, one file per close: `agent-working/agent-monitoring/closures/<ISO week>/<ticket id>.c<N>.json`.
Option B, a new shard family `closure_records` in the per-branch, per-week machinery (folded by week close).

| Concern | A: one file per close | B: per-branch shard family |
|---|---|---|
| Concurrent appends | None. A file is created once and never appended. | None until week close, then the shard is folded into a shared canonical file. |
| AC1, "a second write is refused" | Free: create with O_EXCL (or `link`/`os.replace` after a tmp write), refuse on `FileExistsError`. | Needs a read-before-append and a lock; two branches can each hold a row for the same ticket. |
| Merge conflicts | Only if two branches close the same ticket, which is a real conflict worth seeing. | Inherits the known patterns: modify/delete when week close removes a shard a live branch still edits; union duplication on CRLF or re-sorted bytes; shared-file conflict after folding. |
| REGISTRY-style CONFLICTING tax | None (no generated file, no shared file). | None for raw shards; the folded canonical file is a shared file that every week-close PR rewrites. |
| Condition 6 | A path test on the PR's tree. Matches §28 condition 6 ("a record exists in the PR's tree for each ticket moved to done/"). | Parse every shard in the tree, and after a fold the record is no longer in the PR's tree. |
| Batch id edge cases | Not used. | Needs a batch id; a detached head gives `detached-<sha>`, the main checkout writes `main.<kind>`. |
| Cost | About 150 small files a week, flat per week directory. Comparable to `tickets/done/` (3450 entries). | Fewer files. |
| Disk-full truncation | A partial file is detectable (unparseable); tmp-file plus rename avoids it. | Known to truncate a shard and crash the writer with a raw JSONDecodeError. |

Choice: **A**, in a week subdirectory (keeps each directory near 150 entries, and lets week close and L3 enumerate one week cheaply). The week is the UTC ISO week of `close_ts`. No `.gitattributes` change is needed if the writer emits LF bytes itself (`open(..., "wb")`); the file is never appended, so `merge=union` is neither wanted nor used.

## Decision 2 evidence: how the L1 write reaches both paths

- Hand path: a new module `tools/agent-monitoring/closure_record.py` with `write_for_close(...)`, called by `record_hand_orchestrated_closure.py` right after the run and event rows are written, before the working_log duplicate check that exits 1. A re-run after a partial failure then still records L1.
- Pipeline path: Finalize calls `record_run.py`. A DONE run row from `record_run.py` (workflow implement-ticket) calls the same `write_for_close` inside a try/except. No edit to `implement-ticket.js`, which is not in this seat's ownership (`route` says unowned), and no change to the prompt text a workflow agent runs.
- `work close` (TCK-20261116-SDLC-WORK-CLOSE-CLI) will call the same function later. It is not built yet; nothing here waits on it.
- Both call sites wrap the call so a failure prints one warning and the close continues (condition a). "Second write refused" is the writer returning `exists` and the caller printing a note; the close exit code does not change.

## Open design choices the plan makes (planner to confirm)

1. A redone close (§29a: "adds a new closure_id and marks the old one superseded") is **not built** here. AC1 asks for refusal of a second write. The plan refuses by default and leaves a `supersedes` field in the schema, unwritten. Building a `--supersede` flag is a separate decision.
2. The closing ticket's `base_sha`, `model` and `instructions_sha` (plan §29a) are not in the ticket's scope list. The plan stores `base_sha` and `close_ts` (cheap, from git) and leaves `model` and `instructions_sha` to TCK-20261116-SDLC-ATTRIBUTION-FIELDS-AND-COORDINATION-METRICS, with the reader tolerating absence.
3. Owner-approval ids need a new structured input: a repeatable `--approval-ref ISSUE#COMMENT` on the closure tool. Parsing free text for comment ids was rejected: tickets cite many comments that are sources, not approvals.
4. E5 needs 10 closes made after this lands, so it cannot finish before merge. Proposal: planner files a child ticket for the E5 measurement so this ticket can close at merge with AC4 deferred by name.
