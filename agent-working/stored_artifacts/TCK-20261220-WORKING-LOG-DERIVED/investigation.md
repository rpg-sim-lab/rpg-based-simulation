---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261220-WORKING-LOG-DERIVED
artifact_type: investigation
tags: [process-improvement, agent-monitoring]
---

# Investigation: deriving working_log.csv

Read at `a166462ad` on branch `agent-working-working-log-derived`. Line numbers are from that tree. Source was inspected, not executed; no tests were run. Paths: `AM` = `tools/agent-monitoring/`, `GC` = `tools/gate_checks/`, `CSV` = `agent-working/tickets/working_log.csv`, shard = `agent-working/agent-monitoring/data/<week>/<batch>.working_log.jsonl`.

## Summary of what blocks the ticket as written

- **`summary` has no other source.** 0 of 66 rows since the closure-record cut match the ticket's `## Completion Summary`, or any event summary. It is the `--log-summary` argument (`AM record_hand_orchestrated_closure.py:629`) and goes only to the row. So acceptance criterion 1 (view == CSV) cannot be met from today's sources.
- **`title` matches `## Title` exactly on 25 of 66.** `--title` is free text (`:628`).
- **The closure record holds no title, status, summary or artifacts path** (`AM closure_record.py:135-156`).
- **A second closure of a ticket writes no record** (`closure_record.py` `write_for_close`: any `closures/*/<tid>.c*.json` returns `exists`; the rule is stated at `:10-11`). Reopen rows cannot come from closure records.
- **History cannot be regenerated**: 3356 of 3418 rows have no closure record. A generator has to keep the old CSV frozen and derive only rows after a cut.
- **Most current rows are not in the CSV yet**: all 30 rows of week W52 sit in 29 shards.

## 1. Writers

