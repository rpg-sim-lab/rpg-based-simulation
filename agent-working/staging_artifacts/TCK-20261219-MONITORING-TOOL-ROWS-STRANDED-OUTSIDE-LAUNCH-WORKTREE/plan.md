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

## (b) settings_freshness.py + test (code, no host needed for design; pytest needs a slot)
- Add `unstaged_tool_rows_other_trees(directory) -> list[str]` (or extend `unstaged_tool_rows_line`) in `tools/sessions/settings_freshness.py`: take the launch tree's batch identifier (`resolve_batch_identifier`, sanitized), list worktrees with `git worktree list --porcelain` (run in the launch tree), skip the launch tree itself, and in each other tree count the added lines of dirty or untracked `<identifier>.tools.jsonl` files under `agent-working/agent-monitoring/data`. One note line per tree: `monitoring: N tool row(s) for this session sit in <tree path> (<weeks>), not in any commit; they never reach main from there.` Report-only; fail-open to "" (like the existing function); no flush, no second write path.
- Only this session's identifier is counted, so other seats' dirty shards in their own trees never warn this session.
- `session_start_hook.py` l.295: add the new lines to the existing tuple loop. Launch-tree behaviour unchanged.
- Rate: one extra `git worktree list` plus one `git status` per other tree; cap at 40 trees and 2 s total, then print nothing (fail-open) so SessionStart cost stays small.

## (a) fold, host-gated
1. Ask rpg-planner for a slot before the reads of the rpg trees and before each close-week run; HOST JOB ENDED rc=<n> after each.
2. Re-check the tsv sha256 (done once, matches). For each row: `??` copy byte for byte into `agent-working/agent-monitoring/data/<week>/`; `M` files: take only the `git -C <tree> diff` added lines, appended to the same-named file already on this branch (the engage-rejected events file; W47 governing_edits.jsonl). A name clash on a `??` file stops the work and is reported.
3. Verify each copy's sha256 against the tsv (the `M` rows: line count of the added part against the tsv's count, with the diff).
4. `make agent-monitoring-close-week WEEK=<w>` for W47-W50, one commit per week; W51 stays shards. Record per-week canonical tools.jsonl row counts before and after.
5. Second close of each week finds no shard (AC2).
6. Docs: limits line in `docs/agent-monitoring/README.md` ("Tool rows that never reach `main`") citing this ticket.
7. Originals are not touched.

## Scope guards
No `.claude/settings.json` change. No deletion of originals. No per-turn context field.
