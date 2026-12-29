---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-OWN-SIDE-AS-THE-ONLY-REASON-TO-FIGHT-IS-SCALED-BY-THE-HELP-VALUE
phase: done
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-OWN-SIDE-AS-THE-ONLY-REASON-TO-FIGHT-IS-SCALED-BY-THE-HELP-VALUE

## Title
The help value scales the wish to fight when the only reason is that the body struck one's own side

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R3

## Estimate
files 12; src 50-200; layers 2

## Request Summary
Split by rpg-planner's order from TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK (2026-12-26), which landed the values first. rpg-designer ruled on 2026-12-26 (AGENCY-07, read on d715f98ac, bids by hand, nothing run) that a help value also scales the wish to fight a seen body whose only offence is that it struck the holder's own side.

## Scope
The designer's rule:
- The engage motive is multiplied by the help value, both in the goal that picks the seen attacker and in the motive of the strike bid.
- Not when the other is also an enemy, prey, or has hit the holder: those reasons keep their full motive. Self-defence is untouched.
- Multiply once per number: a report's goal score already carries the value.
- It holds at every strength: 0 never stands for its side, even against a weaker attacker. Relation and permission stay as they are. No condition by kind or size.

rpg-planner's design-fit reply (FIT, against main 19770e06f) sets the conditions, held in agent-working/stored_artifacts/TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK/design_fit_reply.md:
1. One function in hostility.py (side_is_only_reason); faction verdict and predation are asked through the same calls relation() makes. It reads the reason only.
2. No double scaling: weight x life-stage factor sits behind one function in danger_reports, read by the report factor and both new places.
3. A wild pair is never a faction enemy. The bid keeps the danger share and the grudge. The PR says so, and that the change concerns every pair this reason exists for, those where either of the two is a wild creature (a wolf standing for its packmate against a person is scaled too).
4. The goal picks the seen body with the highest motive, ties by nearest; a motive of 0 is not offered. Row: scaled side attacker near, faction enemy farther, so the enemy is chosen; at help value 1.0 the nearest is.
5. Weight x stage factor (a child does not get the full weight).
6. 0 for a body with no archetype_id, no fallback. First show by reading that compiler, births and arrivals all give one; a path that does not goes to the planner. Test stubs get an archetype (no default in src); list them as changed stagings.
7. Scenes: wolf for its packmate at the real wolf value, the row says what happens; two kinds, a control, the final result. The Bible sentence on archetypes at 0 changes in the same PR.

## Out of Scope
- The tie rule for fights (held by the designer until help values are on main and one tie fight has the attacker hitting back).
- Changing any defend_weight value. Spawn paths (see Related Tickets).

## Acceptance Criteria
- [x] A help value of 0 does not stand for its side when stronger; the same body struck itself weighs as before. (A tie of strength belongs to the next ticket.)
- [x] An attacker that is also an enemy, prey, or has hit the holder is not scaled.
- [x] The design-fit conditions above hold.
- [x] The Bible sentence that archetypes at 0 fight a nearby attacker of their own side is corrected.

## Related Tickets
- TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK (the values; done)
- TCK-20261127-ARCHETYPE-AND-POPULATION-ARE-TYPED-IDENTITY-FIELDS (needed only for flagged-off spawn paths)
- TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE (needed only for flagged-off spawn paths)
- TCK-20261119-LAIR-SPAWNED-COPIES-LOSE-THE-PARENTS-CATALOG-FACTION (lair copies carry no archetype id)

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK/design_fit_reply.md
- agent-working/stored_artifacts/TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK/plan.md

## Related Code Areas
- src/engine/hostility.py, src/engine/danger_reports.py, src/ai/goals/scorers.py, src/engine/decision/decide.py

## Assumptions / Open Questions
- No longer blocked (rpg-planner, 2026-12-29). Placed bodies carry an archetype id since #1412 and newborns since #1396. What is left without one is behind flags that are off in every shipped profile: the world boss, the lair occupant, the territory copy, the calamity creature. Without an id the help value is 0; for the boss and the calamity creature that is also the planned value, and the other two stay with TCK-20261226-LIVE-SPAWN-PATHS-STAMP-AN-ARCHETYPE-ID, which must land before those flags are turned on.
- A child or an elder: the motive against a side-only attacker is the smaller of the engage motive and the fight wish times the help value times the answer factor of its life stage, so the rule only turns the wish down (a child has none).

## Durable state, lifecycle and clocks
None new: it reads the archetype's defend_weight.

## Problem
A seen attacker of one's own side is fought at the full engage motive whatever the body's help value, so a worker stands against a wild attacker as readily as a fighter.

