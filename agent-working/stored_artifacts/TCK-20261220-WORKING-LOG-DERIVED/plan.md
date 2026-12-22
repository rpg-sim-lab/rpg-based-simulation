---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261220-WORKING-LOG-DERIVED
artifact_type: plan
tags: [process-improvement, agent-monitoring]
---

# Plan: derive the working log (R8)

**Chosen 2026-12-22 (agent-working-planner-u24): option B.** The ticket's Scope and Acceptance Criteria are the spec; "Plan A" below is not being built.

Facts and line cites: `investigation.md` (read at a166462ad; source inspected, not run).

## Decide first
1. **AC1 as written cannot be met.** `summary` exists only in the row (0 of 66 rows match any other source) and `title` matches the ticket on 25 of 66. A view built from done/ tickets and today's closure records cannot equal the CSV.
2. **Much of the ticket's problem is already gone.** A close now writes a per-branch `<batch>.working_log.jsonl` row, not the CSV; the CSV is written only by week close / consolidate. What R8 still buys is one write fewer (closure record instead of record plus row).

Options:
- **A (this plan):** the closure record carries the row's fields; readers get one function; the shard row stops.
- **B:** drop the R8 writer change. Only move the CSV-only readers to a function that also reads pending shards (fixes the days-long lag; no schema change). Smallest.
- **C:** close R8 as already covered by the per-branch files.

My recommendation is B: A moves the same free text from one per-branch file to another, and pays for it with a record schema change, a second-close rule and a pipeline change. A is planned below because the ticket asks for it.

## Plan A

### 1. Columns: source
| column | source after the change |
|---|---|
| ticket_id | closure record |
| timestamp | new `log.timestamp` (the run `end_ts` the row uses today, not `close_ts`) |
| title, status, summary, artifacts_path | new `log.*` (`--title`, `--final-status`, `--log-summary`, computed path) |

Nothing comes from done/ tickets. **Rows that cannot be derived:** every row without a `log` block, so all rows before the change merges (3418 today, including the 66 since the first record, listed row by row in `investigation.md` section 3). They are not regenerated: the CSV stays in git, unrewritten, as history. A row from an old branch merged later also has no `log` block and stays a plain row. Nothing is dropped: the view is a union.

### 2. View
`read_working_log_rows()` in `tools/working_log_writer.py`: CSV rows, then pending shard rows (voids applied), then `log` rows of records not already present, keyed on all six fields. **No new committed file** (a committed generated file brings the merge conflicts back). `--export` prints the view as CSV for grep users. This differs from the ticket's "CSV becomes a generated file"; needs your OK.

### 3. Changes
Stage 1 (PR 1, both writes):
- `closure_record.py`: optional `log` block; schema stays 1. A second close with a different (status, title) writes `.c2` (today it writes nothing).
- `record_hand_orchestrated_closure.py`: pass the fields; write the record after the duplicate check (today a refused row can leave a record).
- Pipeline: `implement-ticket.js` Finalize passes the same fields to the record step. No pipeline record exists yet (62 of 62 hand), so this path is proven by test only.
- `read_working_log_rows()` and `--compare`.
- done-checker: new report-only condition, WARN when a ticket being closed has no closure record (AC3 is new behaviour).

Stage 2 (PR 2, after the parallel run): flag off, readers moved.

### 4. Readers
| reader | after stage 2 |
|---|---|
| done_checker (2 row conditions), closure tool duplicate guard, `validate.py`, main integrity report, post-close check | the view function |
| `validate_working_log.py`, the two duplicate checks, integrity backlog check | the view function; their pinned counts stay on the frozen CSV part |
| `knowledge_search.py`, `ticket_stats_report.py` (and the dashboard through it), `epic_staleness_check.py` | the view function |
| `closure_view.py --unrecorded-since` | the CSV and shards only, as now: it looks for rows without a record |
| `concern-investigator.md`, `create-tickets/SKILL.md`, `done-checker.md` | `--export | grep` |
| week close / consolidate, `.gitattributes` | unchanged, to fold old branches' shards |
| path-only mentions (merge_ready, codex pilot, health baseline) | unchanged |

Until stage 2 every reader sees exactly what it sees today. Size is about 15 to 20 files, not the ticket's 4.

### 5. Parallel run
- From PR 1's merge until **both** 7 days and 30 closes with a `log` block have passed.
- Match: for every record with a `log` block, exactly one row (CSV or shard) equal in all six fields; for every row newer than the merge, a record with a `log` block. `--compare` lists each mismatch; a mismatch is either fixed or listed with its cause (old branch, manual `append_working_log_row`, pipeline). Zero unexplained.
- Both writes come from the same variables, so this proves coverage (no close path skips the record), not that the text is right.

### 6. Rollback flag
`WRITE_WORKING_LOG_ROW` constant in `working_log_writer.py`, checked inside `append_working_log_row()`: the one choke point for the closure tool, the pipeline CLI and manual calls. `False` = write nothing and print that. Void rows are not gated. Rollback = set `True`; records keep their `log` blocks, so the view shows no double row.
Stage 2 precondition: no path calls `append_working_log_row()` without also writing a record (a manual non-hand close does today, `CLAUDE.md:83-88`). Until the CLAUDE.md row (separate owner diff) lands, stage 2 waits.

### 7. Overlap with R10
`close_ticket.py` (unmerged) writes no row; it passes `--title` and `--log-summary` through, so no change is needed. Its limit stays: a reopened ticket's second close is skipped there and must use the closure tool. Its done-checker judge counts the new WARN line as advisory. Merge R10 first.

## Out of scope
CLAUDE.md wording; R7 (monitoring rows out of git).
