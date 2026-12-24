---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261126-RENAME-THE-TEST-PHASE-N-FILES-TO-NAMES-THAT-SAY-WHAT-THEY-TEST
artifact_type: test_plan
date: 2026-12-24
tags: []
---

# Test plan

| criterion | proof |
|---|---|
| names unique, content-based | basename check over tracked files; testing-planner reads the tables |
| R100 unless docstring edit | `git diff -M --name-status origin/main` |
| removed from KNOWN_OFFENDERS, guard green | rpg_light.sh tests/tools/test_file_names_carry_meaning.py |
| no behaviour change | per CI job, passed and skipped against main's last green run |

No local run of the renamed unit tests: rpg_light.sh covers tests/tools and tests/static only.
