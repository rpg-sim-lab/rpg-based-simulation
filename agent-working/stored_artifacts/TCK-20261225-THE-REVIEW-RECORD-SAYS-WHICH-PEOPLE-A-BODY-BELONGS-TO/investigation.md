---
status: historical
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261225-THE-REVIEW-RECORD-SAYS-WHICH-PEOPLE-A-BODY-BELONGS-TO
artifact_type: investigation
date: 2026-12-25
tags: [observability, live-map]
---

# Investigation

- A body's content faction is `identity.properties["faction_id"]`: an untyped property, outside the canonical form and the state hash, written only when a body is created (spawner, archetype factory, newborns).
- The typed `identity.faction` is the legacy enum. Only the party rules change it, and that leaves `faction_id` as it was. So no code changes a body's content faction today.
- The archetype is also only an untyped property, so it is left out.
- The record held kind and occupation only, so two peoples of one kind looked the same.
- The identity resolver is not used: its fallbacks would show a legacy guess as fact.
