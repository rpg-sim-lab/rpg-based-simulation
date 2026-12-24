---
status: historical
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261224-RESPAWNED-BODIES-AND-BOSSES-ARE-MADE-WITHOUT-A-PERSONALITY
artifact_type: investigation
tags: [world, combat]
---

# TCK-20261224-RESPAWNED-BODIES-AND-BOSSES-ARE-MADE-WITHOUT-A-PERSONALITY: investigation

Written at close (2026-12-24), after the code. It records what was done and found; it was not a plan reviewed before the work.

- `EntityGenerator` builders and the campaign runner's lab heroes built bodies with no personality, so bravery read 0.0. Found by reading while planning the level-up ticket.
- The camp-respawn scenario then failed twice (q409, q412). A one-tick probe (q414) showed the parent's `territory_maturity` at 0.0 where 99.999 was staged: `EntityState.to_readonly()` rebuilt the identity component without it, and the kernel keeps the view as its own bodies.
- An independent review found the same defect for the inventory's `max_weight`.
- `status_effects` are emptied by the same view; filed as its own ticket, not fixed here.
