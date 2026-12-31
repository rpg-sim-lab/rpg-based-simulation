---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN
phase: done
date: 2026-12-25
tags: []
---

# TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN

## Title
A slowed body weighs flight as if it could still run

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P3

## Route
R2

## Estimate
files 6; src 1-50; layers 2

## Request Summary
Suggested by lead-planner-u24 on 2026-12-25 from the injured-state plan; checked by rpg-planner in the source of scored brain PR 2 (a3b7133ed; read, not run). The chance to get away starts at 1 and falls only with each hit already taken; it is 0 with no way out or when leaving gives a lethal free swing. A body's own pace is not in it. So once a badly hurt body is slower, it still weighs flight at full chance until the pursuer has hit it again.

## Scope
1. The chance to get away also reads the body's own pace (what its body states give, the same reading movement uses), against the ordinary pace of the foe or, where the body can see that the foe is slowed, against that.
2. How much a slower pace takes off the chance is a number in data. No rule names a state or a kind.
3. rpg-designer rules before code: what a foe's visible state tells, and that a small eater which cannot win still runs.

(Moved to TCK-20261230-A-BODY-WITH-A-FREE-STEP-BESIDE-IT-IS-NOT-CORNERED.) Also (rpg-designer, 2026-12-25): a body closed in by its own friends, who would step aside, counts as walled in after scored brain PR 2 and fights. "Can I get away" should count a friend that yields as an open side, and the daily run should count how often this happens.

(Moved to TCK-20261230-A-BODY-WITH-A-FREE-STEP-BESIDE-IT-IS-NOT-CORNERED.) Also (rpg-designer, 2026-12-25): a body with its back to the edge of the world counts as cornered although the tiles beside it are free, because the flight point is looked for only straight away from the foe (executed: a four by four test world, a timid body on the last row struck its foe). One question for map edge, wall, water and friends: is there a free step that brings the body farther from the foe, or at least not nearer with open ground behind it? Until then this is a disclosed limit of scored brain PR 2.

