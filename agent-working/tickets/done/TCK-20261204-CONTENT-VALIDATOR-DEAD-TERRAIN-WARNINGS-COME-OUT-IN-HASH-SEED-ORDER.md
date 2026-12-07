---
status: historical
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261204-CONTENT-VALIDATOR-DEAD-TERRAIN-WARNINGS-COME-OUT-IN-HASH-SEED-ORDER
phase: done
date: 2026-12-04
tags: []
---

# TCK-20261204-CONTENT-VALIDATOR-DEAD-TERRAIN-WARNINGS-COME-OUT-IN-HASH-SEED-ORDER

## Title
The content validator's dead-terrain warnings (CAT-DEAD-001) come out in a run-dependent order, so a world resolve rewrites unchanged warnings

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P3

## Request Summary
Filed by rpg-planner per lead-planner-u24's ruling on #1045 (the caravan resolve v3, log d36c76bc). Re-resolving the 7 bandit_road worlds at PYTHONHASHSEED=0 swapped the order of the two existing CAT-DEAD-001 warnings ("Terrain 'grass'/'hill' is active but never consumed by any downstream component") in assembly_report.json and validation_report.json: 21 lines each way, with nothing added or removed. Lane B inspected src/content/validator.py:753/790: the warning is built while iterating self.graph.nodes, so the order follows the reference graph's insertion order, likely set- or hash-seed-dependent. Generated reports should be byte-stable for unchanged content.

## Scope
Find where the node order comes from, and make the warning order deterministic (e.g. sort by target) without changing the warning set. Then re-resolve to confirm two runs under different PYTHONHASHSEED values give identical reports, with a test.

## Out of Scope
Whether grass and hill should be consumed (the warning's content).

## Acceptance Criteria
1. Two resolves under different PYTHONHASHSEED values produce byte-identical validation and assembly reports.
2. A unit test pins the order.
3. Any resolved-report diff from this fix is order-only.

## Related Tickets
TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION.

## Related Docs
docs/engine/kernel.md (determinism).

## Related Stored Artifacts
None.

## Related Code Areas
src/content/validator.py

## Assumptions / Open Questions
The source of the order (set iteration vs. dict insertion from a set) is not traced yet.

## Durable state, lifecycle and clocks
None.

## Problem
A report's warning order depends on the run, not the content.

## Approach
The built-in terrains were added to the reference graph from a set literal, so the node order followed the hash seed. They are now added from `sorted(...)`. The set, and so the warning set, is unchanged. The 14 order-only resolved reports (assembly and validation, 7 worlds) are regenerated at PYTHONHASHSEED=0.

## Revert Path
Revert the PR: the one-line fix in src/content/reference_graph.py, its tests, and the 14 regenerated reports together. Reverting only the fix leaves the reports in the new order and a resolve rewrites them again; reverting only the reports leaves them stale against a resolve.

## Implementation Notes
Traced cause: src/content/reference_graph.py:243 (on bc84b796b, in `ContentReferenceGraph._build_graph`) iterated the set literal `{"grass", "floor", "hill", "sand"}` to add the built-in terrain nodes. A set of strings iterates in hash-seed order, so the nodes entered `self.nodes` in a run-dependent order. src/content/validator.py:753 (`_validate_dead_active_data`) walks `self.graph.nodes.items()` in insertion order and emits CAT-DEAD-001 per unused node, so the warnings followed the seed. It is the only set-literal loop in src/content (rpg-planner-ubuntu check). The fix is a module constant `_BUILT_IN_TERRAINS`, a tuple in sorted order (floor, grass, hill, sand), that `_build_graph` iterates; it replaces the set literal and adds no line to the function (which stays at its 97-line ceiling).

Limit: provenance_manifest.json is not byte-identical across runs, by design: it carries a wall-clock `created_at`. AC1 names only the validation and assembly reports, and those are byte-identical. The 7 provenance manifests were not committed (their only change on a re-resolve is `created_at`).

## Test Summary
- New tests in tests/unit/content/test_reference_graph.py: the built-in terrain nodes enter in sorted order; the node order is the same in a fresh interpreter at PYTHONHASHSEED 0, 1, 2 and 3. Without the fix 5 of them fail; with it the file has 9 passed.
- AC1 (compile-only, no ticks, one process at a time): before the fix, resolving the 7 bandit_road worlds at PYTHONHASHSEED 0 and 1 gave assembly_report.json and validation_report.json that differ in warning order (and provenance_manifest.json by `created_at`). After the fix the same resolves give byte-identical assembly_report.json, validation_report.json, world.resolved.yaml and compile_context.json in all 7 worlds.
- AC3: `git diff --stat HEAD -- data/worlds` before the report commit listed exactly 14 files (assembly_report.json and validation_report.json, 7 worlds), 132 insertions and 132 deletions. A check that sorts every list in each JSON before comparing found all 14 equal to HEAD's file and differing from it (14 of 14 order-only). world-compile for the 7 worlds with the fix: state_hash, canonical_state_hash and region_count unchanged in all 7.
- Scoped: tests/unit/content 375 passed; tests/integration/content 109 passed; tests/unit/worldbuilding 436 passed, 1 deselected; tests/integration/worldassembly 111 passed; tests/unit/worldassembly -m "not slow" 182 passed, 34 deselected; tests/tools/test_corpus_registry.py 12 passed. Owner dispatch #1045 7417082241 item 1, reviewed by rpg-planner-ubuntu.

## Files Changed
src/content/reference_graph.py; tests/unit/content/test_reference_graph.py; data/worlds/{crowded_frontier, frontier_extended, frontier_living_world, frontier_marches, generated_frontier_3_42, simq_scale_stress_seed42, urban_political}/resolved/{assembly_report.json, validation_report.json} (14 files, order-only).

## Completion Summary
The CAT-DEAD-001 warnings now come out in a fixed (sorted) order: two resolves at different PYTHONHASHSEED values give byte-identical validation and assembly reports. AC1 is met for those two reports; provenance_manifest.json is not byte-identical, by design, because it carries a wall-clock stamp. AC2 met (new tests). AC3 met: every resolved-report change is order-only and no world state hash moved. Out of scope and untouched: whether grass and hill should be consumed.

