---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261209-TOWN-RETURN-SCORES-BODIES-THAT-HAVE-NO-USE-FOR-A-TOWN
artifact_type: plan
date: 2026-12-25
tags: [strategy]
---

# Plan

1. serves.py: one helper `held_against(state, body, position) -> bool` (the region holder at `position` is hostile to the body; no holder is not). `serves()` becomes `keeps_coin(body) and not held_against(state, body, building.position)`. No second copy.
2. Guild visit: `nearest_serving(state, entity, state.buildings.values(), "town_hall")` replaces `nearest_building`. No serving hall: utility 0. So a coin keeper passes a hostile hall and takes a farther serving one.
3. TOWN_RETURN: utility 0 unless (`keeps_coin(body)` or the body's `home_position` is in a settlement region) and not `held_against(state, body, state.town_center)`. The settlement test is a small function in src/ai/goals (reads `is_settlement`), so serves.py imports nothing new.
4. After #1353 lands: merge main; the no-town return (`town_center is None`) comes first, then this gate.
5. Bible 04, intentional_divergences (one entry), parity ledger and mechanisms.yaml are checked: divergence line and Bible 04 paragraph in the PR; ledger per milestone.

Unchanged: need scores (hunger, sleep, recover, eat), join, flags, TOWN_RETURN's arithmetic.

Limits, stated in the PR: the holder is known only by the old faction bucket; an unowned place serves any coin keeper; the hall and the town centre are still read from the true map (TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES).

Existing tests that score TOWN_RETURN for a hand-built body (tests/unit/strategic) may need the property on the body; I name each changed row to rpg-planner.

Watch: idle wild bodies, goblins and orcs do not walk to human towns; townspeople still visit the hall. Wrong if: guild visits by townspeople stop.
