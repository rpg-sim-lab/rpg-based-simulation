---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE
phase: open
date: 2026-12-22
tags: []
---

# TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE

## Title
A step toward a need reads no danger on its route: passing a known danger costs more, and the subject may still go

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P1

## Route
R3

## Estimate
files 6-10; src 100-250; layers 2

## Request Summary
Split from TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT (its invariant A7). Designer ruling 2026-12-22: LAW P stands (a need yields only to an ACTING hostile), so A7 is a route rule: passing a known danger costs more; the subject may still go. No per-case condition (owner #1093 7651336050).

## Problem
`tactical_objective.py` walks toward a need and no code weighs a hostile next to the route (inspected, a166462ad). Two strict xfails show it: the starving worker whose FORAGE route runs onto a held raider's tile, and the gold-0 merchant whose forage steps pass a still predator at Chebyshev 1.

## Approach
A danger cost in the need step's route or destination weighing, values in data files. Shared mechanism: design-fit review on plan.md before code (#1093 7800006115); name other consumers (town return, flight destination).

## Scope
1. The cost term and its data values.
2. (2026-12-23, rpg-planner) The cost covers a walk toward any goal, not only a need. Third case: `test_a1_a_still_predator_outside_threat_range_gives_no_flight[goblin-43]`, a strict xfail citing this ticket. A goblin's walk to stabilise its camp passes a still wolf: distance 6 at tick 19, 2 at tick 25, no reaction before its decision at tick 29 (measured, host job q331).

2026-12-25: the third case above no longer exists. Its walk was the region stabilization goal, which TCK-20261225-THE-REGION-STABILIZATION-GOAL-WALKS-BODIES-INTO-THE-DANGER-AND-CHANGES-NOTHING retires; the row now passes and its strict marker is removed. The rule in point 2 (a walk toward any goal weighs a known danger) stands; this case no longer exercises it.
3. Flip the remaining xfails (the third case is gone, see point 2), tests otherwise unchanged; first confirm each fails for the stated reason.
4. Ch04 and AGENCY-07 evidence lines, a Bug Fix divergence, parity.

## Out of Scope
- Changing LAW P (STRAT-297) or `present_threat_terms`.
- Fight-back; kind-specific logic.

## Acceptance Criteria
1. (2027-01-02, rpg-designer) The two remaining xfails are starving bodies, which still go, and there is no way round yet: they stay expected failures, unchanged, and the PR names them.
2. A subject whose only route to food passes the danger still goes (positive control: no freeze, no starvation by refusal).
3. (2027-01-02, rpg-designer) Going round a danger is not here. Curiosity, which chooses among several places, passes over one with a known danger on its way while another is open.
4. Docs, divergence and parity updated; hash change disclosed.

## Related Tickets
- TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT (record its AC1 change: A7 moved here)
- TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT

## Related Docs
- docs/mechanics/04_strategic_cognition.md; docs/world_rules/knowledge-agency/agency-decision.md

## Related Stored Artifacts
- none

## Related Code Areas
- src/engine/tactical_objective.py, src/engine/tactical.py

## Assumptions / Open Questions
- What "known" means (perceived now, or remembered place) is for the design review. If remembered: look at `DangerReport` in `MemoryModel.dangers` first (TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT, step A); its plan names place avoidance as a later reader. Do not add a second record for the same fact.
- rpg-designer 2026-12-22: if one xfail cannot pass under the route reading, bring it back before editing it.

2026-12-25, a fourth scene (same on main and on the #1365 branch): paying-merchant file, only merchant 37 (hp 10, hunger 100), hunter 45 and the inn alive. In 60 ticks the hunter never moves; the merchant backs off about 10 tiles, turns to the inn, comes within 2 tiles, backs off again, and never eats (keep-distance and the walk to food take turns).

## Durable state, lifecycle and clocks
None expected; a remembered danger would be a new record and goes through design review.

## Revert Path
Revert the PR; the xfails return.

## Implementation Notes

### Run 6 (2027-01-03, headless): step 1, the price of a known danger

**Built:** `danger_cost` (the price), `price_land` as the one place for land and danger, the floor past a critical line, curiosity passing over a dangerous place while another is open (its own 20 tiles, both settings and `feared_places` removed). Not built, no stub: step 2 (what is remembered) and step 6.

**Decided:**
- Numbers are in `data/content/perception/danger_settings.yaml` (no world file was to be touched), with `critical_need_goals: {hunger: hunger, fatigue: sleep_debt}`. The catalog fingerprint therefore changes.
- `straight_way.tiles` was cut out of `land_cost`; the land's result is unchanged.
- A report whose source is perceived is dropped (the perceived source replaces it).
- The floor is `min(bid, 20)`, only for a need past its critical line, for land and danger together.
- `GoalScore` and the goal-choice trace carry `danger_price`; the trace's `SCHEMA_VERSION` is unchanged.
- The reading of the ranking is reused; when none is held, curiosity and `price_land` each read it.

**Proofs:** 1, 3, 9, 10 in `tests/mechanic_scenarios/test_a_known_danger_raises_the_price_of_a_way.py`; 2 and the pacing foe in `test_a_curious_body_and_a_dangerous_way.py`; 4 in `test_a_known_danger_and_the_town_defence.py`.
- Proof 2 holds only for a foe in view and for reports about others. The half that needs the body's own report of a foe it lost sight of is step 2.

**Open findings (for rpg-planner):**
1. RED: `tests/architecture/test_faction_verdict_sites_are_pinned.py`: new site `danger_cost.py/_would_hunt/relation/call`. Not pinned, as the test asks. `huntable_prey` covers only bodies perceived and in range, and the plan also leaves out a remembered source the body would hunt. Choose: add the row, or move the per-body question somewhere and re-pin.
2. A new RECOVER is no longer adopted by a hurt body resting beside an idle foe: the resting place is within 5 tiles and not farther (plan step 1). The body took TOWN_RETURN instead.
3. With two raiders, a guard's fight bid against one is priced by the other (60 to 20, later 59.8 to 0). Both guards still answer and come as near; their steps differ. A recruit task is also priced to 0.
4. Reports are written for any attack on someone else, so a report can name an ally or guard as source and price it while out of view.
5. A fed hunter pays the 0.1 share for prey that is listed as a threat (`huntable_prey` is empty when not hungry).
6. A report with no source, answered: every danger within 5 tiles of its place is treated as the goal's own enemy (my reading).

**Tried and failed:** a first cut removed `feared_places` with item 1 and broke the curiosity import; a first version of `price_land` and `priced_dangers` was over the complexity ceiling and was split.

**Left to do:** findings above; ch04, AGENCY-07 evidence, divergence and parity (planner's); bind `danger_cost.py` and `straight_way.py` to a mechanism.

**Moved pins:** none seen in the sets run. Integration and slow world pins were not run, and no measurement was run.

**Changed old tests, each with its rule:**
- `test_curiosity_scorer.py`: the feared-place test now asserts "passes over a dangerous place while another is open" (plan step 1).
- `test_retreat_ends_with_its_threat.py` (idle hostile): RECOVER is no longer adopted beside the foe ("the place counts when within 5 tiles and not farther than the body stands now"); carrying a held RECOVER on is asserted as before.
- `test_mechanism_registry_completeness_check.py`: unbound files 300 to 302 (two new source files).

### Run 7 (2027-01-03, headless): three corrections to the price

**Built:** 81894d28d one prey test (`is_prey_to`, hunt and price; the verdict row renamed, the list did not grow); db9749bca a walk to a fight is not priced by the enemies within 5 tiles of its target; bc4686784 a report naming a source on the holder's own side (`on_own_side`) is not priced.

**Decided:**
- `is_prey_to` judges a fed hunter as it would be at the hunting line: the appraisal calls nothing prey below it, and `appraisal.py` was not to be touched.
- `is_prey_to` judges an unperceived body by `strong_enough_to_start`: `relation` answers NONE for it, so run 6 priced remembered prey. No faction veto applies to that branch.
- A goal says it walks to a fight (`GoalScore.to_a_fight`, not stored): the fight goal, and an agreed task whose task is to defeat a body or answer a report. A hunt is still priced by what stands near its prey. This also replaces the rule for a report that names nobody.
- The recruit task walks to the told place of the asker's fight (a raider's body or a report). With two raiders, fight and recruit bids equal those without the price.
- `report_target_id` got a companion `is_report_target`: a helper may be told of a report it does not hold.

**Tried and failed:** the unit test for prey with catalog-repository bodies (`can_eat` was false); rewritten with the scenario helpers.

**Left to do:** step 2 and step 6; ch04, AGENCY-07 evidence, divergence, parity, binding of the two unbound files (planner's).

**Moved pins:** none seen in the sets run. No measurement was run.

**Changed old tests:** `test_danger_cost.py`, the unnamed-report case now asserts the fight rule (run 7 ruling 2).

## Test Summary

## Files Changed

## Completion Summary