Decided (rpg-designer, 2026-12-29, after the owner removed the free blow, #1093 8178325408): first version. Compare the body's pace now (wounds, load, breath) with the pace of the one after it; if that one is not slower, expect one normal blow for every filled bar (about 11 ticks) on the way, against the health left. The chance to get away must not be always 1. Built on the walking clock's own pace, right behind it.

## Out of Scope
- The injured state itself: TCK-20261225-A-BADLY-HURT-BODY-MOVES-SLOWER-UNTIL-IT-HEALS.
- Judging another body's strength (cognition C5b).

## Acceptance Criteria
- [x] Real kernel, two kinds: an injured body with a foe it can match turns to fight sooner than the same body unhurt; control with the pace effect off.
- [x] An injured body that cannot win still flees.
- Moved to TCK-20261228-A-BODY-JUDGES-A-FIGHT-WITH-THE-SKILL-IT-WOULD-USE: a healthy body facing an injured foe.
- Moved to TCK-20261230-A-BODY-WITH-A-FREE-STEP-BESIDE-IT-IS-NOT-CORNERED: the last row of the world, the true corner, a wall, water and a friend that yields.

## Related Tickets
- TCK-20261225-A-BADLY-HURT-BODY-MOVES-SLOWER-UNTIL-IT-HEALS (first)
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA (the bids)

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN/

## Related Code Areas
- The answer bids in the decision core and the function that fills their inputs.

## Assumptions / Open Questions
Until this is built, the injured-state PR names it as a known gap.

## Durable state, lifecycle and clocks
None: a reading at decision time.

## Problem

## Approach

## Revert Path

## Implementation Notes
Run 1 (plan steps 1 to 3): the two pace readings, `attack_interval`, the flight arithmetic with `flight_way_tiles` and `flight_blow_share`, and `engine/decision/flight_loss.py`. Signature differences from the plan are in plan.md ("As built in run 1"). The count `hits_since_fleeing` has no reader now; it stays saved. Unit tests that stated the count rule are rewritten. A healthy body facing an injured foe of its kind weighs flight as against an unhurt one (design change 3). Still to do: existing scenes, the new scene, the law text and the divergence entry.

Run 2 (plan step 4): restaged; the claims stay, but the human arm of the between-regions scene is easier than before: it used to get away from an equally fast goblin, now the foe is slower. The rule changed on purpose there (such a body strikes), and the region-edge human arm still flees an equally fast goblin. Where a flight is claimed and the foe was as fast or faster, the foe got a slower kind (unit rows: troll; region-edge wolf arm: slime; between-regions scene: slime under a full load, and the human there is timid). The placed-body scene uses bravery 0.4. Two unit rows added that state the new answer against a foe that is not slower: the badly hurt body strikes.

Run 3 (plan step 5): the scene `test_a_slowed_body_turns_to_fight_sooner.py`, the law text (Bible 04 "One comparison"), an engineering note under AGENCY-07's "fight back" amendment (the owner-approved wording is untouched), `docs/core/state.md` and divergence 2.347. Two stagings differ from test_plan.md, claims unchanged: attack is 10, not 30, because at 30 a body that knows nothing of the foe's kind reads an equal as one band stronger (the felt blow of 30 is staged as written); the two-bands-stronger row stages the foe as believed highly dangerous. No parity row names the replaced value.

## Test Summary
- q1224 (07367f6ee0): 766 passed, 3 expected failures. q1236: the new scene, 6 passed.
- q1238 (948579279d; all scenes, strategic and observability integration, the engine, tactical, movement, combat, core, ai, tools and static units): 8,636 passed, 2 failed. One is a slow test that is red on main (its own ticket). In the other, an old scene, a raider with 2 of 70 health fled from a guard as fast as itself; by the new rule it strikes. The guard now has slow legs there.
- q1250 (dcc48497ca, that scene after the repair): 5 passed, no type error.
- Code health, import contracts and the static registry scans: clean.

## Files Changed
- data/content/strategy/decision_settings.yaml
- docs/core/state.md
- docs/guidelines/intentional_divergences.md
- docs/mechanics/04_strategic_cognition.md
- docs/world_rules/knowledge-agency/agency-decision.md
- registries/mechanisms.yaml
- src/content/schema.py
- src/core/decision_bids.py
- src/engine/decision/decide.py
- src/engine/decision/flight_loss.py
- src/engine/engagement_hold.py
- src/engine/walking_clock.py
- tests/integration/observability/test_a_dead_body_is_not_a_perceived_threat_through_the_real_kernel.py
- tests/mechanic_scenarios/test_a_body_at_its_region_edge_flees_past_it.py
- tests/mechanic_scenarios/test_a_hurt_body_between_regions_flees_the_threat.py
- tests/mechanic_scenarios/test_a_placed_body_is_as_cautious_as_its_profile.py
- tests/mechanic_scenarios/test_a_slowed_body_turns_to_fight_sooner.py
- tests/unit/content/test_decision_settings.py
- tests/unit/core/test_decision_bids.py
- tests/unit/engine/decision/test_flight_loss.py
- tests/unit/engine/decision/test_two_enemies.py
- tests/unit/engine/test_engagement_hold.py
- tests/unit/engine/test_reflex_trace_sites.py
- tests/unit/engine/test_walking_clock.py
- tests/unit/tactical/test_low_hp_retreat_gate.py
- tests/unit/tactical/test_no_strike_on_sight_and_the_lethal_blow.py
- tests/unit/tactical/test_starving_hit_left_behind.py

## Completion Summary
The chance to get away is now the health left against the blows expected on the way out, from the body's own pace and the ordinary pace of the enemy's kind. A hurt, slowed body turns on an equal enemy sooner; near death it strikes one that is as fast, and still runs from a slower one. The numbers are in data. Law: Bible chapter 04 and divergence 2.347.
