---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261229-THE-FIGHT-GOAL-PICKS-A-NEAR-BEAST-THAT-IS-NO-ENEMY
phase: done
date: 2026-12-29
tags: []
---

# TCK-20261229-THE-FIGHT-GOAL-PICKS-A-NEAR-BEAST-THAT-IS-NO-ENEMY

## Title
The fight goal picks a near beast that is no enemy

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 4; src small; layers 1

## Request Summary
The fight goal offers a wild creature within five tiles because the catalogue calls it a contextual threat to the body's people. The tactical layer and the attack law never use a faction verdict for a wild creature (decision 47). So a townsman may hold a goal to fight a beast he has no reason against, and strikes it once anything makes the blow legal: the beast was hit by him lately, holds a report of his blow, or hunts him.

## Scope
- The goal offers a wild creature only for a reason the relation gives (prey, attacker of the body's side, a recent hit), like the tactical layer does.
- Decided (rpg-designer, 2026-12-29): a wild creature that is near and has done nothing is no reason to fight, the same rule for every kind. The reasons are the ones the relation already gives: prey, attacker of the body's side seen or reported, a recent hit, a beast that hunts the body. Nothing new is added.
- Only the fight goal changes. Noticing the danger, keeping away, fleeing and warning stay, and a hunter may still go for the beast as prey.
- Left for own land, no ticket yet: "a dangerous beast close to what I guard" as the reason of a body that guards a place, for every kind, a wolf's den included. It does not belong to the default enemies per kind.

## Out of Scope
Fights between peoples; the noticing of dangers (keep-away, saliency); help values.

## Acceptance Criteria
- [x] 1. Real-kernel scene, at least two kinds of townsman and a slime (a fed wolf in its place, see the notes): with no report and no hit, no fight goal and no blow; with a report, the fight.
- [x] 2. A body that saw the beast attack a neighbour is never less willing to fight it than one that saw nothing.
- [x] 3. The pinned faction-verdict list loses a row or a count, or the ticket says why not.

## Related Tickets
TCK-20261226-OWN-SIDE-AS-THE-ONLY-REASON-TO-FIGHT-IS-SCALED-BY-THE-HELP-VALUE; TCK-20261222-GOAL-SCORING-COUNTS-A-CONTEXTUAL-ENEMY-AS-HOSTILE-BEFORE-ANY-FIGHT

## Related Docs
docs/mechanics/04_strategic_cognition.md ("Whom a body goes to fight"); divergences 2.293 and 2.327

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261229-THE-FIGHT-GOAL-PICKS-A-NEAR-BEAST-THAT-IS-NO-ENEMY/ (investigation.md, plan.md, test_plan.md)

## Related Code Areas
The combat-engage scorer; the relation and the attack law.

## Assumptions / Open Questions
Seen in check q1028: in the scene of an attacker that comes back, a guard with no report left still struck the slime again, first at tick 357. The path was then read from the code (inspected, not traced). Whether a town should face a beast that only comes near is a design question for rpg-designer.

## Durable state, lifecycle and clocks
None new expected.

## Problem
A villager with a low help value who saw a wolf bite a neighbour is less keen to fight it than one who saw nothing, because the first has a weighed reason and the second an unweighed one.

## Approach
Settle the design question, then let the goal ask the relation for wild creatures.

## Revert Path
Revert the PR.

## Implementation Notes
- New `has_reason_to_fight_wild` in `src/engine/hostility.py`: for a pair with a wild creature on either side, `perceived_hostile`, a hit either way lately, or the other appraising the body as prey (`appraise`). `_bodies_it_may_fight` asks it for such a pair and keeps the catalogue verdict, unchanged, between peoples.
- AC1's slime (rpg-planner, 2026-12-29): a slime has `diet: []`, so the code does not call it a wild creature and the faction verdict still holds for it in the goal, the tactical layer and the attack law. No archetype places a slime, and a spirit's side is not a wild one, so no body in a world is left out; the scene uses a fed wolf. Whoever gives the slime an archetype decides what it eats.
- Pinned faction-verdict list (AC3): it keeps its length. The goal's catalogue row stays because fights between peoples must not change, and it is now never asked with a wild creature; its `relation` row became the wild test's row in `hostility.py`.
- First version sent every pair through `relation`, which also reads the two species and the senses: some peoples would have started fights they did not start before (the fresh review found it). Whether that goal should read species like the attack law does is a question of its own.
- What the change does in a world: a blow the law refuses gave no goal before either, so it shows only where the beast alone has a reason, as when it knows the body struck its packmate. The scene stages that.
- "It hunts the body" is read as the attack law reads it, from the beast's own appraisal (its hunger included). A reading by its steps alone would give a goal whose blow the law refuses. Limit, shared with the law.
- Held goal (plan 4): a fight goal already held on a beast is re-asked only for perception, death and keeping away, so it can outlive its last reason (report gone, last hit old, beast not hunting). The goal scorer no longer offers that beast, and a blow without a reason on either side is refused by the attack law. Adding the reason test to the engagement end would also change fights between peoples, so it is a limit, not a change.

- **Prey taken out again (rpg-designer, 2026-12-29, corrects the list above).** An existing scene went red online: a hungry wolf that was eating its kill got a fight goal against an unhurt townsman 8 tiles away, left the meat and bit him; he hit back once. Hunger already finds, chases and strikes prey, so the reason counted twice, and at any distance the wolf saw. The fight goal's reasons with a wild creature are: it attacked the body's side, a hit either way lately, it hunts the body. Two scenes added: the feeding wolf stays, and a hunter whose prey strikes back does not stand still between the two goals.

## Test Summary
- Host job q1122 on f4acfe891f, main merged in: 4,334 passed, 3 skipped, 0 failed (units of engine and goals, architecture, the new scene and the three scenes on own-side fights); no new type error. The online checks run the full lanes on the pull request.
- Written before that run: ruff reports only findings of kinds the ratchet already holds; the code health check (0 new, 0 worse) and the import contracts (17 kept) passed.
- New: `tests/unit/engine/test_has_reason_to_fight.py` (reason rows and AC2), `tests/mechanic_scenarios/test_a_near_beast_that_did_nothing_starts_no_fight.py` (human and dwarf, fed wolf, rule-off arm).
- Read before the run: existing tests that stage a fight goal with a wild creature. No restaging was made. Expected to hold: `test_side_is_only_reason.py` (report or hit), the own-side, tie and help-value scenes (report or hit), `test_a_finished_goal_is_followed_in_the_same_pass.py` (the watched-wolf row; one new appraisal read). Uncertain: `test_a_newborn_answers_for_its_own.py` (a body weaker than the reported attacker now gets the reported answer only, never the seen wolf). Other scenes that relied on a town body choosing a near wolf or spider would show in the queued run.

## Files Changed
- `src/engine/hostility.py`, `src/ai/goals/scorers.py`
- `tests/unit/engine/test_has_reason_to_fight.py`, `tests/mechanic_scenarios/test_a_near_beast_that_did_nothing_starts_no_fight.py`, `tests/architecture/faction_verdict_sites.yaml`
- `docs/mechanics/04_strategic_cognition.md`, `docs/guidelines/intentional_divergences.md` (2.341)

## Completion Summary
A beast that is only near gives nobody a goal to fight. The goal now asks for a reason: an attacker of the body's side, a recent hit, or a beast that hunts the body. Prey stays hunger's business. Fights between peoples are as before.
