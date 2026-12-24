---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261223-A-CATALOG-REFUSED-AT-WARMUP-STOPS-THE-KERNEL-INSTEAD-OF-A-WARNING
artifact_type: investigation
tags: []
---

# Investigation

- The shipped content already passes `CatalogRepository.load_all(strict=True)`, so the refusal needs no new loader.
- Tests that relied on the swallowed error: 2, both pins of the old behaviour in test_kernel_with_a_refused_catalog.py (count method: the ticket, Assumptions).
- The warmup set the faction service first and ran the checks second, so a refusal left two catalogs in one process.

## Measurements
200 ticks, seed 42, observability off, main a8d691181 against this branch, equal packages.

| run | main | branch |
|---|---|---|
| frontier_marches, shipped content | last hash 8a7f8966a672 | equal on every tick |
| hand-built shop scene, shipped content | last hash 3129246a156a | equal on every tick |
| hand-built shop scene, items.yaml unreadable | runs all 200 ticks with 19 items from the item code | no kernel; the error names world/items.yaml |

After only importing the registries with items.yaml unreadable, main holds 19 items and the branch none.
