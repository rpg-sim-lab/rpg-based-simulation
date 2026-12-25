---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261225-A-WORLD-THAT-NAMES-AN-ITEM-IN-NO-CATALOG-LOADS-WITHOUT-A-WORD
artifact_type: test_plan
tags: []
---

# Test plan

| Criterion | Proof |
|---|---|
| An unknown yield is refused, naming world, resource and id | `test_a_profile_yield_in_no_item_catalog_is_refused`, `test_a_resource_type_fallback_that_is_no_item_is_refused` |
| Every shipped world still loads | `test_every_corpus_node_yields_a_registered_item` (compiles each world under `data/worlds`) |

Scope: `tests/unit/worldbuilding`, `tests/unit/worldassembly` (not slow, then slow) and the other test files that declare resources. The rest is left to CI.
