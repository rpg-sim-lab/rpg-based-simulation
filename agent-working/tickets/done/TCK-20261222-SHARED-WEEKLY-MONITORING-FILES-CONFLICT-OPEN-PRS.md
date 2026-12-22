---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-SHARED-WEEKLY-MONITORING-FILES-CONFLICT-OPEN-PRS
phase: done
date: 2026-12-22
tags: [process-improvement, agent-monitoring]
---

# TCK-20261222-SHARED-WEEKLY-MONITORING-FILES-CONFLICT-OPEN-PRS

## Title
Five weekly monitoring files are shared by every branch, so a merge makes other open PRs CONFLICTING on GitHub: write them per branch like runs/events/tools

## Status
DONE

## Tier
standard

## Type
repair

## Priority
P1

## Route
R1

## Estimate
files 10; src 0; layers 0

## Request Summary
Finding of testing-planner, 2026-12-22, seen on #1210, #1211 and #1213. Filed by agent-working-planner-u24 as a speed-up under TCK-20261219-SEAT-COMMUNICATION-EPIC: each hit costs a merge of main, a push and a full CI run.

## Scope
- Writers of `manual_actions`, `reset_boundary`, `role_boundary`, `governing_edits` and `context_over` write `<batch>.<kind>.jsonl` through `monitoring_batch_identifier.resolve_write_target`: `manual_actions.py`, `reset_boundary.py`, `boundary.write_event` (it also serves guard.py and context_size.py).
- Readers see the bare file and the shards: `session_layer_report.load_family`, `generate_retro._reset_declarations`, `settings_freshness` (pending-row checks), and any other reader found. `manual_actions.load_refusals` already does.
- `week_close.py` folds the shards of these five kinds into the bare weekly file. Its main-checkout sweep takes both `<kind>.jsonl` and `main.<kind>.jsonl`.

## Out of Scope
Moving rows out of git (R7, TCK-20261220-MONITORING-ROWS-OUT-OF-GIT). Rewriting existing bare files. `closure_integration.jsonl` (written only by a week close). Any change to what a row holds or to a guard's decision.

## Acceptance Criteria
1. Two branches that each write all five kinds merge one after the other with no conflict when the `union` driver is off (test with a scratch repo; the same test on the old writers conflicts).
2. A week holding a bare file and shards gives the same retro sections and refusal report as the same rows in one bare file.
3. Week close folds the shards of the five kinds, loses no row, and a second run changes nothing.
4. A main-checkout session's rows are swept from either file name.
5. The SessionStart pending-row lines count the new shards.
6. Writers stay fail-open, and the guard's decisions and output are unchanged.
7. `docs/agent-monitoring/` says where the five kinds are written.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC, TCK-20261220-MONITORING-ROWS-OUT-OF-GIT, TCK-20260925-MONITORING-SHARD-PER-PR-KEY-FIX, TCK-20261015-WEEK-CLOSE-ALL-SHARD-KINDS-AND-VOID-ROW, TCK-20261111-WEEK-CLOSE-SWEEPS-MAIN-CHECKOUT-ROLE-BOUNDARY

## Related Docs
docs/agent-monitoring/README.md, docs/agent-monitoring/schema.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/agent-monitoring/, tools/sessions/, tests/tools/

## Assumptions / Open Questions
- Overlap with R7: R7 moves the write target for every kind after a one-week parallel run. Routing these five through the same `resolve_write_target` first leaves R7 one place to change, so this is not thrown away.
- PRs already open keep their edits to the bare files; they can conflict once more, until they merge.
- `resolve_write_target` costs a HEAD read per hook call. Time the guard and the prompt hook before and after.

## Durable state, lifecycle and clocks
Per-branch shard per ISO week (UTC), folded into the bare weekly file at week close, like the runs/events/tools shards.

## Problem
All branches append to the same five files. `.gitattributes` sets `merge=union`, but GitHub does not apply it, so two branches that both appended show as CONFLICTING after the first one merges.

## Approach
Use the existing per-branch write target and fold; widen the readers to match both names.

## Revert Path
Revert the PR. Shards already written stay readable through `manual_actions.load_refusals` only, so fold the current week first.

## Implementation Notes
- The five writers take their file name from `monitoring_batch_identifier.resolve_write_target`; readers go through `monitoring_shard_paths.week_kind_paths` (bare file first, then shards).
- `week_close` lists the five in `CLOSE_KINDS`; its main-checkout sweep reads both `<kind>.jsonl` and `main.<kind>.jsonl`, and reports each source that fails or is skipped while still sweeping the other.
- `docs/guides/agent_session_reset_boundaries.md` names the shard.

## Test Summary
- Light runs (`rpg_light.sh`, 1G cap, `-p no:randomly`): all 84 `tests/tools` files passed in chunks. One new test of this ticket failed once, was fixed and rerun (15 passed). A one-process run of all the files ended in MemoryError under the cap; its second failure (`test_baseline_report_raw_investigation_count_plausible_on_real_corpus`) passed in its chunk, and its own error was never printed.
- After merging `origin/main` (with #1217): 19 files covering the changed modules, 514 passed.
- The `tests/docs` file is left to CI.
- Guard hook about 195 ms and prompt hook about 93 ms on a writing call, before and after.
- `codebase.health check`: OK (new and worse rows are report-only, in `src/` files this ticket does not change).
- mypy reported 2 errors, `resolve.py:66` and `guard.py:195`, in files this ticket does not change; not checked against main.

## Files Changed
- docs/agent-monitoring/README.md
- docs/agent-monitoring/schema.md
- tests/tools/conftest.py
- tests/tools/test_context_size.py
- tests/tools/test_governing_edit_visibility.py
- tests/tools/test_manual_actions_refusals.py
- tests/tools/test_monitoring_append_only_shards.py
- tests/tools/test_session_boundary.py
- tests/tools/test_session_layer_measures.py
- tests/tools/test_session_reset_boundary.py
- tests/tools/test_session_settings_freshness.py
- tools/agent-monitoring/generate_retro.py
- tools/agent-monitoring/manual_actions.py
- tools/agent-monitoring/monitoring_shard_paths.py
- tools/agent-monitoring/session_layer_report.py
- tools/agent-monitoring/week_close.py
- tools/agent-monitoring/week_close_nudge.py
- tools/sessions/boundary.py
- tools/sessions/context_size.py
- tools/sessions/reset_boundary.py
- tools/sessions/settings_freshness.py
- docs/guides/agent_session_reset_boundaries.md

## Completion Summary
The five weekly monitoring files are written per branch and folded at week close, so two branches that write them merge without the `union` driver.
