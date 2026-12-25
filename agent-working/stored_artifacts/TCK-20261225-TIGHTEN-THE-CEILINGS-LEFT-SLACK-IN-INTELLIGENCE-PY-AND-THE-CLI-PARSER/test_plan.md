---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-TIGHTEN-THE-CEILINGS-LEFT-SLACK-IN-INTELLIGENCE-PY-AND-THE-CLI-PARSER
artifact_type: test_plan
tags: [testing]
---

# Test plan

| Criterion | Proof |
|---|---|
| No row raised or added | scripted comparison with main's file: 19 lowered, 3 removed, 0 raised, 7 held |
| Removed rows are paid off | see investigation |
| Committed tree clean | `python3 -m codebase.health check`: OK |
| Open `src/` PRs unaffected | `git merge-tree` plus `check` per PR: all OK |

No code changes, so no pytest run.