## Approach
One reason (`side_is_only_reason`), one strength (`answer_weight`), one motive against a body, read by the goal and by the strike bid. Steps in plan.md.

## Revert Path
Revert the PR.

## Implementation Notes
- Before 2026-12-29: stopped on design-fit condition 6 in TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK.
- One reason (`hostility.side_is_only_reason`), one strength (`danger_reports.answer_weight`), one motive (`motive.engage_motive_against`), read by the goal (`most_wanted_worth_engaging`, formerly `nearest_worth_engaging`) and the strike bid. No import cycle.
- After review: the motive is the smaller of the two, so no body is keener on a side fight than on any other; `FightRecord.hurt_by` replaces the test written three times; `_engage_base` removed. Deviations are listed in plan.md.
- The wolf and packmate scene asserts that the wolf still strikes: at 0.5 the scaled motive is at least 20, the floor.
- No shipped pair is a faction enemy with a side reason (that needs one wild creature, and a wild pair has no faction verdict), so the unit row is a real faction enemy named by a report, fought at the full motive. The prey row is the compiled wolf and plant-eater.
- Test stagings changed because a body has no archetype: none.
- After check q1022 (planner): the reason asks `relation` instead of the faction verdict a second time and no longer reads the reports itself (two architecture tests were right to object). The bid row staged no danger, so it compared zeros; its wolf now closes in on a hurt holder. The scene of a defender whose attacker comes back had a spider standing for a spider, which this rule ends; the second defender there is now a guard.
- After check q1028 (planner): the reason asks only whether the body is prey. One of the two is always a wild creature, and a wild pair has no faction verdict, so asking for one could never answer yes; it also was a new site on the pinned list of faction verdicts, which may only shrink. The bid row had no way out, so no share of the danger: it now has open ground to flee over. The return scene's second pair is a spirit against a wolf (a lizardfolk against a slime, tried first, has no wild creature in it, so standing for one's side gives no reason there: q1039), not a guard against a slime: a town counts a beast within five tiles as a threat, so a guard's fight goal needs no report. That makes a townsman who saw a beast attack a neighbour less keen on it than one who saw nothing; it needs the beast to have been hit by him or to hunt him, is not new, and is left to TCK-20261229-THE-FIGHT-GOAL-PICKS-A-NEAR-BEAST-THAT-IS-NO-ENEMY.
- Declined: handing the worked-out motive on with the picked body (small cost); the faction question inside the reason (asked for by the design check, cannot be true for a wild pair today); a body of weight 0 still wakes for a fight it will not choose (no wrong choice).

## Test Summary
Full checks on the measuring host (unit, architecture and scene folders, mypy on the changed files):
- 871f4faa96 (q1022): 9,234 passed, 6 failed: the bid row's staging, the return scene's spider pair, the pinned list of faction verdict sites, the one-reader check of danger reports, a time-out in the live-repo row of the core RPG report (it passed in q1028), and `test_bravery_quartile_combat_rate_2x`, a listed known red of main.
- c96f3571e5 (q1028): 5,220 passed, 3 failed, all from the staging of two scenes and the same pinned list; repaired in c90b87af0d.
- c90b87af0d (q1039): 5,164 passed, 1 failed: the return scene's lizardfolk pair had no wild creature in it, so the scene had no reason to fight; mypy clean.
- 0bed95e0a1 (q1062): that file alone, 6 passed. The commit changes this one test file and this ticket.

## Files Changed
- `src/engine/hostility.py`, `src/engine/danger_reports.py`, `src/engine/decision/motive.py`, `src/engine/decision/decide.py`, `src/engine/decision/strike_candidates.py`, `src/core/fight.py`, `src/ai/goals/scorers.py`, `src/ai/goals/present_threat.py`
- `src/content/schema.py`, `src/content/danger_settings.py`, `data/content/perception/danger_settings.yaml`, `data/content/strategy/decision_settings.yaml` (descriptions and comments only)
- `registries/mechanisms.yaml`, `docs/mechanics/04_strategic_cognition.md`
- `tests/unit/engine/test_side_is_only_reason.py`, `tests/unit/engine/decision/test_strike_candidates.py`, `tests/unit/engine/decision/test_goal_layer.py`, `tests/mechanic_scenarios/test_a_body_stands_for_its_side_as_strongly_as_its_kind_helps.py`

## Completion Summary
A body stands up for its side as strongly as its kind helps. One function says whether that is the only reason, one gives the motive, and the goal and the choice to strike read the same number. Workers, merchants and spiders no longer attack a wild creature only because it attacked a neighbour; guards and wolves do. Divergence 2.327. Not covered: why a fight started is not recorded yet (TCK-20261228-A-FIGHT-RECORDS-WHY-IT-STARTED-AND-HOW-IT-ENDED).
