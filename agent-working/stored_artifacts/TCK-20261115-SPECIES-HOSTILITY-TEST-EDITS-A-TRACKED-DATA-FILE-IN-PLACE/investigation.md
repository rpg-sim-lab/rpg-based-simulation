---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261115-SPECIES-HOSTILITY-TEST-EDITS-A-TRACKED-DATA-FILE-IN-PLACE
phase: done
date: 2026-12-24
tags: []
artifact_type: investigation
---

# Investigation

- Q1: the lab orchestrator has no content root argument; it reads repo-relative paths (data/content, data/worlds, data/lab_runs, data/runs).
- ContentPathConfig's default is a frozen dataclass default and other readers hard-code "data/content", so patching one loader would miss some.
- chdir into a copy of data/ covers all of them. config/ is linked for the SimQ worker's relative paths; it is only read.
- src/worldbuilding/compiler.py:120 reads spawn_tables.yaml by absolute path: read-only, not the file under test.
- AC3: found no other test that writes to a tracked data/ file. Searched all 2623 tests/**/*.py with an AST script for open(write mode), write_text/bytes, unlink, rmtree, rename and copy whose target is a path into data/{content,worlds,expectation_packs,world_modules}. Other hit: tests/unit/worldassembly/test_assembly.py:524 creates data/worlds/resolved_asm_test (untracked) and removes it. handle_list rewrites data/worlds/world_index.json, but tests/cli/test_world_cli.py patches its repository to tmp_path. Indirect writes through other src code were not traced.
