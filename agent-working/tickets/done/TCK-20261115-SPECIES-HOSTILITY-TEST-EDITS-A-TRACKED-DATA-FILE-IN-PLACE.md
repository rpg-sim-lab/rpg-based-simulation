---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261115-SPECIES-HOSTILITY-TEST-EDITS-A-TRACKED-DATA-FILE-IN-PLACE
phase: done
date: 2026-11-15
tags: []
---

# TCK-20261115-SPECIES-HOSTILITY-TEST-EDITS-A-TRACKED-DATA-FILE-IN-PLACE

## Title
The slow species-hostility metamorphic test rewrites the tracked data/content/social/species_relations.yaml in place, so a killed run leaves the repo dirty and breaks the next run

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P3

## Request Summary
Found by platform-implementer during the world-farm runs (2026-11-15) and relayed by platform-planner. Checked by rpg-planner-ubuntu on origin/main.

tests/integration/lab/test_species_relations_metamorphic_validation.py::test_species_hostility_increase_does_not_decrease_combat_engagement_rate (@pytest.mark.slow) reads SPECIES_RELATIONS_PATH (l.38, 146), writes a temporary human<->human row into the tracked file (l.198), and restores it in a `finally` (l.240-246). A killed run, by SIGKILL, a timeout reaper or session close, skips the `finally`. The tracked file stays modified, and the next run fails the test's non-vacuity guard. While it runs, any other test or process reading that file in the same checkout sees the mutated row. That covers xdist workers in a slow lane, and another session in the main checkout.

Not a regression: it passes on origin/main (about 298 s).

## Scope
1. Make the variant without touching the tracked file. Either copy the content tree, or the one file, to tmp_path and point the loader at it, or monkeypatch the species-relations loader or its path. Do it the same way the repo's other content-variant tests do, if any exist.
2. Keep the test's meaning: the same two variants, the same assertion, and the same non-vacuity guard.
3. Remove the restore-in-finally, since nothing is left to restore, and add an assert that the tracked file is byte-identical before and after.

## Out of Scope
The species-relations content itself, and any other test.

## Acceptance Criteria
1. After the change, `git status data/` is clean during the run and after a forced kill: start the test, kill it mid-run, then check `git status`.
2. The test's verdict is unchanged on origin/main, shown by one run before and one after.
3. No other test edits a tracked file under data/ in place. Grep tests/ for open(..., "w") on data/ paths, and list any others found as separate todos.

## Related Tickets
TCK-20261115-WORLD-FARM-RUNS-WORLDS-SIDE-BY-SIDE-WITHOUT-CLASHING (where it surfaced).

## Related Docs
docs/testing/test_taxonomy.md

## Related Stored Artifacts
None.

## Related Code Areas
tests/integration/lab/test_species_relations_metamorphic_validation.py; the species-relations content loader (src/content/).

## Assumptions / Open Questions
Q1: does the lab orchestrator take a content root, or only read repo-relative paths? That decides between the temp-copy and monkeypatch approaches.

## Problem
tests/integration/lab/test_species_relations_metamorphic_validation.py:206 writes the tracked species_relations.yaml; only a `finally` puts it back.

## Approach
Copy the tracked folders of data/ to tmp_path and run from there; every path the run reads or writes is relative. No src/ change.

## Revert Path
Revert the one test commit.

## Implementation Notes
Allowed by the owner, #1093 8015742335. Dispatched by testing-planner.
Slow test, about 5 min per run, so verifying it needs a slot: cores 4-5 under the usual run rules. Unscheduled; dispatch needs a go.

## Test Summary
Host job q382 on head 98c005871 (the test's final version):
- Before (base b8a21db1a) passed in 307 s, after passed in 300 s; per-seed counts identical (seeds 301-310: baseline all 0; high 1, 5, 4, 11, 5, 1, 16, 3, 5, 18).
- AC1: a run killed at 230 s (rc 137) left a copy holding the appended human_to_human row; `git status --porcelain data` was empty.
- AC3: no other test found that writes to a tracked data/ file. An AST search of 2623 tests/**/*.py for write, unlink, rmtree, rename and copy calls targeting data/{content,worlds,expectation_packs,world_modules}. tests/unit/worldassembly/test_assembly.py:524 creates and removes its own untracked world folder. handle_list rewrites data/worlds/world_index.json, but tests/cli/test_world_cli.py points it at tmp_path. Writes made indirectly by other src code were not traced.

## Files Changed
tests/integration/lab/test_species_relations_metamorphic_validation.py

## Completion Summary
The test runs from a copy of the tracked data folders in tmp_path and never writes the tracked file; its variants, guard and assertion are unchanged. No src/ change.
