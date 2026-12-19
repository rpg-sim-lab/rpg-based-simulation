---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261219-MONITORING-TOOL-ROWS-STRANDED-OUTSIDE-LAUNCH-WORKTREE
artifact_type: plan
tags: [ai, governance, delivery]
---

# Plan: fold stranded rows (a) and warn about every tree (b)

## (b) settings_freshness.py + test (plan v2: P1, P2 of the planner review)
Key finding, inspected 12-19: monitoring rows do not all carry a `session_id`. `*.tools.jsonl` rows do; `*.events.jsonl` (the #1170 record_review row), runs, governing_edits and manual_actions rows do not. So `session_id` alone cannot find the most important stranded row.
- Key (plan v3, planner P1b): the cwd key fails too, because the shell cwd resets to the launch tree and lanes reach another tree with `cd <tree> && ...` inside a Bash command; no record's `cwd` names that tree (planner checked the rpg seat's transcripts: 12 of 13 contain the string `rpg-wt/engage-rejected`, none has it as a cwd). So: take each worktree from `git worktree list --porcelain` other than the launch tree; it is this seat's if its path occurs as a byte substring in any of the seat's newest 8 transcripts (`~/.claude/projects/<slug of the launch tree>/*.jsonl`, `bytes.find` per path), matched on the full path followed by `/`, a quote or the end of the string, so `rpg-wt/engage` does not match `rpg-wt/engage-rejected`. Stable across /clear and compaction. Budget exhausted: print nothing, never a partial result.
- In each such tree count the added lines of dirty or untracked monitoring files of EVERY kind under `agent-working/agent-monitoring/data` (`*.tools.jsonl`, `*.events.jsonl`, `*.runs.jsonl`, `*.gate_verdicts.jsonl`, `*.working_log.jsonl`, governing_edits.jsonl, manual_actions.jsonl). For `*.tools.jsonl` files only, additionally keep rows whose `session_id` is one of this seat's transcript ids (file stems), so a tree shared with another seat's tool rows does not count them. Other kinds have no session_id, so for them the tree set is the key; if two seats ever share one tree the line may name rows that are not this seat's: it is a warning to look, not a count of fault.
- Cost cap: read only the newest 8 transcripts, scan by streaming for `"cwd"` with a 2 s total budget and a 40-tree cap, fail open to "" past either. One line per tree, worst (most rows) first, at most 5 lines: `monitoring: N row(s) in K file(s) (<weeks>) sit in <tree>, not in any commit; they never reach main from there.` Report-only; no flush, no second write path.
- Launch-tree behaviour (`unstaged_tool_rows_line`) is unchanged; session_start_hook.py l.295 gets the new helper through the same loop.
- Keys considered and rejected: the file-name batch identifier (v1), transcript `cwd` (v2): a row written while cwd is another tree is named for that tree's branch, so it misses the real case.

## (a) fold, host-gated
1. Ask rpg-planner for a slot before the reads of the rpg trees and before each close-week run; HOST JOB ENDED rc=<n> after each.
2. Re-check the tsv sha256 (done once, matches). Two kinds of file (planner review P3; clashes with main ca6a3f470 are certain for the week-level files):
   - Whole-file `??` tools shards (rpg-gate-o3-by-group W47-W51, rpg-flight-weighs-free-swing W47): copy byte for byte; a name clash on one of these STOPS the work and is reported.
   - Week-level files that exist on main (W48-W51 governing_edits and manual_actions, W47 governing_edits `M`, the engage-rejected events `M`): append only the lines that are not already byte-identical to a line in main's file. For `M` files first take the `git -C <tree> diff` added lines, then de-duplicate the same way. Record per file: lines in, already on main, appended.
3. Verify: sha256 of the whole-file shard copies against the tsv. For the appended files check that lines-in = already-on-main + appended and that the file's line count grew by exactly `appended`.
4. `make agent-monitoring-close-week WEEK=<w>` for W47-W50, one commit per week; W51 stays shards. Record per-week canonical tools.jsonl row counts before and after.
5. Second close of each week finds no shard (AC2).
6. Docs: limits line in `docs/agent-monitoring/README.md` ("Tool rows that never reach `main`") citing this ticket.
7. Originals are not touched.

## Scope guards
No `.claude/settings.json` change. No deletion of originals. No per-turn context field.
