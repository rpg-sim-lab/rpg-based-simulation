---
status: historical
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261225-A-FACTION-WHOSE-LAST-MEMBER-DIES-IS-REPORTED-EXTINCT
artifact_type: investigation
date: 2026-12-25
tags: [observability, faction]
---

# Investigation

Read on main ba74d3e42 and 1937b1fd5. The ticket's three causes hold: nothing in `src/` fills `update.entities_remove`; `identity.faction` is the old number while bodies carry the catalog id in `properties["faction_id"]`; the check ran only on ticks with faction updates. The rollback path also read `entity.hp`, which does not exist.

A fourth: a body can die in apply with no entity update (hunger accrual), so a rule that reads the update still misses deaths. The rule has to read the state before and after.

Nothing in `src/` writes `faction_id` after a body is created. `wild_fauna` is not in `state.factions`, so candidates have to come from the bodies.

An ordinary death has its own event, `body_died`. `demographic_mortality` fires only for a living body in `entities_remove`, so it does not fire in a live run; nothing to add here.
