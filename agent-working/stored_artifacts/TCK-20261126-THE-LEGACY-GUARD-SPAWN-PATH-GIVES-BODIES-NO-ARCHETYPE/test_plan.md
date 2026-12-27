---
status: historical
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE
artifact_type: test_plan
tags: [lifecycle]
---

# Test Plan — TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE

Per step detail is in plan.md (steps 2-5, PR 2, PR 3). Nothing has been run.

- Unit: label-only (or override) resolution equals the archetype-less body except the id; mismatched or unknown archetype refused.
- Both build paths: before/after body diff for every shipped world.
- Integration: resolved snapshot freshness; reachability baseline (removals only).
- Mechanic scenario with control: a hero answers, a merchant does not; the newborn scenario still passes.
- PR 2: lair, boss and territory spawns carry an id. PR 3: refusal names the kind.
- Spies and worlds runs need a host slot.
