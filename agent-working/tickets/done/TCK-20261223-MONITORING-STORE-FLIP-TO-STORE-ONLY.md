---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-MONITORING-STORE-FLIP-TO-STORE-ONLY
phase: done
date: 2026-12-23
tags: [process-improvement, agent-monitoring]
---

# TCK-20261223-MONITORING-STORE-FLIP-TO-STORE-ONLY

## Title
R7 last step: hook-written monitoring rows go only to the host store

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
files 4; src 0; layers 0

## Request Summary
Last step of R7 (owner #1093 7884291197, retirement contract). TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD builds the export, the readers and the week close with `MODE` still `both`; this ticket sets `MODE = "store"`. Split 2026-12-23 by agent-working-planner-u24, because the seven-day comparison and the owner's answer on delete protection cannot exist before 2026-12-29 and the code can merge earlier.

## Scope
Set `MODE = "store"` in `tools/agent-monitoring/monitoring_store.py` and change the tests that pin the mode. Record the comparison result of both hosts.

## Out of Scope
Pruning the store. CLAUDE.md wording (TCK-20261220-CLAUDE-MD-RETIRE-WORDING). `src/` readers.

## Acceptance Criteria
1. (Changed by the owner 2026-12-24, #1093 8027069404: one last comparison per host ends the parallel run; an unexplained row stops the switch on that host. MET on both hosts, see the final readings.) Seven days of parallel run on u24 (from 2026-12-22T14:57:00Z) and on Ubuntu (from 2026-12-22T15:04:31Z), compare output recorded per host. Every `git_only` batch is mapped to its worktree and the time that worktree first had 8858107a3; no difference stays unexplained.
2. Before the `MODE` change merges, every kind in `MOVED_KINDS` is proven: at least one row written by a real session with the store code, on each host, and the comparison shows the git row and the store row equal. This names `precompact` and `role_boundary`, which had no such row on 2026-12-23 (testing-planner's precompact rows, last 06:08Z, predate its merge of the store code at 07:01Z). Zero rows on both sides is not proof. A kind that is still unproven is taken out of `MOVED_KINDS`, so it stays in git, and the record says so.
3. The owner has decided the delete protection for the store path, and it is in place, before the flip.
4. A clone that does not outlive its session (a cloud session) still writes git shards after the flip, shown by a test.
5. (Moved 2026-12-24 to TCK-20261224-MONITORING-STORE-CHECKS-AFTER-THE-SWITCH: it can only be checked after the merge and the next week close. The epic waits for that ticket.)
6. `docs/agent-monitoring/README.md` names the seat that closes the week on each host (ubuntu: agent-working-planner, decided by the ubuntu lead 2026-12-23; u24: agent-working-planner-u24, committed by its implementer) and says what a missed close means: the rows wait in that host's store, SessionStart names the week, and a later close exports them.
7. Before the `MODE` change merges, the `MemoryError` of host job q336 (b10915ea2, 117 test files in one process, stopped at 47%) is either explained, or shown not to come from the store code: the same file list in one process under the same memory cap, once at the merge base of b10915ea2 with main and once at the flip's head, with peak virtual size (VmPeak) and peak resident size of both recorded, and the virtual size after each test file, so growth has a name. The split run q341 passing (3021) does not settle it. The job goes through the host queue.
8. `.claude/workflows/simq-audit.js` Step 2 counts tool calls through `read_paths()`. Today it reads one git shard, so after the flip it would record `tool_call_count` 0 on every simq-audit event, and `record_events.py` does not correct that workflow. A test runs the snippet in a clone in store mode.
9. (added 2026-12-24, found by the implementer) `.claude/workflows/simq-audit.js` parses under the Workflow runtime's options: the backticks around `python3 tools/layer_registry.py list` in its scoper prompt are escaped, and any later error the parser then shows is fixed too. `test_workflow_runtime_acorn_parse.py` pins it as parsing; until now that test pinned the failure as out of scope. The prompt text itself does not change.
10. (added 2026-12-24, found by the implementer; the files are rpg-owned, so only with rpg-planner's yes) The guards that a test run leaves the real monitoring files alone still see a stray row of a moved kind. They read git shards only: `tests/agent_replay/` (test_no_mutation_snapshot, test_pilot_isolation), `tests/agent_replay_codex/test_monitoring_provenance.py`, `tests/agent_codex_runtime_shadow/test_containment.py`, and the session guards in the conftest of agent_codex_pilot_executor, agent_codex_realrepo_pilot_harness and agent_codex_posttool_adapter. In those five or six directories the code under test runs with `CLAUDE_CODE_REMOTE=true`, so it writes where the guards look; for each directory where the code under test can write a `tools` row, a throwaway mutation shows the guard failing. `runs` and `events` are not moved, so their guards are unaffected. rpg-planner's yes, 2026-12-24, for the seven named files only, test-only: (a) each guard is shown red by one stray tool row written through the code under test, with the result in the PR body; (b) the variable is set by a per-test fixture or the child process environment, never for the whole test session; (c) the PR body says that the guards then check the git path and not a stray write into the store; a store check (rows before and after) is added if it is cheap and does not fail when another session writes to the shared store meanwhile, otherwise a ticket is filed for it.

## Related Tickets
TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD (first), TCK-20261220-MONITORING-ROWS-OUT-OF-GIT, TCK-20261219-SEAT-COMMUNICATION-EPIC

## Related Docs
docs/agent-monitoring/README.md

## Related Stored Artifacts
The plan of TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD.

## Related Code Areas
tools/agent-monitoring/monitoring_store.py, tests/tools/

## Assumptions / Open Questions
Owner item, open: `rm` in the store path runs without a question today. Asked with the CLAUDE.md and settings diff about 2026-12-29.
Comparison readings so far (2026-12-23):
- Ubuntu 07:09Z, as reported by its agent-working-planner through the leads, not rerun here: store_only 0 in every kind; 144 git_only rows in three branches, 88 from a worktree without the store code and 56 older than their branch's first store row. precompact and role_boundary: no rows on either side, so unproven there.
- u24 07:20Z, rc 1, store_only 0 in every kind, no defect. Each git_only tools row is older than its batch's first store row, except two of rpg-simq-nightly (07:03:14Z, 07:03:16Z): that worktree aborted its merge of main at 07:03:13Z and ran the old code until it merged again at 07:03:29Z. The other kinds' git_only rows are all older than the store code in their worktree.
- u24 about 08:00Z, rc 1, store_only 0 in every kind, no defect. 24 differing files on 8 branches; in each, the newest git_only row is older than the time that worktree's HEAD first held 8858107a3 (read from its reflog; closest gap 4 s).
- Ubuntu 11:06Z on 856a1755d, as reported through the leads, not rerun here: exit 1, store_only 123, all on a local branch no worktree had checked out (45ccaf2c9), so not lost. Proven there: tools, manual_actions, context_over, reset_boundary, governing_edits. Not proven: precompact, role_boundary. The final readings use the tool with TCK-20261223-STORE-COMPARE-READS-ROWS-ON-BRANCHES-THAT-ARE-NOT-CHECKED-OUT.
- u24 about 11:00Z, exit 1, no defect. store_only 50, all on local branch rpg-planner-filings-after-1225. git_only 2245 (tools 2164) in 8 branches, each mapped: in seven, the newest git_only row is older than the time that worktree's HEAD last gained 8858107a3 (reflog; closest gap 4 s); rpg-planner-filings-after-1225 is no longer checked out, and there the newest git_only row (06:53:43Z) is older than its first store row (07:02:45Z). precompact and role_boundary: 2 store rows each, all matched, so proven on u24.
- u24 12:22Z at a81911824 (first reading with the fixed tool), exit 1, no defect. store_only 0 in every kind; the 50 rows of 11:00Z now show as "in git only on a ref". git_only 2245 (tools 2164), the same total per kind as at 11:00Z, so no row has gone to git alone since. The 3 governing_edits rows of rpg-planner-filings-after-1225 listed as "not written by the store on this host" are from 01:23:28Z or earlier, before that branch's first store row (07:02:45Z).
- u24 2026-12-24 01:30Z (planner), exit 1, no defect. store_only 0 in every kind; git_only 2245 with the same total per kind as at 12-23 12:22Z, so no row has gone to git alone since.
- Ubuntu 2026-12-24 01:28Z on a81911824, as reported through the leads, not rerun here: store_only 0 in every kind; 146 git_only rows, unchanged. precompact proven (store 2, git 2, automatic compactions of rpg-implementer-ubuntu at 12-23T17:55:56Z and 12-24T00:42:04Z) and role_boundary proven (1 and 1, byte-equal). With the kinds proven earlier, criterion 2 is met on both hosts.
- FINAL u24 2026-12-24 about 08:50Z (planner), exit 1, no unexplained row. store_only 22, git_only 3148 (3170 in the first read minutes earlier: 22 rows of testing-implementer-2-group-run-only-test-failures left the checkouts when that seat committed them and switched branch; they are the store_only 22 below). Outputs: /mnt/data2/tmp-u24/store-switch/final-compare-u24-2026-12-24/.
  - git_only 883, batch `main`: the ubuntu main checkout's rows, brought by #1259 (e218e82b6). None of their 10 tools sessions has a transcript on u24, the other kinds name seat lead-planner, and both hosts call that batch `main`.
  - git_only 2245 in eight older batches, the same total as every reading since 12-23 11:00Z, all written before that worktree had 8858107a3 (reflog), or before the batch's first store row where the branch is no longer checked out (rpg-planner-filings-after-1225); rpg-simq-nightly's last two rows fall in its aborted merge (07:20Z reading). 1 more in lead-u24-rules, whose worktree still has the old code.
  - git_only 19 in testing-implementer-2-due-goal-pass-known-reds: the same lines are in the store under testing-implementer-2-fixed-waits-in-two-tests; that seat carried its uncommitted rows to the next branch.
  - store_only 22 in the same batch: the same lines are on origin/testing-implementer-2-group-run-only-test-failures, in that branch's file. Same cause. Every one is in both places, under another file name.
- FINAL Ubuntu 2026-12-24 08:47Z and 08:48Z, as reported by its agent-working-planner, not rerun here: no unexplained row. store_only 13 (11 carried to the next branch, 2 lost by git when a seat restored its shard and kept by the store); git_only 158 (146 from before the dual write, the same 11, 1 row from a subfolder, TCK-20261224-MONITORING-ROW-FROM-A-SUBFOLDER-LANDS-IN-A-STRAY-FOLDER).
- Limits of the final readings: a row missing from both sides does not show; W52 has folded files for five kinds, so a row the store lost that is only in a folded file does not show. Neither is closed here.
- q336 read 2026-12-23 (planner, from its saved output; inspected, not rerun): a `MemoryError` inside the process, not a kill by the 6G job cap. `tests/conftest.py` sets a soft `RLIMIT_AS` of 4 GB (medium budget) at each test's setup, which counts virtual address space over the whole process. Hypothesis to test: one long process passes 4 GB of address space; open is whether the store code adds to it.
- Criterion 7 answered 2026-12-23 (host job q356, outputs /mnt/data2/tmp-u24/store-switch/mem1/): the `MemoryError` is not from the store code. One process per arm, same file list: dd785a759 (before the store switch code) and the flip build 94a0cd6ca both ended in `MemoryError` at VmPeak 4194304 kB, exactly the conftest's 4 GB `RLIMIT_AS`; peak resident 1.72 and 1.73 GB. `tests/tools/test_duckdb_view.py` alone adds about 3.39 GB of virtual size in both arms. The base stopped after 75 files, the flip build after 109. The base lacks `test_monitoring_store_only.py`.
- First test run of the flip build (q358, 170 files in 17 processes): 49 failed. 46 are tests that read hook rows from git shards; they are to follow the rows into the store. 3 in `test_secret_redact.py` depend on the host's free disk space (the disk-headroom advisory row came first). Seen there, not fixed here: that advisory row writes `session_id` without redaction.
- Reader check of the flip build at 01d57d647 (2026-12-23, inspected, nothing run): one non-test reader of a moved kind goes past `read_paths()`, `simq-audit.js` Step 2 (criterion 8). Not audited: ad hoc shell snippets in agent and skill markdown beyond a file-name search, and `--data-dir` overrides.
- Limit of both readings: W52 already has folded files for five kinds, so a row the store lost that is only in a folded file would not show. The final record states or closes this gap.
- Criteria 2 (tightened) and 7 were added 2026-12-23 by agent-working-planner-u24 after a question from lead-planner-u24. Before that, criterion 2 let a kind pass by being named as unproven.

## Durable state, lifecycle and clocks
Rows live in the host store per week and kind; exported to git at the week close; not pruned here.

## Problem
Every session still commits hook-written rows in per-branch shards, and rows on unmerged branches are stranded.

## Approach
Flip one flag once the comparison is clean and the owner has answered.

## Revert Path
Set `MODE` back to `both`, run the export for all weeks, commit.

## Implementation Notes
### For the PR body: what a seat must do, and the revert
- No pause and no relaunch. A worktree starts writing store-only when it merges main, because each hook runs the code of its own worktree. Seats merge main at their next normal stop; no common moment is needed.
- Until then: code with the dual write keeps writing git and the mirror; older code writes git only. Both are read as today, nothing is counted twice and nothing is lost; their rows are committed in the branch as today. Rows written before the switch stay in git; the store does not take them over.
- A tree without the switch does not export: close W52 only from a tree that has it.
- Reports on the other host, readers of a git ref and the ops dashboard see store rows only after the export is committed at the week close.
- Revert: (1) a PR sets `MODE = "both"`; (2) every worktree in use merges it, a worktree that has not keeps writing store-only; (3) then on each host, once, `python3 tools/agent-monitoring/monitoring_store_export.py --all` and commit the `@store` files. Do not delete `<git-common-dir>/agent-monitoring/only/`. A row the store missed meanwhile is lost.

Live `rm` check, 2026-12-24 09:57Z to 09:58Z, after #1293 (b45612115), in the agent-working-planner-u24 session with the merged settings, on empty scratch folders named `agent-monitoring`: no trailing slash, trailing slash, and `cd <parent> && rm -d agent-monitoring`. The owner confirmed that all three showed a permission prompt. Not covered: `find -delete`, Python, or any command other than `rm`.

Built 2026-12-23 and 24:
- `MODE = "store"` in `monitoring_store.py`; the tests that pinned `both`, or read hook rows from git shards, follow the rows or say they test the git path.
- `simq-audit.js` Step 2 counts tool calls through the readers, and the file parses again.
- Criterion 10: of the seven named guard files, the six that run code that writes set `CLAUDE_CODE_REMOTE=true` for it; `test_monitoring_provenance.py` only reads and does not set it. They check the git path, not a stray write into the store. Three also check the store by provider or run id; four do not (`test_no_mutation_snapshot` and the conftests of `agent_codex_pilot_executor`, `agent_codex_realrepo_pilot_harness`, `agent_codex_posttool_adapter`). Follow-up: TCK-20261224-FOUR-TEST-GUARDS-CANNOT-SEE-A-STRAY-WRITE-INTO-THE-MONITORING-STORE.
- The two `test_duckdb_view.py` asserts show the captured stderr of `main()`; no fix of the failure itself.
- Owner-approved patch 2 applied to `CLAUDE.md`, changed lines unchanged (sha256 c1f28cab).

## Test Summary
Host job q420 on b85b2d0b6 (197 test files, 18 pytest processes, 2G each): 4188 passed, 45 skipped, 0 failed. The files are those of the flip build, the changed test files and those naming CLAUDE.md, monitoring_store or simq-audit.
Criterion 10 (a), host job q373 on 13711cc85: all six planted stray tool rows turned their guards red. Its one failure with no planted row was a test asserting "tmp" is not in the path, because the clone was under a tmp folder.
The test that pins `simq-audit.js` as parsing was skipped in q420 (no `frontend/node_modules/acorn` in that tree), and CI does not install acorn for tests/tools either; agent-working-planner-u24 parsed all 11 workflow files at this head with the runtime's options and all pass.

## Files Changed
- tools/agent-monitoring/monitoring_store.py
- .claude/workflows/simq-audit.js
- CLAUDE.md, docs/agent-monitoring/README.md
- tests/tools/ and the seven guard files under tests/agent_*

## Completion Summary
Hook-written rows of the moved kinds now go only to the host store; a cloud session still writes git shards. The checks that need the merged change and a week close are in TCK-20261224-MONITORING-STORE-CHECKS-AFTER-THE-SWITCH.
Known gap: a stray write into the store is not seen by four of the seven leave-no-trace guards.
