---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261115-SPECIES-HOSTILITY-TEST-EDITS-A-TRACKED-DATA-FILE-IN-PLACE
phase: inprogress
date: 2026-12-24
tags: []
---

# Investigation

- Q1: the lab orchestrator has no content root argument; it reads repo-relative paths (data/content, data/worlds, data/lab_runs, data/runs).
- ContentPathConfig's default is a frozen dataclass default and other readers hard-code "data/content", so patching one loader would miss some.
- chdir into a copy of data/ covers all of them. config/ is linked for the SimQ worker's relative paths; it is only read.
- src/worldbuilding/compiler.py:120 reads spawn_tables.yaml by absolute path: read-only, not the file under test.
- AC3: a search of tests/ for writes to data/ paths found only tmp_path writes; no new todo.
