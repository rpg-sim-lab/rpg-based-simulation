---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261218-A-STANDARD-BEHAVIOUR-KIT-RUNS-BASE-AGAINST-HEAD-IN-ONE-COMMAND-WITH-ONE-REPORT
artifact_type: investigation
phase: done
date: 2026-12-18
tags: [testing]
---

# investigation for TCK-20261218-A-STANDARD-BEHAVIOUR-KIT-RUNS-BASE-AGAINST-HEAD-IN-ONE-COMMAND-WITH-ONE-REPORT

Written at close.

- Source of the commands and formats: q94's `kit.sh` section 1 (lines 91-108) and its `out_v1` outputs (read-only copy; testing-planner gave the paths). The `.out` files show the real summary lines: health `OK|FAIL: N new, M worse, ...`, contracts `**Import contracts (blocking):** 17 kept, 0 broken`, mypy (kit-written) `mypy filter: raw lines 1293, 0 new`, ruff concise closing lines.
- q94's ruff rows drop line and column; the fixture puts them back (fixtures README).
- `done_checker_static.py` resolves `data/runs` relative to the cwd, so cleanup runs it inside the worktree.
- `test.yml` runs only on pull_request, push to main, schedule and workflow_dispatch: unit tests were run by `gh workflow run test.yml --ref <branch>`.
- Not done here: AC4 (one host run on #1158's pair) and AC5's mypy/code health run need rpg-planner's HOST GO; q94 holds the host.
