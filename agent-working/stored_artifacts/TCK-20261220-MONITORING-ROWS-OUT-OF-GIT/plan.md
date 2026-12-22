---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-MONITORING-ROWS-OUT-OF-GIT
artifact_type: plan
tags: [process-improvement, agent-monitoring]
---

# TCK-20261220-MONITORING-ROWS-OUT-OF-GIT: plan (draft 1, no code yet)

Inventory: read-only subagent (grep + targeted reads; nothing executed). Sizes measured on this tree.

## Decision: move only the hook-written kinds
The stranded-rows cost comes from kinds that hooks append all the time. In W51 `tools` was 17,395 of 18,721
shard rows and 6.2 MB of about 7.4 MB.

| Moves to the host store | Stays in git (written at close or week close) |
|---|---|
| tools, manual_actions, context_over, precompact, reset_boundary, role_boundary, governing_edits | runs, events, gate_verdicts, working_log, working_log_voids, closures, closure_integration |

Why the right column stays: CI (post_close_check), closure_view (reads the main ref), done_checker's
earlier-closure lookup and the R8 read view need committed files. A fresh CI checkout cannot see a host store.

**working_log shards: unchanged.** Written by the closing commit, read by read_working_log_rows(), folded into
working_log.csv at week close. Not part of this ticket.

This narrows the ticket's "Scope" (which lists runs/events too): the ticket text must be amended.

## Store
`<git-common-dir>/agent-monitoring/data/<week>/<batch>.<kind>.jsonl`, the same layout and names. Outside every
work tree, shared by all worktrees, survives worktree removal; same convention as session-roles
(tools/sessions/state.py:133). Limit: per clone; rows not yet folded are lost with the clone.

## Changes
1. One helper: write root per kind, and read roots = git data + store. Flag = one tracked constant
   (`shards` | `both` | `store`), with an env override for tests.
2. Writers of the moved kinds use it (post_tool_hook, manual_actions, context_size, seat_notes, reset_boundary,
   boundary, guard). Fail-open unchanged.
3. Readers of the moved kinds read the union, no row twice (generate_retro, token report, record_events and
   hand-closure tool stats, done_checker and the tool-count/sidecar checks, settings_freshness/session hook).
4. Week close: first copy this host's finished week from the store into
   `DATA/<week>/<host>-store.<kind>.jsonl`, then fold as today. Running it twice adds nothing. Each host folds
   its own rows, so the second host's fold is a re-close of the same week.
5. SessionStart stranded-rows warning and pre-push dirty-shard warning then only concern the kinds in git.
   CLAUDE.md staging wording goes to TCK-20261220-CLAUDE-MD-RETIRE-WORDING.

## Order and proof
- PR1: helper, flag = `both`, union readers, compare command (rows per kind, retro output from each side), size report.
- One week of parallel run on both hosts (AC1, AC2). In `both` mode rows still land in git, so nothing is lost.
- PR2: flag = `store`, week-close fold, warning changes.
- AC3 failure test: store unwritable -> hook exits 0. AC4: flag back to `shards`, tested. AC5: size printed
  by the week close.
- Tests: tests/tools only (light path), plus every test naming a changed module.

## Accepted losses / things to decide
1. Git-ref readers (bash_command_mix --ref, delivery_cost_measurement, main_integrity_report) see moved kinds
   only after the week is folded.
2. src/api/agent_ops_dashboard/ingest.py reads `tools` from the tree: it would lag by up to a week unless it
   uses the helper. That is a src/ edit (rpg-planner). Proposal: accept the lag, file a follow-up.
3. Retention: this ticket deletes nothing from the store. Pruning folded weeks is data deletion and needs an
   owner-approved policy, as the host queue prune did.
4. `.claude/settings.json` ask rule `rm *agent-working/agent-monitoring/*` does not cover the store path. A
   permission change is out of this ticket's scope: owner item, or accept that only the generic delete rules
   cover it.
5. tools/agent_codex_posttool_adapter writes a bare tools.jsonl outside DATA: left as is.

## Not determined
- Ticket says "starts AFTER B1 (shared hook files)": I did not find what B1 is or whether it has landed.
- Whether the Ubuntu host runs the week close today.

## Changes from the plan review (agent-working-planner-u24, 2026-12-22)
These replace anything above that differs.
- Two tickets: this one is step 1 (flag `both`); TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD is step 2.
- No "no row twice" merge: equal rows can both be real. In `both`, readers use the git side only, so step 1 changes no reader.
- Item 4 of "Accepted losses" was wrong: `Bash(rm *)` is on the allow list, so the move would remove a protection. Owner item, blocks step 2.
- Step 2 rollback must also bring store-only rows back into git. In `store` mode a host's retro does not see the other host's rows until that host folds.
- B1 is TCK-20261220-HOOK-ADVISORIES-ONCE-PER-VALUE, on main as #1217.
