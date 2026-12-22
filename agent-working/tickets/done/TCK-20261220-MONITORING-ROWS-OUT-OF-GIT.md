---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-MONITORING-ROWS-OUT-OF-GIT
phase: done
date: 2026-12-20
tags: [process-improvement, agent-monitoring]
---

# TCK-20261220-MONITORING-ROWS-OUT-OF-GIT

## Title
R7: monitoring rows are committed in git per branch per week: write them to the state root outside the work tree, with one weekly fold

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
files 14; src 0; layers 0

## Request Summary
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC, re-scoped to the agent-working process optimization (owner #1093 7884003786, D1-D6). WS0 review: agent-working/agent-orchestration/ws0-reconciliation-2026-12-20.md (614483b96). Retire row of owner #1093 7884291197 (bundle 2); follows the owner's 7-step retirement contract: cost, replacement + source, proof normal + failure, parallel run where practical, nothing required lost, retire, tested rollback. Filed by agent-working-planner-u24.

## Scope
Step 1 of 2 (amended 2026-12-22 after plan review; B1 landed as #1217). Only the hook-written kinds move: tools, manual_actions, context_over, precompact, reset_boundary, role_boundary, governing_edits. These kinds stay in git because CI, closure_view and the done-checker read committed files: runs, events, gate_verdicts, working_log, working_log_voids, closures, closure_integration. working_log shards are unchanged (owner #1093 7950561442 item 1).
One helper gives the write root and the read roots per kind; the store is `<git-common-dir>/agent-monitoring/data/<week>/`. A tracked flag has the values `shards`, `both`, `store`; this ticket lands `both`, so git still gets every row. It adds a compare command (rows per kind; retro output from each side; token_report reads session transcripts, not these rows) and a store size report.
In `both`, readers use one side only (git), never a merge of the two.

## Out of Scope
The switch to `store`, the week-close fold and the warning changes (TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD). Deleting anything from the store. `src/` (the dashboard reader). Any permission, deny-list, gate-policy or role change.

## Acceptance Criteria
1. With the flag at `both`, every moved kind is written to git and to the store; the compare command reports equal row counts per kind and exits non-zero on a difference.
2. The retro gives identical output from either side on the same rows.
3. An unwritable store leaves the hook at exit 0 and the git row written.
4. The flag at `shards` writes nothing to the store, tested.
5. The compare command prints the store size.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC, TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD (step 2)

## Related Docs
docs/guides/cross_session_messages.md, docs/agent-monitoring/README.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/agent-monitoring/, tools/sessions/session_start_hook.py, tests/tools/

## Assumptions / Open Questions
CLAUDE.md wording for this row goes in TCK-20261220-CLAUDE-MD-RETIRE-WORDING (one owner diff), not here.

## Durable state, lifecycle and clocks
Rows live in the host state root (lifecycle: per week, folded weekly, retained N weeks); inspected via the retro tool.

## Problem
225 shard files in W51; 26 shard/stranded/close-week tickets; #1173 25.6k stranded rows; a staging rule in every commit.

## Approach
Move the write target; fold weekly; parallel-run first.

## Revert Path
Flip the writer flag back; shards resume in git.

## Implementation Notes
- The mirror is in `writer.write_line`/`write_lines`, so no writer changed. A row is mirrored only for a per-batch shard (`<batch>.<kind>.jsonl`) under a checkout's monitoring data directory; folded weekly files are not.
- The store is found from the target's own checkout by reading `.git` and `commondir` (no subprocess: a hook runs on every tool call).
- `store` mode is implemented in the writer and tested, but nothing reads the store yet: step 2 owns the switch.
- The compare command lists a git file with no store file apart (other host), fails it only when its branch is checked out here, skips weeks before `--since`, and warns for a folded week.

## Test Summary
105 `tests/tools` and `tests/static` files naming the writer or a module that writes through it, plus the read-view
test from #1229, on the light launcher after merging main (2c3ff8ce6): all passed except two
`test_secret_redact.py` cases, red on this host because the root disk has under 10 GB free; CI showed them green on efbd95ce0.

Review found that `test_monitoring_hook_subdirectory_cwd.py` mirrored its probe rows into the real store, because a
`git worktree` shares the git common dir. It now runs in a `git clone --shared` and checks the real store gains no
probe row. Over 118 tool/static files (the list above plus the ones that add a worktree or name a hook) the real store's
files and sizes did not change; the 3 rows written before the fix stay, older than any trial `--since` time.

## Files Changed
`tools/agent-monitoring/monitoring_store.py`, `tools/agent-monitoring/monitoring_store_compare.py`,
`tools/agent-monitoring/writer.py`, `tests/tools/test_monitoring_store.py`,
`tests/tools/test_monitoring_hook_subdirectory_cwd.py`, `docs/agent-monitoring/README.md`.

## Completion Summary
The hook-written kinds are written to git and to a store under the git common dir (`both`). Readers stay on git. The
switch to `store` and the week fold are TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD.
