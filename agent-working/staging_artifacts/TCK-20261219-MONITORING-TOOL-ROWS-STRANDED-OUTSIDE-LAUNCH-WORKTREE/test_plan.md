---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261219-MONITORING-TOOL-ROWS-STRANDED-OUTSIDE-LAUNCH-WORKTREE
artifact_type: test_plan
tags: [ai, governance, delivery]
---

# Test plan

Written at plan stage; nothing run. A pytest run needs rpg-planner's host slot first, outside minutes :00-:09.

## New tests (tests/tools/test_session_settings_freshness.py)
- Two worktrees (`git worktree add`): rows for this session's identifier dirty in the second tree -> a line naming that tree and the row count (AC3).
- Same two worktrees, nothing dirty -> no new line. The existing launch-tree case (`test_tool_rows_left_uncommitted_...`) stays unchanged.
- A different identifier's dirty shard in the second tree -> no line (other seats do not warn this session).
- A tracked, modified shard in the second tree -> only added lines counted.
- Not a git repo / `git worktree list` fails -> "" (fail-open).
- Mutant (by hand): drop the identifier filter; the other-identifier test must go red.

## Kept green
tests/tools/test_session_settings_freshness.py, tests/tools/test_session_resolve_and_hook.py, tests/tools/test_session_start_hook*.py (git grep -l session_start_hook / settings_freshness in tests/ before the S10), tests for week_close (run only).

## Fold checks (AC1, AC2, AC4)
sha256 of every copy against the tsv; per-week canonical tools.jsonl line counts before/after = copied rows minus exact duplicates; second close finds no shard; retro re-measure of W47-W50 rpg-implementer tool rows > 0 on this branch.
