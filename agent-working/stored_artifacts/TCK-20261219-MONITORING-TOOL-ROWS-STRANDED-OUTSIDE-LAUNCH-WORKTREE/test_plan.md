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

## New tests (tests/tools/test_session_settings_freshness.py), plan v2
Fixtures: a launch repo plus a second worktree; a fake `~/.claude/projects/<slug>` dir (monkeypatched home) with transcript files whose lines mention tree paths.
- A transcript line mentions the second tree's path inside a Bash command string (`cd <tree> && ...`), and a dirty events file sits there -> a line naming that tree, the row count and the week (the #1170 case; the events row has no session_id).
- A row from an earlier session of this seat (different transcript id, same dir) in a dirty tools shard -> warns.
- Another seat's session_id in a tools shard in the same tree -> not counted.
- A dirty file in a tree no transcript of this seat names -> no line.
- A tree path that is a prefix of another tree path (`wt/engage` vs `wt/engage-rejected`): only the transcript-named one warns.
- Each kind (tools, events, runs, governing_edits, manual_actions) counted.
- Nothing dirty, or no transcripts -> no new line; the launch-tree tests stay unchanged.
- More than 5 trees -> 5 lines, worst first; `git worktree list` failure or an unreadable transcript -> "" (fail-open).
- Mutants (by hand, once): (1) drop the session-id filter on tools shards: the other-seat test goes red; (2) restrict to tools.jsonl only: the events case goes red; (3) replace the transcript-mention key with the cwd key: the mention test goes red.

## Kept green
tests/tools/test_session_settings_freshness.py, tests/tools/test_session_resolve_and_hook.py, tests/tools/test_session_start_hook*.py (git grep -l session_start_hook / settings_freshness in tests/ before the S10), tests for week_close (run only).

## Fold checks (AC1, AC2, AC4)
sha256 of every copy against the tsv; per-week canonical tools.jsonl line counts before/after = copied rows minus exact duplicates; second close finds no shard; retro re-measure of W47-W50 rpg-implementer tool rows > 0 on this branch.
