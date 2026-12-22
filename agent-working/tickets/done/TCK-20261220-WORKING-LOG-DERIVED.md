---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-WORKING-LOG-DERIVED
phase: done
date: 2026-12-20
tags: [process-improvement, agent-monitoring]
---

# TCK-20261220-WORKING-LOG-DERIVED

## Title
R8: working_log.csv is hand-appended on every close: derive it from done/ tickets and closure records

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R1

## Estimate
files 16; src 0; layers 0

## Request Summary
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC, re-scoped to the agent-working process optimization (owner #1093 7884003786, D1-D6). WS0 review: agent-working/agent-orchestration/ws0-reconciliation-2026-12-20.md (614483b96). Retire row of owner #1093 7884291197 (bundle 2); follows the owner's 7-step retirement contract: cost, replacement + source, proof normal + failure, parallel run where practical, nothing required lost, retire, tested rollback. Filed by agent-working-planner-u24.

## Scope
Option B of the plan (stored_artifacts/TCK-20261220-WORKING-LOG-DERIVED/plan.md), chosen by agent-working-planner-u24 on 2026-12-22. The writer stays. One read_working_log_rows() (CSV rows, then pending shard rows, voids applied, no row twice, reusing parse_pending_working_log_shards) and the CSV-only readers moved to it: knowledge_search.py, ticket_stats_report.py, epic_staleness_check.py, validate_working_log.py's done-ticket coverage check, and by an --export print: concern-investigator.md, create-tickets/SKILL.md, done-checker.md. No new committed file, no closure record schema change, no writer change.

Left on the CSV alone, with reason:
- working_log_duplicate_check.py and working_log_content_duplicate_check.py: their ceilings are pinned counts on the CSV.
- monitoring_integrity_backlog_check.py: pinned backlog counts on the CSV.
- closure_view.py --unrecorded-since: it looks for rows that have no closure record, so its input is left as it was.

## Out of Scope
RPG code and measurement; the C1 worker lifecycle (D3); any permission, deny-list, gate-policy or role change except the owner item named here.

## Acceptance Criteria
- [x] 1. A row that exists only in a shard is returned by each moved reader, one test per reader.
- [x] 2. A voided row is not returned; a row in both the CSV and a shard is returned once; two real rows of a reopened ticket both stay.
- [x] 3. Before and after counts on the real data are recorded: the difference equals the pending shard rows, any other difference is listed.
- [x] 4. Revert is one git revert, with no data to migrate.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC

## Related Docs
docs/guides/cross_session_messages.md, docs/agent-monitoring/README.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261220-WORKING-LOG-DERIVED/

## Related Code Areas
tools/working_log_writer.py, tools/agent-monitoring/record_hand_orchestrated_closure.py, tools/gate_checks/done_checker_static.py, tests/tools/

## Assumptions / Open Questions
CLAUDE.md wording for this row goes in TCK-20261220-CLAUDE-MD-RETIRE-WORDING (one owner diff), not here. The row was on the owner's retire list (#1093 7884291197); the owner took it off on 2026-12-22 (#1093 7950561442, item 1): keep the writer, fix the readers, one small PR.

The scope and acceptance criteria were replaced on 2026-12-22 because the original AC1 cannot be met: `summary` matches another source on 0 of 66 rows since the first closure record (investigation.md). Original text:
- Scope: A generator builds the working log view from done/ tickets + closure/run records; append_working_log_row() and the closure tool stop writing once the generated view matches the CSV for all rows since a cut date; done-checker's working-log condition reads the derived view.
- Acceptance Criteria: 1. Generated view == existing CSV for every row since the cut (diff recorded). 2. Missing/odd rows listed, none silently dropped. 3. done-checker condition still WARNs on a ticket without a closure record. 4. Rollback: writer re-enabled by one flag, tested.

## Durable state, lifecycle and clocks
N/A: no new durable record or file. The view is computed on each call from the CSV and the pending shards.

## Problem
A closed ticket's working-log row stays in a shard until its week closes, so readers of the CSV alone miss it (34 rows on this branch at implementation time).

## Approach
`read_working_log_rows()` in `tools/working_log_writer.py` returns CSV rows then pending shard rows (voids applied, a row equal in all six fields only once); `--export` prints it. Readers listed in Scope use it. The writer, the closure record and `.gitattributes` are unchanged; the readers listed in Scope as left alone still read the CSV only.

## Revert Path
One `git revert`; no data to migrate.

## Implementation Notes
- `read_working_log_rows(csv_path, data_root, with_source=)`: with no `csv_path` it reads this checkout; an explicit `csv_path` without `data_root` reads that CSV alone. CSV rows are read with `csv.DictReader` (as knowledge_search and epic_staleness_check did), so their parsing is unchanged. Duplicates already inside the CSV are left as they are.
- `parse_pending_working_log_shards()` gained an opt-in `with_source` (adds `source_path`), so the knowledge index records the shard file as a pending row's source; `_corpus_source_paths()` lists the shard files, so a new shard counts as stale. A shard that yields no document (void only, or rows already in the CSV) counts as `new` until week close; the warning is advisory.
- `run_validation()` takes an optional `data_root` used for the done-ticket coverage check only; `main()` passes it, the duplicate check does not.
- `epic_staleness_check` reads shards from the `runs_data_root` it already receives (same directory).
- `.agents/skills/create-tickets/SKILL.md` was regenerated with `build_codex_skill_md`; that also brought in two lines the mirror was already behind on.
- Dashboard: `src/api/agent_ops_dashboard/ingest.py` calls `compute_velocity(self._repo_root)`, so it gets the view with no `src/` edit (read, not executed).

## Test Summary
Result: 1438 passed, 0 failed, 39 skipped, 1 xfailed over the 63 `tests/tools` and `tests/static` files naming a changed module or file (final run, two batches: 1236 passed, 4 skipped, 1 xfailed; 202 passed, 35 skipped). An earlier batch had 3 failures from a renamed heading and a removed path in `concern-investigator.md`; the wording was restored.

Then `test_agent_ops_dashboard_stats.py` (it imports `src/`), with the new test file and the paths guard: 40 passed.

Not run: tests outside the light launcher's paths (`tests/architecture`, `tests/integrity`, `tests/docs`, `tests/agent_orchestration*`, `tests/unit`). The 35 skips are `knowledge_search` tests needing packages the venv lacks.

ruff: no new finding in the changed `tools/` files (the new test file has the usual annotation and docstring findings). mypy on five changed tools files: 5 errors, all in unchanged lines; `epic_staleness_check.py` was not type-checked (hyphenated directory).

Real data, before (CSV only) and after (view):

| Count | Before | After |
|---|---|---|
| rows | 3388 | 3422 |
| knowledge_search working-log documents | 3388 | 3422 |
| velocity closures (unparseable 0) | 3388 | 3422 |
| done/ tickets without a row (validate_working_log) | 209 | 175 |

Velocity was run on this tree with both the old and the new `compute_velocity` by agent-working-planner-u24: 3388 -> 3422, 0 unparseable in both; the only days that differ are 12-21 (+9) and 12-22 (+25).

Difference 34 = 34 pending shard rows (31 shard files), 0 voids, 0 already in the CSV, 0 repeated between shards. No other difference. The 175 still missing were missing from the CSV and the shards.

knowledge_search tests with their packages (`.venv-knowledge`, light launcher; CI does not install these, so it skips them): fast set with the new read-view tests 101 passed; slow set 24 passed, 2 failed, 0 skipped. Both failures also happen at `af7c1cf46` against a copy of the same index: `test_query_completes_within_2_seconds` (6.92 s here, 6.89 s base, limit 2 s) and `test_existing_ticket_query_still_works` (no ticket result in the built index). Not run: `test_build_docs_chunk_count_exceeds_500` and `test_build_completes_under_five_minutes` (full builds of the real corpus, too slow under the 1G light limit).

The scratch copy used for the base run, `/mnt/data2/tmp-u24/awr/rpg-wt-base-af7c`, was deleted on 2026-12-22 (own run copy after a verified result, #1045 7577378784; agent-working-planner-u24 agreed).

## Files Changed
- `tools/working_log_writer.py`
- `tools/working_log_parser.py`
- `tools/knowledge_search.py`
- `tools/ticket_stats_report.py`
- `tools/validate_working_log.py`
- `tools/agent-monitoring/epic_staleness_check.py`
- `tests/tools/test_working_log_read_view.py` (new)
- `.claude/agents/concern-investigator.md`
- `.claude/agents/done-checker.md`
- `.claude/skills/create-tickets/SKILL.md`
- `.agents/skills/create-tickets/SKILL.md` (regenerated)
- `docs/agent-monitoring/README.md`
- `docs/guides/ticket_reporting.md`
- `docs/ai/agents.md`
- `docs/ai/ticket-lifecycle.md`
- `docs/ai/workflows.md`
- `agent-working/stored_artifacts/TCK-20261220-WORKING-LOG-DERIVED/investigation.md`, `plan.md`, `test_plan.md` (earlier phases of this ticket)
- this ticket

## Completion Summary
One read view over the working log (CSV plus pending shard rows) was added with an `--export` print, and the listed CSV-only readers and agent instructions now use it. The writer is unchanged.
