---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261220-BRANCH-WRITE-SET-OVERLAP-REPORT
phase: open
date: 2026-12-25
tags: [process-improvement]
---

# Test plan

`tests/tools/test_branch_overlap.py`, on a scratch repository in `tmp_path` with real git and worktrees; `gh` is never called (inject `PrData` or use `--no-gh`).

1. Two branches change one file: one pair, with that path. (criterion 1)
2. Two branches change different files: no pair.
3. A monitoring shard, `docs/REGISTRY.yaml` and the working log changed on both: no pair. (criterion 2)
4. A path planned in one branch's plan.md and changed on the other: a pair, marked planned. A planned folder overlaps a file below it.
5. A plan without a "Files" section: counted, no path, no error.
6. A squash-merged branch: skipped by its PR head; and without `gh`, its landed path is dropped because it equals the base.
7. A stacked branch: listed as stacked, not as a pair.
8. A detached worktree: counted, not compared. No overlap at all: a clear line and exit 0.
9. `--json` holds every path when the text output is cut at 10.

Then run it once on this host with `--no-gh` and put the header, the number of pairs and the run time in the ticket. Run the light script on the new test file and on tests/tools/test_agent_working_paths_guard.py.
