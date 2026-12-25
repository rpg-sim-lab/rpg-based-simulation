---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261115-M1-A-TEST-KIND-DECLARED-ONLY-IN-CONTENT-PERCEIVES-EATS-AND-FIGHTS
artifact_type: investigation
tags: [testing]
---

# Investigation: the content-alone probe

- A test can declare a kind without src/ changes: the warmup reads `ContentPathConfig().content_root`, so a temporary copy of `data/content` with appended records is what the kernel loads (the pattern of `tests/integration/content/test_kernel_with_a_refused_catalog.py`).
- A body is built as a compiled world builds it: `EntityArchetypeResolver`, `resolved_archetype_to_contract`, `ArchetypeEntityFactory.build_entity` (`src/worldassembly/entity_spawner.py`).
- Typed records available: `PerceptionResult` from the installed gate; hunger and carried items; the struck body's `combat.last_attacker_id` and the attacker's `FightRecord`. A meal from carried food has no event record.