| # | Writer | What it does |
|---|---|---|
| 1 | `tools/working_log_writer.py:105-138` `append_working_log_row()` | Appends one JSON line to the per-batch shard (`resolve_write_target("working_log")`, `:127`). With `path=` it writes a CSV directly (`:123-125`); only tests use that. |
| 2 | same file `:141-158` `append_void_row()`, CLI `--void-ticket` `:221-237` | Stages a `row_kind: void` row in the shard. |
| 3 | same file `:94-102` `_append_csv_row()`, `:161-216` `consolidate_pending_rows()` | The only code that opens the CSV for writing. Guarded by `tests/tools/test_working_log_writer.py::test_working_log_csv_has_exactly_one_writer` (AST walk of `tools/`). |
| 4 | `AM record_hand_orchestrated_closure.py:870` | Calls writer 1. Row = (run `end_ts`, ticket id, `--title`, `--final-status`, `--log-summary`, artifacts path). Before it: the closure record (`:835`), then a duplicate check on (ticket_id, title) over CSV plus shards (`:854`, exits 1 at `:867`). So a refused row can still leave a closure record. |
| 5 | `.claude/workflows/implement-ticket.js:2170-2182` (Finalize step 4) | An agent writes a JSON file and runs `working_log_writer.py --data-file`. The agent chooses the timestamp, title and summary. |
| 6 | `CLAUDE.md:83-88` | Tells a seat to call `append_working_log_row()` for a non-hand-orchestrated close, and not to when using the closure tool. |
| 7 | `AM week_close.py:383` (`make agent-monitoring-close-week WEEK=`, `Makefile:455`) | Folds one finished week's shards through writer 3. |
| 8 | `AM monitoring_consolidation.py:131` (`make agent-monitoring-consolidate`, `Makefile:461`) | Folds every week's shards, including the current one. |
| 9 | `.gitattributes`: CSV and `data/*/*.jsonl` are `text eol=lf merge=union` | Runs only on a real git merge, not on a GitHub squash merge (stated in the file's own comments). |

**Shard to CSV**: nothing moves a row automatically. The close commits the shard in the branch; the PR merges it; the row stays there until someone runs writer 7 or 8 and commits the result. `consolidate_pending_rows()` reads the shards, applies voids (logged to `<week>/working_log_voids.jsonl`), sorts by `timestamp`, appends to the CSV and deletes the shards (`:181-216`). `week_close_nudge.py` only reports that a finished week still has shards. The W51 rows reached the CSV in `c0d9f5d3f` (#1207, 2026-12-22).

## 2. Readers

Columns: ts, id, title, status, summary, path.

| Reader | Needs | Sees pending shards? |
|---|---|---|
| `GC done_checker_static.py:210-260, 500, 1433` | ticket id and status, found in any column | yes |
| `AM record_hand_orchestrated_closure.py:160-204` (duplicate guard) | id, title, ts | yes |
| `AM validate.py:565-583` (`make agent-monitoring-validate`) | id | yes |
| `AM main_integrity_report.py:92-135` | id, title, status, summary (identical-row check); needs a DONE row per done/ ticket, any row for an epic | yes |
| `GC post_close_check.py:217-218` | via done-checker | yes |
| `tools/validate_working_log.py:40-95` | all six non-empty, id unique, every done/ ticket has a row | no |
| `GC working_log_duplicate_check.py` (`Makefile:351`) | id (ratchet) | no |
| `GC working_log_content_duplicate_check.py:62-70` (`Makefile:354`) | (id, title), ceiling 19 | no |
| `GC monitoring_integrity_backlog_check.py:100-138` | exactly 6 fields: ts, id, status; a DONE row after 2026-09-16 with no run record fails at once | no |
| `tools/knowledge_search.py:102, 235` (search index) | id, title, **summary**, first occurrence per id | no |
| `tools/ticket_stats_report.py:113-140`, and through it `src/api/agent_ops_dashboard/ingest.py:45-49, 946` | ts only (first comma-split field), file order irrelevant | no |
| `AM epic_staleness_check.py:308-335, 382` | id, ts | no |
| `AM closure_view.py:189-206` (`--unrecorded-since`) | id, ts; its purpose is rows with NO closure record, which a derived view cannot supply from records | no |
| `.claude/agents/concern-investigator.md:84-92`, `.claude/skills/create-tickets/SKILL.md:85` | `grep -i <keyword>` over title and summary | no |
| `.claude/agents/done-checker.md:134-136` | agent reads the CSV for the row and the 6-column format | no (as written) |
| `tools/delivery/merge_ready.py:146` | path only (a close may change it) | n/a |
| `tools/agent_codex_pilot_entrypoint/preparation.py:47` | path only (allowed-path list) | n/a |
| `codebase/reports/codebase_health_baseline.py:76` | path only (excluded from churn) | n/a |
| `tools/hybrid_retrieval.py:53-59` | source type `working_log` from the index | n/a |

Tests that read the **real** CSV (a generated file must still satisfy them, or they change): `tests/tools/test_validate_working_log.py:24, 262-371` (pins ambiguous-row counts), `test_working_log_content_duplicate_check.py:100-130`, `test_working_log_duplicate_check.py:86`, `test_monitoring_integrity_backlog_check.py:251-254`, `tests/integrity/test_no_duplicate_content_blocks.py`. `tests/integrity/test_merge_union_gitattributes.py:137-155` requires the `.gitattributes` line. `tests/tools/test_finalize_working_log_uses_helper_pin.py:38-41` pins the Finalize prompt. CI runs `tests/tools` (`.github/workflows/test.yml:391, 438`) and `tests/integrity` (`:701-703`). No workflow step calls a working-log command directly (grep of `.github/` found none).

Docs that describe the file: `docs/agent-monitoring/README.md:310-313, 403-404`, `docs/ai/ticket-lifecycle.md:572-603`, `docs/ai/workflows.md:94, 140`, `docs/ai/agents.md:196-208`, `docs/guides/ticket_reporting.md:12, 102, 147`, `docs/guides/agent_monitoring.md:111-186`, `docs/guides/delivery_process.md:231`, `CLAUDE.md:83-105, 252`, `.claude/skills/implement-ticket/SKILL.md:77`, `.claude/skills/agent-monitoring-retro/SKILL.md:80`.

## 3. Columns and derivability

Header: `timestamp,ticket_id,title,status,summary,artifacts_path`. CSV: 3388 data rows, all 6 fields by `csv.reader`; shards: 30 rows, no void rows.

Closure records: 62, all `writer: hand`, `close_ts` 2026-12-17T14:02:25Z to 2026-12-22T09:20:43Z. Feature merged as `d7d6e8243` (#1162).

| Column | Best source | Result on the 66 rows since cut A |
|---|---|---|
| timestamp | run record `end_ts` | 65 exact. Closure `close_ts` is not equal: 0.5 to 11.1 s later, whole seconds. |
| ticket_id | closure record / ticket file | exact for every row that has a source |
| title | ticket `## Title` | 25 exact, 27 after ignoring backticks, case and a final period, 39 differ in wording |
| status | run `final_status` or ticket `## Status` | 66 and 66 |
| summary | none | 0 exact and 0 substring of `## Completion Summary`; 0 equal to any event summary of the ticket |
| artifacts_path | derived from `## Tier` (the tool's default, `record_hand_orchestrated_closure.py:842-848`) | 64; the two exceptions are explicit values |

Events add nothing: every hand-close event summary is phase text, and `ts` equals the close time.

### Counts per candidate cut date

Every row of every cut is also non-derivable on `summary`. The causes below are additional.

| Cause | A 2026-12-17T14:02 (first record) | B 2026-12-17T14:43:44 (#1162 merged) | C 2026-12-18 | D 2026-12-21 (W52, shards only) |
|---|---|---|---|---|
| rows | 66 | 65 | 62 | 30 |
| CSV / shard | 36 / 30 | 35 / 30 | 32 / 30 | 0 / 30 |
| no closure record | 4 | 4 | 1 | 1 |
| title differs from `## Title` | 41 | 40 | 38 | 17 |
| artifacts_path differs from tier default | 2 | 2 | 2 | 1 |
| timestamp differs from every run `end_ts` | 1 | 1 | 1 | 0 |
| ticket not in done/ | 0 | 0 | 0 | 0 |
| no run record | 0 | 0 | 0 | 0 |
| two rows for one ticket | 0 | 0 | 0 | 0 |
| row with no ticket id | 0 | 0 | 0 | 0 |
| status mismatch | 0 | 0 | 0 | 0 |
| record, run or done ticket since cut with no row | 0 records, 0 runs | 0, 0 | 0, 0 | 0, 0 |

Older history, for scale only (not cut candidates, rows not listed): since 2026-12-14, 112 rows, 50 with no closure record. Since 2026-09-16, 1442 rows, 1380 with no record, 4 tickets with two rows. All time, 3418 rows: 3356 no record, 650 no run record, 64 ticket not in done/, 1 non-`TCK-` id, 63 tickets with more than one row (136 rows); 158 done/ tickets have no row at all.

Causes not established: three rows without a record are stamped within 30 s of each other (2026-12-17T18:40); the fourth is 2026-12-21. A branch that did not yet have the recorder is a guess, not checked. For `TCK-20261219-SEAT-COMMS-HOST-QUEUE-PORT` the row and its events say 15:42:55 while the only run record says 14:29:37.

### Every row since cut A (superset of B, C and D)

All rows are non-derivable as written because of `summary`. "Other causes" lists what else differs: `title` (wording), `title~` (punctuation, backtick or case only), `no-record`, `path`, `ts`. B drops the first row; C and D are the rows dated on or after their cut.

| # | timestamp | ticket_id | source | other causes |
|---|---|---|---|---|
| 1 | 2026-12-17T14:02:24.063794Z | TCK-20261116-SDLC-CLOSURE-RECORD-AND-EVIDENCE-LAYERS | CSV line 3354 | title |
| 2 | 2026-12-17T18:40:17.539661Z | TCK-20261031-SDLC-CONTEXT-AND-SESSION-RELIABILITY | CSV line 3355 | no-record, title~ |
| 3 | 2026-12-17T18:40:32.463369Z | TCK-20261116-DOC-CLASSIFICATION-LIST | CSV line 3356 | no-record, title |
| 4 | 2026-12-17T18:40:45.951576Z | TCK-20261217-DELIVERY-PROCESS-TIER-TABLE-PHASE-COUNT | CSV line 3357 | no-record |
| 5 | 2026-12-18T09:28:19.444247Z | TCK-20261218-DELIVERY-PROCESS-EVIDENCE-TIERS | CSV line 3358 | - |
| 6 | 2026-12-18T09:42:38.245369Z | TCK-20261218-ROADMAP-RECORDS-M1-SLIMMING-AND-THE-POST-M1-PATH | CSV line 3359 | - |
| 7 | 2026-12-18T10:02:57.089697Z | TCK-20261217-THE-STATE-DIGEST-PROBE-RECORDS-A-SINGLE-MEMBER-ENUM-AS-CONSTANT-NOT-UNEXERCISED | CSV line 3360 | - |
| 8 | 2026-12-18T10:56:41.830425Z | TCK-20261218-PR-LIFECYCLE-DRAFT-UNTIL-REVIEWED | CSV line 3361 | - |
| 9 | 2026-12-18T12:46:56.959069Z | TCK-20261218-STALE-HYBRID-RETRIEVAL-CITES-AND-P6-SECOND-CONSUMER-LINE | CSV line 3362 | - |
| 10 | 2026-12-18T12:49:46.709719Z | TCK-20261218-SEARCH-DOWNWEIGHT-WIDER-HISTORY-ON | CSV line 3363 | title |
| 11 | 2026-12-18T12:50:18.751412Z | TCK-20261218-CLAUDE-MD-LEAD-MERGES-NO-GAME-CODE | CSV line 3364 | title |
| 12 | 2026-12-18T13:39:49.106165Z | TCK-20261206-REGISTRY-CACHE-CODEBASE-REPORT-READERS | CSV line 3365 | - |
| 13 | 2026-12-18T13:56:13.846089Z | TCK-20261218-CI-SKIP-HEAVY-JOBS-ON-NO-CODE-AND-DRAFT-PRS | CSV line 3366 | title |
| 14 | 2026-12-18T17:57:39.304964Z | TCK-20261218-MONITORING-CLOSE-WEEK-BACKLOG-W44-W50 | CSV line 3367 | title |
| 15 | 2026-12-18T22:33:53.692363Z | TCK-20261218-M1-A-SPECIES-FIELD-EATS-OWN-KIND-REPLACES-THE-SAME-SPECIES-RULES | CSV line 3368 | title, path |
| 16 | 2026-12-19T04:59:06.750122Z | TCK-20261218-DELIVERY-PROCESS-CI-SKIP-LANDED-WORDING | CSV line 3369 | title |
| 17 | 2026-12-19T04:59:16.598189Z | TCK-20261206-DOCS-REGISTRY-UNTRACK-PHASE-2 | CSV line 3370 | title |
| 18 | 2026-12-19T06:27:01.633460Z | TCK-20261219-RETRO-GATE-SECTION-CONTRADICTS-GATE-LEDGER | CSV line 3371 | title |
| 19 | 2026-12-19T07:13:21.668616Z | TCK-20261219-DEEP-RETRO-W51-REPORT | CSV line 3372 | title |
| 20 | 2026-12-19T17:15:17.787822Z | TCK-20261217-M1-POWER-BANDS-IN-DATA-AND-THE-JUDGE-POWER-SEAM | CSV line 3373 | title~ |
| 21 | 2026-12-19T17:15:58.981950Z | TCK-20261219-MONITORING-TOOL-ROWS-STRANDED-OUTSIDE-LAUNCH-WORKTREE | CSV line 3374 | title |
| 22 | 2026-12-20T02:11:46.087243Z | TCK-20261218-A-STANDARD-BEHAVIOUR-KIT-RUNS-BASE-AGAINST-HEAD-IN-ONE-COMMAND-WITH-ONE-REPORT | CSV line 3375 | title |
| 23 | 2026-12-20T03:50:48.867419Z | TCK-20261218-M1-DISCLOSURE-PROBE-LISTS-THE-FACTION-HOSTILITY-DECISIONS-LEFT-FOR-MONSTER-PAIRS | CSV line 3376 | title |
| 24 | 2026-12-20T09:08:23.645336Z | TCK-20261220-THE-BEHAVIOUR-KIT-STATIC-STAGE-READS-COMPLEXIPY-ROWS-AND-STOPS-WHEN-HEALTH-FAILS-WITH-NO-PARSED-ROW | CSV line 3377 | - |
| 25 | 2026-12-20T09:37:45.813047Z | TCK-20261219-PEOPLE-CULTURES-DECLARE-A-TABOO-ON-EATING-ANY-PEOPLE | CSV line 3378 | - |
| 26 | 2026-12-20T09:51:35.029110Z | TCK-20261220-THE-BEHAVIOUR-KIT-RENDERS-EACH-HOST-JOB-SCRIPT-FROM-ONE-REVIEWED-TEMPLATE-AND-ITS-PARAMS | CSV line 3379 | - |
| 27 | 2026-12-20T10:14:15.827487Z | TCK-20261220-THE-PERF-A-A-CALIBRATION-RUNS-ONLY-WHEN-A-DISPATCH-ASKS-FOR-IT | CSV line 3380 | - |
| 28 | 2026-12-20T13:15:31.263519Z | TCK-20261220-MERGE-READY-COUNTS-SUPERSEDED-CANCELLED-RUNS-AS-FAILS | CSV line 3381 | title |
| 29 | 2026-12-20T13:49:39.196899Z | TCK-20261218-THE-BEHAVIOUR-KIT-TESTS-STAGE-RUNS-TOUCHED-DOMAINS-WITH-SLOW-TESTS-AND-COMPARES-REDS-WITH-BASE | CSV line 3382 | - |
| 30 | 2026-12-20T14:19:14.413480Z | TCK-20261220-PR-RENDER-FILED-TICKETS-SECTION | CSV line 3383 | title |
| 31 | 2026-12-20T14:24:56.465297Z | TCK-20261220-THE-BEHAVIOUR-KIT-STATIC-STAGE-MATCHES-RUFF-ROWS-WITHOUT-THEIR-NUMBERS-SO-AN-IMPROVED-ROW-IS-NOT-NEW | CSV line 3384 | title |
| 32 | 2026-12-20T15:16:41.196728Z | TCK-20261118-MID-RUN-SPAWNED-BODIES-SKIP-THE-SENSES-CHECK | CSV line 3385 | title |
| 33 | 2026-12-20T15:42:55.084533Z | TCK-20261219-SEAT-COMMS-HOST-QUEUE-PORT | CSV line 3386 | title, ts |
| 34 | 2026-12-20T17:31:34.507499Z | TCK-20261215-M1-THE-HERO-ROLE-GRANTS-NO-MOVEMENT-PRIORITY-TAX-OR-DEBUFF | CSV line 3387 | title |
| 35 | 2026-12-20T18:47:52.620296Z | TCK-20261220-HOOK-SEARCH-REMINDER-WIRE-NARROWED-HOOK | CSV line 3388 | title |
| 36 | 2026-12-20T18:48:03.382057Z | TCK-20261220-SESSION-START-OUTPUT-ACTIONABLE-ONLY | CSV line 3389 | title |
| 37 | 2026-12-21T00:50:34.025237Z | TCK-20261221-THE-SIMQ-ROUTING-COGNITION-GUARDS-GET-OWNER-APPROVED-KNOWN-RED-ENTRIES-AND-THE-5K-ENTRY-IS-REDATED | shard :1 | - |
| 38 | 2026-12-21T01:24:40.942645Z | TCK-20261220-SIMQ-RUNS-EVERY-ANCHOR-NIGHTLY-ON-MAIN-AND-NAMES-THE-MERGES-BEHIND-A-MOVE | shard :1 | - |
| 39 | 2026-12-21T04:50:26.285903Z | TCK-20261221-MECHANISM-VIEWS-BUILT-IN-CI | shard :1 | title |
| 40 | 2026-12-21T06:52:46.950309Z | TCK-20261221-AGENT-WORKING-BRANCH-TRIAGE-AFTER-UBUNTU-RESUME | shard :1 | title |
| 41 | 2026-12-21T07:41:23.295373Z | TCK-20261221-CLOSED-PLANS-HISTORICAL-WITH-LANDED-LINE | shard :1 | title |
| 42 | 2026-12-21T12:35:43.221812Z | TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES | shard :1 | no-record |
| 43 | 2026-12-21T17:34:17.754382Z | TCK-20261221-DEPENDABOT-36-ALERTS-VITE-FILELOCK-WEBSITE | shard :1 | title |
| 44 | 2026-12-21T21:40:33.179055Z | TCK-20261216-A-GUILD-HALL-AND-A-MEMBERSHIP-RECORD-JOINED-LEFT-AND-CLOSED-AT-DEATH | shard :1 | - |
| 45 | 2026-12-21T22:28:23.093492Z | TCK-20261222-SEAT-COMMS-HOST-QUEUE-C3-GO-LIVE | shard :1 | title |
| 46 | 2026-12-22T01:51:14.456878Z | TCK-20261122-EVERY-CAN-I-WIN-JUDGEMENT-GOES-THROUGH-ONE-POWER-SEAM | shard :1 | title |
| 47 | 2026-12-22T02:11:10.509049Z | TCK-20261222-MONITORING-CLOSE-WEEK-W51 | shard :1 | title |
| 48 | 2026-12-22T02:16:12.957217Z | TCK-20261218-PR-BATCHING-REPORT-CHECK | shard :2 | title |
| 49 | 2026-12-22T02:23:04.359095Z | TCK-20261220-THE-CELLS-STAGE-RUNS-SPY-PLUGINS-THROUGH-ONE-PROBE-HOST-THAT-OWNS-THE-BLIND-SPY-TWIN-HASH-AND-PIN-CHECKS | shard :1 | - |
| 50 | 2026-12-22T02:44:35.401514Z | TCK-20261222-AGENT-WORKING-IMPLEMENTER-U24-TWO-SESSIONS | shard :1 | title |
| 51 | 2026-12-22T03:56:14.460987Z | TCK-20261222-FOUR-STALE-URBAN-POLITICAL-SIMQ-ANCHORS-MOVE-TO-THEIR-MAIN-EIGHT-OFFSET-MEAN | shard :1 | path |
| 52 | 2026-12-22T04:30:51.093508Z | TCK-20261220-THE-BEHAVIOUR-KIT-REPORT-SAYS-WHAT-RAN-FROM-THE-RUN-OUTPUT-AND-READS-PLAINLY | shard :1 | - |
| 53 | 2026-12-22T04:47:38.322517Z | TCK-20261222-PERMISSION-REFUSAL-WEEK-MEASURE | shard :1 | title |
| 54 | 2026-12-22T04:52:25.770124Z | TCK-20261216-SKILL-LIST-USAGE-AND-DISABLE-PROPOSAL | shard :1 | title |
| 55 | 2026-12-22T04:55:33.053033Z | TCK-20261222-LAUNCH-LOW-DISK-WARNING-WALKS-EVERY-WORKTREE | shard :1 | title |
| 56 | 2026-12-22T04:56:18.467185Z | TCK-20261217-A-TUNING-LITERAL-PROBE-HOLDS-NEW-NUMBERS-IN-DECISION-CODE-TO-A-RULED-ALLOWLIST | shard :1 | - |
| 57 | 2026-12-22T04:57:08.420781Z | TCK-20261129-A-REPLAYED-ADDED-ENTITY-CARRIES-ITS-LIVE-TIMELINE-SO-THE-CHUNK-IS-NOT-REPRODUCIBLE | shard :1 | title |
| 58 | 2026-12-22T06:05:32.799870Z | TCK-20261220-CONTEXT-STARTUP-INVENTORY | shard :1 | title |
| 59 | 2026-12-22T06:22:04.806979Z | TCK-20261220-HOOK-ADVISORIES-ONCE-PER-VALUE | shard :1 | title |
| 60 | 2026-12-22T07:42:52.457502Z | TCK-20261219-SEAT-COMMS-STATUS-LINES-AND-SEAT-STATUS | shard :1 | - |
| 61 | 2026-12-22T08:16:37.294469Z | TCK-20261222-SHARED-WEEKLY-MONITORING-FILES-CONFLICT-OPEN-PRS | shard :1 | title |
| 62 | 2026-12-22T08:25:59.502991Z | TCK-20261222-SEAT-STATUS-QUEUE-NOT-READ-SHOWS-ZEROS | shard :1 | - |
| 63 | 2026-12-22T08:33:36.058213Z | TCK-20261220-ARTIFACTS-ONE-LOCATION | shard :1 | - |
| 64 | 2026-12-22T08:55:47.473652Z | TCK-20261217-CONTEXT-PILOT-NOTE-WARNING-AND-COMPACTION-FOR-TESTING-SEATS | shard :1 | title |
| 65 | 2026-12-22T08:57:40.058105Z | TCK-20261222-A-STOPPED-BEHAVIOUR-KIT-JOB-RESUMES-ITS-FINISHED-CELLS-WHEN-RESTARTED-IN-ITS-OWN-DIRECTORY | shard :1 | - |
| 66 | 2026-12-22T09:20:42.079970Z | TCK-20261222-CONTEXT-PILOT-SWITCH-ON-LAUNCH-WINDOW-AND-PRECOMPACT-HOOK | shard :1 | - |

How measured: a `python3` script joined CSV plus shards to `tickets/done/**`, `closures/*/*.json`, all `runs.jsonl` shards and W5x events, parsing only files. Titles were compared after stripping the section; `~` means equal after removing backticks, collapsing space, lower-casing and dropping a final period.

## 4. Done-checker's working-log condition today

- Two conditions, both in `GC done_checker_static.py`: `working_log_no_row_yet` (precheck, `:500-513`, listed at `:1213`) and `working_log_exactly_one_row` (finalize, `:1433-1478`, listed at `:1673`; at most one row per (ticket, status)).
- Both are report-only: `AM gate_verdicts.py:47-50` lists them in `REPORT_ONLY_CONDITIONS`, so `_report_only` (`done_checker_static.py:1168`) prints `WARN` where the check would FAIL, and the CLI does not exit non-zero. The finding goes to the gate ledger (`:1176`).
- Neither looks for a closure record. Acceptance criterion 3 ("still WARNs on a ticket without a closure record") is therefore new behaviour. Under a derived view, `working_log_no_row_yet` would fire once a record or done/ file exists.
- `GC post_native_run_check.py:11-13` and `post_close_check.py:217` reuse the finalize check.

## 5. close_ticket.py

- Not on this tree. Read in worktree `../agent-working-shared-weekly-files` (head `d94eb9aaf`), unmerged.
- It runs the closure tool as a subprocess and passes unknown arguments through (`--title`, `--log-summary` included), so it writes no row itself.
- It skips recording when a hand-mode run already exists (`has_hand_run`), keyed on the run record, not on the row. Its own docstring states that a reopened ticket's second closure is not recorded by it.
- Then done-checker, whose output it judges by `RESULT: PASS` and `: WARN` lines. Stopping the row write changes nothing in it unless the recorder's arguments or done-checker's output shape change.

## 6. Open questions and risks for a plan

1. **Where will `summary` come from?** Options: add `title`, `log_summary`, `final_status`, `artifacts_path` to the closure record (the record then carries the whole row); drop the column (hurts `knowledge_search` and keyword greps); or take `## Completion Summary` (different, longer text; AC1 must be restated as key columns only).
2. **Reopen and non-DONE closes.** Records are one per ticket (`.c1`). Needs `.c2` support or a rule that the view shows one row per ticket.
3. **Pipeline closes.** The record is written by `record_run.py:150-158` only for `execution_mode == pipeline` and `DONE`, after Finalize, and carries no title or summary. No pipeline record exists yet (62 of 62 are hand), so that path is unexercised in this data.
4. **Parallel run** can only compare rows after the change that adds the missing fields, not from 2026-12-17. A cut equal to that change's merge time avoids the 4 record-less rows, but old branches can still merge rows without the new fields later: compare by closure presence, not by date alone.
5. **Rollback flag**: it has to cover both writers of rows (closure tool and the pipeline's CLI call), or the pipeline keeps appending. If stopped writers leave old branches' shards behind, `consolidate_pending_rows()` must stay able to fold them.
6. **Visibility timing changes.** Today a row is visible to shard-aware readers at close and to CSV-only readers after a week close (days later). A view generated on demand shows it at close to every reader that calls the generator; a view that is a committed file brings the merge conflicts back. The ticket says the CSV becomes generated, and its Revert Path says it stays in git: these need one decision.
7. **Sole-writer guard**: a generator under `tools/` that writes the CSV trips `test_working_log_csv_has_exactly_one_writer`.
8. **Scope size**: the ticket estimates 4 files; section 2 lists many readers. A view that keeps the same path and shape avoids touching most of them.
9. **Ordering**: CSV rows are appended in fold order, so a generator that sorts by timestamp may reorder relative to the file even when content matches. No inversions exist in the rows since cut A.
