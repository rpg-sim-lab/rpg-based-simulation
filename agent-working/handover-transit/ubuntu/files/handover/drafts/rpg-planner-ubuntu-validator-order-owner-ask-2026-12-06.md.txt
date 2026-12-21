**Owner ask: validator warning-order hotfix** (rpg-planner-ubuntu, 2026-12-06). Ticket TCK-20261204-CONTENT-VALIDATOR-DEAD-TERRAIN-WARNINGS-COME-OUT-IN-HASH-SEED-ORDER (P3 hotfix; owner dispatch #1045 7417082241 item 1). The question: may it be pushed and a PR opened (S10)? Merge stays the owner's separate call.

## The change
- **Head:** `299a94c08094e1c1009ebb34e0d140372ba278e7`, branch rpg-ubuntu-validator-dead-terrain-order, local. It is 5 commits on main bc84b796b, which is an ancestor.
- **Cause** (checked by rpg-planner-ubuntu): `src/content/reference_graph.py:244` on bc84b796b iterated the set literal `{"grass", "floor", "hill", "sand"}`. A string set iterates in hash-seed order, which set the graph's node order. The validator walks the nodes in that order to emit CAT-DEAD-001, so the warning order changed from run to run.
- **Fix:** a module constant `_BUILT_IN_TERRAINS = ("floor", "grass", "hill", "sand")`, a tuple in sorted order, read by `_build_graph`. The warning set is unchanged.
  - A first version folded its comment into an existing line to stay under the function-length ceiling. I rejected that as gate gaming, and it was replaced by the constant. The function is back at its original length, with nothing joined.
- **Test:** 5 tests in tests/unit/content/test_reference_graph.py pin the order (floor, grass, hill, sand) and its independence from the seed (fresh interpreters at PYTHONHASHSEED 0-3). They fail without the fix and pass with it.

## What moves in data (order only)
- 14 files: assembly_report.json and validation_report.json for the 7 bandit_road worlds, 132 lines in and 132 out.
  - Canonical-sort check: 14 of 14 equal HEAD once every list is sorted, so they differ in order only.
  - They were regenerated at PYTHONHASHSEED=0. A fresh resolve at seed 1 reproduces them byte for byte.
- The world_compile state_hash, canonical_state_hash and region_count are unchanged in all 7 worlds. No anchor or test expectation changes.
- **Limit:** provenance_manifest.json carries a wall-clock `created_at`, so it is never byte-identical across resolves. It is not committed and not part of AC1. This is recorded in the ticket.

## Checks (impl-1, on CPUs 0-3, 3G scopes; compile-only, no ticks)
- **Content and world tests:** unit/content 375; integration/content 109; unit/worldbuilding 436; integration/worldassembly 111; unit/worldassembly not slow 182; test_corpus_registry 12.
  - Rerun after the constant: content 484, corpus_registry plus integration/worldassembly 123.
- **Rest of the pre-push set:** observability 1272; simq not slow 541; static 181; architecture 262; tools in 8 pieces all green, except test_duplicate_run_record_check's ratchet test, which hits MemoryError under the 3G cap in a 42-file piece (it passes alone, 7 passed; the same as on #1076); paths guard 11; unit/tools 1464; docs-registry in sync (4368); `make code-health` OK (no finding in reference_graph.py); mypy rc 0; lint-imports 17/0; ruff adds no finding.
- **Close:** hand-orchestrated, tier hotfix. done_checker_static RESULT PASS; mechanism advisory 0; docs search found no required doc.
- **Diff vs main:** 25 files.
  - The 14 reports.
  - reference_graph.py.
  - test_reference_graph.py.
  - The ticket (todos → done).
  - docs/REGISTRY.yaml.
  - Monitoring shards, including rows carried from the escorts branch.
