---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-MONITORING-TOOL-ROWS-STRANDED-OUTSIDE-LAUNCH-WORKTREE
phase: done
date: 2026-12-19
tags: [ai, governance, delivery]
---

# TCK-20261219-MONITORING-TOOL-ROWS-STRANDED-OUTSIDE-LAUNCH-WORKTREE

## Title
Tool rows written in a tree other than the seat's launch worktree never reach main: fold the stranded rows and warn about every such tree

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
files 6; src 0; layers 1

## Request Summary
This is deep-retro finding 1 (TCK-20261219-DEEP-RETRO-W51-REPORT). The owner released it from the freeze on #1093 7859273444.

rpg-implementer and rpg-implementer-2 have 0 tool rows, 0 context_over rows and null durations on all 21 of their W51 runs. 43% of W51 tool rows (77% in W50) join to no run.

Cause, reported by rpg-planner on 12-19 and confirmed in `.claude/settings.json`: the Pre/PostToolUse hook commands run `git rev-parse --show-toplevel` in the shell's current directory. A seat that cd's into another tree therefore writes its rows there. Lane B's session launches in `.claude/worktrees/rpg` but works in `/mnt/data2/rpg-wt/engage-rejected`, where 25,591 tool rows (W47-W51) sit untracked. Lane A is probably the same.

## Scope
(a) Fold the stranded rows.
- File list: `/mnt/data2/rpg-measure/drafts/stranded_monitoring_rows_1219.tsv`, sha256 b2549e10a4635ffd5557febea49c3a87bd51ed5693b79af30230e7bfe94b6177 (rpg-planner 12-19; the planner verified it). Check the sha before use, and stop if it differs. It lists 16 files:
  - 15 in `.claude/worktrees/rpg` (branch rpg-gate-o3-by-group), covering W47-W51: tools shards for rpg-gate-o3-by-group in each week and rpg-flight-weighs-free-swing in W47, plus governing_edits.jsonl and manual_actions.jsonl;
  - 1 in `/mnt/data2/rpg-wt/engage-rejected`: W51 rpg-m1-item6-r2-eats-own-kind.events.jsonl, 13 lines, which holds the record_review row for PR #1170. That branch must never be pushed again, so this fold is its only path to main.
- Status `M` files (tracked and modified: W47/governing_edits.jsonl and the engage-rejected events file): fold ONLY the lines added against that tree's committed version (`git -C <tree> diff`), never the whole file, or rows already on main are duplicated. `??` files are copied whole.
- Correction to the Request Summary: the rows sit in the LAUNCH worktree `.claude/worktrees/rpg`; lane B commits from `/mnt/data2/rpg-wt/engage-rejected`. See Open Questions for the lasting-fix options.
- rpg-planner supplies the file list (path, line count, sha256 per file). Copy each file byte for byte into this branch under `agent-working/agent-monitoring/data/<week>/`. A name that clashes with an existing shard stops the work and is reported; do not merge or rename by hand.
- Verify each copy's sha256 against the list.
- Run `make agent-monitoring-close-week WEEK=<w>` for each closed week (W47-W50), one commit per week. W51 rows stay as shards until W51 closes.
- The originals are NOT touched here. rpg deletes them after this PR merges, by id, with the owner's delete OK via the lead.

(b) Warn about every tree that holds the session's rows.
- Today the SessionStart `monitoring:` unstaged-rows line (`tools/sessions/session_start_hook.py` l.295, `unstaged_tool_rows_line(worktree)`) checks only the launch worktree.
- Make it also report untracked or unstaged tool-row shards for this session's identifier in every worktree of the repository (`git worktree list`), naming each tree and its row count.
- It stays report-only: no flush, no second write path.

## Out of Scope
- Any change to `.claude/settings.json` (the hook key). That is a separate owner ask via the lead, once rpg says where the lanes commit.
- Deleting the originals.
- A per-turn context field (retro finding 4, not released).

## Acceptance Criteria
- AC1: Every listed file's sha256 matches at its new path. After the week closes, the per-week row counts of the canonical tools.jsonl grow by exactly the copied rows minus exact duplicates, recorded per week.
- AC2: A second close of each week finds no shard.
- AC3: SessionStart names a second worktree holding the session's unstaged rows, in a test with two worktrees. With none, it prints nothing new. The existing launch-tree case is unchanged.
- AC4: Re-measure with the retro: W47-W50 rpg-implementer tool rows are > 0 on this branch.

## Related Tickets
TCK-20261219-DEEP-RETRO-W51-REPORT, TCK-20261006-TOOLS-SHARDS-MISSING-FROM-WORKTREES, TCK-20261016-TOOLS-HOOK-LOADED-AND-LATE-ROWS-FLUSH, TCK-20261218-MONITORING-CLOSE-WEEK-BACKLOG-W44-W50.

## Related Docs
docs/agent-monitoring/README.md ("Tool rows that never reach `main`"): add a limits line citing this ticket.

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261006-TOOLS-SHARDS-MISSING-FROM-WORKTREES/.

## Related Code Areas
tools/sessions/session_start_hook.py, tools/sessions/settings_freshness.py (or wherever `unstaged_tool_rows_line` lives), tools/agent-monitoring/week_close.py (run only), tests/tools/.

