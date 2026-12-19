---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261219-MONITORING-TOOL-ROWS-STRANDED-OUTSIDE-LAUNCH-WORKTREE
artifact_type: investigation
tags: [ai, governance, delivery]
---

# Investigation: tool rows stranded outside the launch worktree

Written at plan stage. Evidence labels: inspected = read, not run.

- Inspected: `tools/sessions/settings_freshness.py::unstaged_tool_rows_line` (l.208) resolves only `git rev-parse --show-toplevel` of the given directory; it counts added lines of every dirty or untracked `*tools.jsonl` under `agent-working/agent-monitoring/data` in that one tree. Callers: `tools/sessions/session_start_hook.py` l.295 (SessionStart notes) and tests in `tests/tools/test_session_settings_freshness.py` (l.255-300) and `tests/tools/test_session_resolve_and_hook.py` l.643 (monkeypatched).
- Inspected: shard file names carry the batch identifier (`tools/agent-monitoring/monitoring_batch_identifier.py::resolve_batch_identifier(cwd)`, `sanitize_for_filename`; `monitoring_shard_paths.py::per_identifier_shard_paths`). So a session's rows are in `<identifier>.tools.jsonl`, and the same name appears in any tree the hook ran in.
- Inspected: the tsv `/mnt/data2/rpg-measure/drafts/stranded_monitoring_rows_1219.tsv` sha256 matches b2549e10...6177 (checked 12-19 before any copy). 16 files: 15 in the rpg launch tree, 1 in engage-rejected (events file, status M: only the added lines are folded).
- Lasting fix: decided by owner #1093 7859674093 (option (i), seat relaunch from the committing tree). No settings.json change. Part (b) is the fallback warning.
- Open (not yet verified): whether `.claude/worktrees/rpg` and `/mnt/data2/rpg-wt/engage-rejected` still hold the same bytes as the tsv at copy time (the copy step re-checks every sha256 and stops on a mismatch).
