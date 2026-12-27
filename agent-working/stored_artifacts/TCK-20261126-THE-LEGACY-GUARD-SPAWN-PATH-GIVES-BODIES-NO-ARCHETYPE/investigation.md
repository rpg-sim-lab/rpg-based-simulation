---
status: historical
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE
artifact_type: investigation
tags: [lifecycle]
---

# Investigation — TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE

Reading only, origin/main 19770e06f; nothing run.

- 35 entries in the committed `data/worlds/*/resolved/world.resolved.yaml` have no `archetype_id`: 30 heroes, 15 merchants, 6 bandit scouts in bodies.
- Two build paths take them: the classic compile (`WorldCompiler.compile`) and `WorldEntitySpawner._spawn_legacy_guard` (campaigns, `CatalogScenarioStateBuilder`).
- Naming an archetype on a `PopulationSpec` today changes more than the label: see the reader table and the flag section in plan.md.
- Not checked: the live `spawn_*`, boss and calamity sites beyond the draft's list; which worlds the ruling's "5 worlds" are.
