---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD
phase: done
date: 2026-12-22
tags: [process-improvement, agent-monitoring]
---

# TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD

## Title
R7 step 2: store-only monitoring rows can be exported into git and are read, before the switch

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P1

## Route
R1

## Estimate
files 20; src 0; layers 0

## Request Summary
Second half of R7 (owner #1093 7884291197, retirement contract). TCK-20261220-MONITORING-ROWS-OUT-OF-GIT lands the store and writes both sides; this ticket builds everything the switch needs, with `MODE` still `both`. TCK-20261223-MONITORING-STORE-FLIP-TO-STORE-ONLY sets `MODE = "store"`. Split 2026-12-23 by agent-working-planner-u24: the seven-day comparison and the owner's answer on delete protection cannot exist before 2026-12-29.

## Scope
The `only/` write target for `store` mode, with fallback to the git shard and git shards in a cloud session; the export of this host's `only/` rows into `<week>/<host-id>@store.<kind>.jsonl`; one reader helper used by the live, close and report readers; the week close (which exports the week), its nudge, the main-branch integrity report, `.gitattributes` and the README.

Accepted departures from the first scope: `@store` files are not folded into the canonical weekly file (folding drops exact duplicates, and two hosts would rewrite one file on two branches); the SessionStart stranded-rows warning and the pre-push dirty-shard warning are unchanged.

## Out of Scope
Setting `MODE = "store"` (TCK-20261223-MONITORING-STORE-FLIP-TO-STORE-ONLY). Pruning the store. `src/` readers. CLAUDE.md wording (TCK-20261220-CLAUDE-MD-RETIRE-WORDING).

## Acceptance Criteria
1. Exporting a week twice adds no row; a second clone adds only its own file; a git file that is not a prefix of the store file is refused.
2. A report reads the same rows before an export, after it and after part of it, each counted once.
3. Rollback tested: rows written only to the store reach git through the export once `MODE` is back.
4. A failed store write, and a cloud session, leave the row in the git shard and nowhere else.
5. The readers that see moved kinds only after the export (git-ref readers, the ops dashboard, the other host's rows) are named in docs/agent-monitoring/README.md.

## Related Tickets
TCK-20261220-MONITORING-ROWS-OUT-OF-GIT (step 1, first), TCK-20261223-MONITORING-STORE-FLIP-TO-STORE-ONLY (last step), TCK-20261219-SEAT-COMMUNICATION-EPIC

## Related Docs
docs/guides/cross_session_messages.md, docs/agent-monitoring/README.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/agent-monitoring/, tools/sessions/session_start_hook.py, tests/tools/

## Assumptions / Open Questions
The delete protection for the store path is the flip ticket's (owner item). Not known: whether Ubuntu runs the week close today.

## Durable state, lifecycle and clocks
Rows live in `<git-common-dir>/agent-monitoring/only/<week>/<kind>.jsonl` (append-only, per week and kind, not pruned here); exported to git at the week close or by hand; inspected via the retro and the export command.

## Problem
225 shard files in W51; 26 shard/stranded/close-week tickets; #1173 25.6k stranded rows; a staging rule in every commit.

## Approach
Build the export and the readers while `only/` is still empty, so this merges without changing any output.

## Revert Path
Revert the merge: with `MODE` at `both` no row has been written only to the store.

## Implementation Notes
`MODE` stays `both`. `shard_paths()` stays tree-only; readers use `read_paths()` / `read_week_paths()`, so the ops dashboard and `agent_replay*` are unchanged. A week close and `monitoring_consolidation` skip `@store` files. After the planner's review: the nudge reads only finished weeks whose store and export sizes differ, and the close returns 1 on a refused or failed export. `context_pilot_report.monitoring_rows` (from #1248) reads through the helper. A cloud clone being thrown away with its session is an assumption; the documented part is only the `CLAUDE_CODE_REMOTE=true` signal.

Deletes, approved by agent-working-planner-u24 (#1045 7580614369), own pytest temp folders, `tests*.out` kept: `/mnt/data2/tmp-u24/store-switch/run1/tmp` (avail 4252 to 6207 MB) and `run2/tmp` (4377 to 6034 MB).

## Test Summary
Host job q341 at bb161fd06: 12 batches of tools and merge-union integrity tests, all rc 0 (3021 passed, 43 skipped). Earlier q336 at b10915ea2, one process for 117 files, ended in `INTERNALERROR MemoryError` at 47% (1424 passed, 1 failed, name lost; last started was `test_the_command_renders_the_same_retro_from_both_sides_and_exits_on_a_difference`). That test passed alone and in q341; the cause of the q336 failure is not shown. ruff and mypy: no new finding in `tools/` against main.

## Files Changed
`tools/agent-monitoring/` (store, new export command, shard paths, week close, nudge, integrity report and the readers), `tools/sessions/reset_boundary.py`, `.gitattributes`, `docs/agent-monitoring/` (README, schema, duckdb_view), `tests/tools/test_monitoring_store.py`, new `tests/tools/test_monitoring_store_only.py`.

## Completion Summary
Store-only rows can be written, exported into git and read, with no change in output while `MODE` is `both`. The switch is TCK-20261223-MONITORING-STORE-FLIP-TO-STORE-ONLY.