## Assumptions / Open Questions
- Lasting fix: the investigation chooses one option, with costs, and the choice goes to the lead. If it touches settings.json or a seat launch, the lead takes it to the owner. Background (rpg-planner scan, 12-19): the lane's Bash cwd resets to the launch worktree after every call, so the hook always resolves to the launch tree, while the lane commits from its /mnt/data2/rpg-wt/* tree. All 25 data2 trees hold 0 unstaged monitoring files apart from the one #1170 row. The options:
  - (i) Launch each lane with its cwd in the tree it commits from. No code; a seat launch change.
  - (ii) The hook resolves a per-seat declared commit tree (e.g. an env var or a seat-card field), with the launch tree as the fallback. This is a settings.json and hook change, so it is an owner ask.
  - (iii) Keep the hook, and add a step that moves a launch tree's session shards into the commit tree at commit time (a pre-commit step in the data2 trees), or a periodic fold like this one.
  DECIDED: option (i), owner #1093 7859674093 (12-19). The rpg lanes are relaunched with their own work tree as the session directory, at each lane's next natural stop and whenever a lane moves to a new tree. No settings.json change. This ticket's fold is the only path to main for the rows already stranded; the (b) warning stays as the fallback. The investigation no longer chooses an option.
- Shard file names carry the writing branch/identifier. If two trees produce the same name for different content, stop and report.
- Host: a copy and a week close are light, but they still need rpg-planner's slot first.

## Durable state, lifecycle and clocks
The durable records are the canonical per-week tools.jsonl files. The fold only appends to them (week_close semantics).

## Problem
Tool rows from seats that work outside their launch worktree stay untracked, so per-seat cost and context figures leave those seats out.

## Approach
Copy the stranded rows and fold them with the existing week close. Widen the report-only warning to every worktree.

## Revert Path
Revert the PR. The original files are still in place until rpg deletes them after the merge.

## Implementation Notes

## Test Summary
close-week (q114, q118, q120, q121, each rc 0, canonical tools rows before -> after, shards 2/1/1/1 -> 0): W47 13310 -> 20240 (+6930 = 6009 + 921), W48 5460 -> 9643 (+4183), W49 7699 -> 13083 (+5384), W50 10240 -> 15623 (+5383); runs and events unchanged (W47 70/656, W48 27/255, W49 57/551, W50 44/444). The rise equals each folded rpg shard, so no duplicate row was dropped. Commits: W47 9364a6653, W48 e1b385eb6, W49 401b349aa, W50 d43cf8796. The engage-rejected events file was rechecked before closing: 13 lines, all already present, 0 appended.
Part (b), host slot 2026-12-19 (rpg-planner GO): tests/tools over the freshness, hook, gate_ledger and retro files, 389 passed (run 1 had one red from ticket 3, unrelated to this ticket). Four by-hand mutants, all killed in tests/tools/test_session_settings_freshness.py + test_session_resolve_and_hook.py:
- drop the session filter: 2 failed, 115 passed;
- tools-only file kinds: 6 or more failed;
- cwd key (`"cwd":"<path>"` instead of a path mention): 8 failed, 109 passed, incl. test_an_events_row_in_a_tree_named_in_a_bash_command_is_reported;
- prefix match is covered by test_a_path_that_prefixes_another_tree_path_does_not_match (red under the cwd mutant, as expected).
Part (a), fold (read-only on the rpg trees, tsv sha256 b2549e10a463... matched):
- 5 tools shards copied byte for byte, sha256 checked: 2026-W47 rpg-flight-weighs-free-swing (6009 lines), 2026-W47/48/49/50 rpg-gate-o3-by-group (921, 4183, 5384, 5383).
- 2026-W51 rpg-gate-o3-by-group.tools.jsonl: copied whole after the lanes were relaunched, 4121 lines (tsv 4099 + 22 pre-relaunch rows), sha256 d252267075306f6000182594f9bb18a544055fbeaa4f4cb19cfa6c43f8e8cb7c. rpg deletes the original against this sha.
- Week-level files dedupe-appended (in / already present / appended): W47 governing_edits 16/14/2 (the rpg tree's `git diff` adds exactly those 2, sha 7b3e93d8e468), W48 governing_edits 7/0/7, W48 manual_actions 4/0/4, W49 governing_edits 5/0/5, W49 manual_actions 1/0/1, W50 governing_edits 15/0/15, W50 manual_actions 2/0/2, W51 governing_edits 5/0/5, W51 manual_actions 21/0/21, W51 engage-rejected events 13/12/1.
Limit: the engage-rejected tree is live (rpg-implementer-2); rows it writes after the last fold go to a follow-up fold.

## Files Changed
tools/sessions/settings_freshness.py (unstaged_rows_other_trees), tools/sessions/session_start_hook.py (loop), tests/tools/test_session_settings_freshness.py and test_session_resolve_and_hook.py, docs/agent-monitoring/README.md (limits line, commit 0e0f0f1fb), the fold of the stranded rpg rows into agent-working/agent-monitoring/data (d78ddc138, 6ca449310), W47-W50 close-week commits, this ticket and its staging artifacts.

## Completion Summary
SessionStart now reports monitoring rows of any file kind left in another worktree that the seat's own transcripts name (report only, fails open). The 25.6k rows stranded by the two rpg lanes were folded into this branch (5 whole-file tools shards byte for byte, the final W51 shard 4121 lines sha d2522670…cb7c, 10 week-level files deduplicated) and W47-W50 were closed. Limits: the warning is a look-here line, not a count of fault (only tools rows carry a session_id); the originals stay until rpg deletes them against the recorded sha; the engage-rejected tree is live, so rows written after the last fold go to a follow-up fold. Not done: the retro re-measure of W47-W50 rpg-implementer tool rows (test plan item) was not run in a host slot.

