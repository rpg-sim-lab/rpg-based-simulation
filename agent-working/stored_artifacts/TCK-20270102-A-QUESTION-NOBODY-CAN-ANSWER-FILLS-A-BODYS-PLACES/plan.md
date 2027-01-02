---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20270102-A-QUESTION-NOBODY-CAN-ANSWER-FILLS-A-BODYS-PLACES
artifact_type: plan
date: 2027-01-02
tags: [cognition]
---

# Plan

One worker run, one commit for code and tests. From main.

1. **One question, one place** (pure, beside the detector): `people_to_ask(entity, state)`: the ids, sorted, of bodies this body holds a creature card of (`src/core/creature_cards.py`), not itself, that are registered in `information_providers`, alive and active. It walks the body's own cards, not the registry.
2. **Start** (`InformationNeedDetector`): returns nothing when there is nobody to ask; skips a question that has a live asking project of this body (by the target of its ASK_INFORMATION objective) or one that ended less than the quiet spell ago (`ended_tick`; reuse `BLOCKER_QUIET_SPELL_TICKS`, the same idea: do not try again at once). `SEEKING_THRESHOLD` stays as it is.
3. **Pay** (`paid_information.py`): the informant is the first of `people_to_ask`, not the smallest id in the world. A contract that is not accepted ends the project ABANDONED / REFUSED instead of trying every tick. What it does on an answer stays. Lack of coin must also have an end: if the payment fails later in the resolver, the time limit ends it.
4. **End** (the expiry pass of the strategic decision, beside `suspension_expiry_update`, the one place that ends records on a clock): a live asking project ends ABANDONED / PLACE_GONE-like "nobody to ask", or ABANDONED / TIME_SPENT after `SUSPENSION_TTL_TICKS` from `created_tick`. For "nobody to ask" take an existing `ProjectEnd` only if its meaning fits, else one new value with its line in the docstring. This also ends the stuck ones of an old save. `expire_suspended` is called by others with no state: keep its signature, add the new rule next to it.
5. **Remove** `seeking_project_id`: field, canonical dict, readers, `REMOVED_FIELDS` row. Only bodies with an open question change their hash by that.
6. **Name, not repair:** other project kinds that are started and have no way to end in today's worlds (first suspect: the EXPLORATION project of `src/systems/world_systems/events.py`). Table in the ticket: kind, who starts it, what ends it, can it fill a place for good.

Design-fit: no durable record, shared mechanism or seam is added; one field goes.
