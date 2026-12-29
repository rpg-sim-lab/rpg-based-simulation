---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-THE-FIGHT-GOAL-PICKS-A-NEAR-BEAST-THAT-IS-NO-ENEMY
artifact_type: plan
---

# Plan

One question changes: which living, perceived bodies the fight goal may weigh. Nothing is stored, no new setting, no new reason.

1. The fight goal's candidate list (`_bodies_it_may_fight` in the goal scorers) asks the relation for every pair instead of the catalogue: `perceived_hostile(entity, other, state=state)`, which is a faction hostile between peoples (with the pair's real distance and engagement, as today), prey, or a known attacker of the body's side it can stand against. The direct catalogue call (`are_entities_hostile` with its context) leaves this function, and the now unused imports with it.
2. For a pair with a wild creature two reasons come beside it, because the attack law already permits a blow for them and they are facts about this body:
   - either hit the other lately (`recently_fought`);
   - the beast hunts this body: `relation(other, entity, state=state) is Relation.PREDATION`.
   Put this in ONE small function next to `perceived_hostile` in the hostility module, with a name that says "a reason to fight", and let the goal call only that. Between two peoples these two are not added: nothing changes there.
   - Do not use `attack_allowed` for this: it also permits a blow when the OTHER has a reason against this body, which is no reason for this body.
3. Strength, worth and motive stay where they are (`most_wanted_worth_engaging`, `engage_motive_against`).
4. A running fight goal: read how a held goal on a body is asked again (`still_worth_engaging`, `entity_target_outcome`, the held-pursuit re-decision). If a goal on a beast can outlive its last reason (report gone, last hit old, beast not hunting), write in the ticket what happens; change it only if one line at the place that already re-asks the question settles it, otherwise list it as a limit.
5. The pinned list of faction-verdict sites: remove or lower this function's rows in the same change; never raise a count or add a row for the goal scorers. If the new function in the hostility module makes the scan ask for a row there, say so in the ticket and in the report: the planner decides.
6. Words: Bible chapter 04, "Whom a body goes to fight, and what it only watches": a wild creature near a body is no reason; the four reasons. A divergence entry 2.341 (Intentional Gameplay Change; correct nothing in 2.293 and 2.327, cite them). `registries/mechanisms.yaml` only if a summary there is now untrue.

Out: the noticing of dangers (keep away, saliency, flight), help values, fights between peoples, guarding a place.

Not a trigger for the design-fit review: no durable record, no shared mechanism, no seam between domains.

## Found in the build (open, for rpg-planner)

- A slime has `diet: []` (body model `amorphous_body`), so `is_wild_creature` is False for it: the relation, the tactical layer and the attack law still read the faction verdict, and the goal still picks a near slime. The test plan's scene with a slime cannot hold without changing what counts as a wild creature, which moves tactics and the attack law too (out of this ticket's scope). The scene uses a fed wolf instead.
- Point 5: the new function asks the scan for two rows in `hostility.py`; none was added.

**Correction (2026-12-29, after the fresh review):** steps 1 and 5 changed. Between peoples the goal keeps the catalogue verdict as it was; only a pair with a wild creature asks the new reason test. The pinned list therefore keeps its length.
