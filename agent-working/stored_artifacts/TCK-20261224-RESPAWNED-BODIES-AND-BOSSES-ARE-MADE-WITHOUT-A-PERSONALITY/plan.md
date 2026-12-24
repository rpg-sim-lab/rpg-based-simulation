---
status: historical
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261224-RESPAWNED-BODIES-AND-BOSSES-ARE-MADE-WITHOUT-A-PERSONALITY
artifact_type: plan
tags: [world, combat]
---

# TCK-20261224-RESPAWNED-BODIES-AND-BOSSES-ARE-MADE-WITHOUT-A-PERSONALITY: plan

Written at close (2026-12-24), after the code. It records what was done and found; it was not a plan reviewed before the work.

1. Draw each spawned body's personality from (world seed, id, faction id), as the archetype factory does, and take the action style from it.
2. Keep `territory_maturity` and `max_weight` in the read-only view.
3. Guard every init field of each rebuilt component, so a later dropped field fails a test.
4. No new field and no saved-format change. Revert by reverting the PR.
