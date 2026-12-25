---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261226-A-CORNERED-BODY-HIT-FROM-BEYOND-ITS-REACH-DOES-NOTHING
phase: inprogress
date: 2026-12-26
tags: [combat, cognition]
---

# TCK-20261226-A-CORNERED-BODY-HIT-FROM-BEYOND-ITS-REACH-DOES-NOTHING

## Title
A body with no way out that is hit from beyond its reach neither flees nor fights

## Status
INPROGRESS


## Tier
standard

## Type
repair

## Priority
P2

## Route
R2

## Estimate
files 5; src 0-150; layers 1

## Request Summary
Found by rpg-implementer-3 on 2026-12-26 from the log of host job q756 and by reading the comparison; the cause was read, not run. In a scene without regions (so without any flight point) an attacker of reach 1 was struck four and five times by a guard standing 3 tiles off, and in the one scene held no action from the first hit until it died. A world with regions gives a flight point, so there the case needs a wall, the edge of the world or the end of the body's range. No such case has been observed in a full world.

## Scope
- Today: with no way to get away, the danger counts for a fight only when the threat is engaged AND in reach. Flight bids 0, keeping away is not offered against an engaged threat, and the strike without the danger falls below the floor. Nothing wins.
- RULED by rpg-designer, 2026-12-26 (inspected on d715f98ac, nothing run): cornered = no way out, and someone who has just hit me can still reach me, at whatever distance. The fight bid gets the full danger and the body closes in.
- Drop only the reach test of the cornered question; keep "the threat is engaged" (it struck the body within the hold and is near or within its own range). Among several, the one in reach still comes first.
- Bible 02 and 04, same PR: a cornered body turns on the attacker that is hitting it, and goes to it if it stands off.

## Out of Scope
- Taking cover from an archer: the scored comparison has no such option (the `SEEK_COVER` reflex below is not a bid); a later design by rpg-designer. Written as a limit.
- A hold or timer against going back and forth.
- Limit: two reflexes in `src/engine/tactical.py` can override closing in on a chosen strike. `SEEK_COVER` (role SKIRMISHER, or hp below 0.4 plus the scar bump, or high wound distress; needs a threat of range above 2 and a cover tile) and `HOLD_CHOKEPOINT` (role VANGUARD standing at a chokepoint, target within 5 tiles and out of reach). Which kinds or templates carry these roles is not determined: a grep found no `tactical_role` in `data/`; a body is built VANGUARD by default (`src/core/state.py`), and `src/progression/leveling.py` derives the role from the highest of strength (VANGUARD), agility (SKIRMISHER) and vitality (PROTECTOR), with 5 points of hysteresis, when combat stats are recalculated.
- "No way out" also covers counted hits (intended: a failing flight ends in a fight) and a lethal free swing, which needs an orthogonally adjacent attacker (`felt_swing.py`, `LegalityServiceV2.get_engaged_hostiles_at_pos`), so it cannot turn a body toward a distant one.

## Acceptance Criteria
- [ ] Body at the world's edge, equal archer at range 4 or more: the action of each decision is printed; at most two changes between fleeing and striking, then it closes in. With more, no hold or timer: the rows go to rpg-designer through rpg-planner (likely answer: a hit taken with no way out counts as a failed flight).
- [ ] The same scene with a way out: it flees as today.
- [ ] Archer two bands stronger: it still closes in.
- [ ] The archer walks out of its range: no longer cornered, the body returns to its own business.
- [ ] One attacker beside it and one at range: it strikes the one beside it.
- [ ] A body walled in on all sides stays where it is, with no error and no endless replanning.
- [ ] A melee attacker in reach: exactly as today.
- [ ] At least two kinds in the scenario, each with a control, through the real kernel.

## Related Tickets
- TCK-20261116-A-CORNERED-HOLD-ENDS-ON-A-LIVE-ACTION-TASK-AND-WALKS-BACK-INTO-THE-FIGHT

## Related Docs
- docs/mechanics/02_combat_laws.md
- docs/mechanics/04_strategic_cognition.md
- AGENCY-07 (when to fight back) names being cornered as a reason and gives no distance, so no owner question.

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-A-CORNERED-BODY-HIT-FROM-BEYOND-ITS-REACH-DOES-NOTHING/


## Related Code Areas
- src/engine/decision/decide.py

## Assumptions / Open Questions
- Read the older cornered-hold ticket first: it may already be answered by the scored brain.
- Starts after the companions change is on main; it edits the same comparison.

## Durable state, lifecycle and clocks
None new.

## Problem
A body that cannot get away and is hit from a distance stands idle until it dies.

## Approach
`_cornered_by` in `src/engine/decision/decide.py` now asks only that the defence candidate is ENGAGED. The strike order already puts an attacker in reach first, so nothing else changes.
Left out: cover from an archer as a scored option, and any hold or timer against going back and forth.


## Revert Path
Revert the merge commit.

## Implementation Notes
- One line of behaviour: the reach test is gone from `_cornered_by`; its signature is kept, so the control arm can put the old test back. The comment above the call says the same.
- "No way out" is `chance_to_get_away == 0.0`: no flight point or no step, a felt lethal free swing, or enough counted hits since fleeing.
- `beats_keeping_away` uses the same comparison, so the goal layer's question about a chosen fight changes with it.
- Docs are not edited here (open PRs edit these chapters). Text for the same PR or the milestone:
  - Bible 02, "Flight or strike": replace "a cornered one strikes an attacker in reach" with "a cornered one turns on the attacker that is hitting it, and goes to it if it stands off".
  - Bible 04, line 492: replace "a cornered body fights an attacker that is in reach" with "a cornered body turns on the attacker that is hitting it, and goes to it if it stands off".
  - Bible 04, "Who can be struck": replace "turns only on a threat engaged with it and in reach" with "turns only on a threat engaged with it (it struck the body within the hold and is near or within its own range), at whatever distance; one in reach comes first".
  - Divergence (next free number): "A cornered body answers a hit from beyond its reach (ch02; ch04). Behaviour: with no way to get away, an engaged threat gets the danger on the strike bid at any distance, and the body closes in. Before: only an attacker in reach did; otherwise flight bid 0, the strike fell under the floor and the body did nothing. Class: Bug Fix. Verification: tests/mechanic_scenarios/test_a_cornered_body_answers_a_hit_from_beyond_its_reach_through_kernel.py".
  - Limit: the comparison has no option of taking cover from an archer.

- PR body text:
  - Limit: two reflexes in `src/engine/tactical.py` can override closing in on a chosen strike. `SEEK_COVER` (role SKIRMISHER, or hp below 0.4 plus the scar bump, or high wound distress; needs a threat of range above 2 and a cover tile) and `HOLD_CHOKEPOINT` (role VANGUARD standing at a chokepoint, target within 5 tiles and out of reach). Which kinds or templates carry these roles is not determined: a grep found no `tactical_role` in `data/`; a body is built VANGUARD by default (`src/core/state.py`), and `src/progression/leveling.py` derives the role from the highest of strength (VANGUARD), agility (SKIRMISHER) and vitality (PROTECTOR), with 5 points of hysteresis, when combat stats are recalculated.
  - "No way out" also covers counted hits (intended: a failing flight ends in a fight) and a lethal free swing, which needs an orthogonally adjacent attacker (`felt_swing.py`, `LegalityServiceV2.get_engaged_hostiles_at_pos`), so it cannot turn a body toward a distant one.

## Test Summary
Result: not run (0 passed, 0 failed, 0 executed). Python syntax of the two changed files was parsed with `ast`. The host kit runs the tests.


## Files Changed
- src/engine/decision/decide.py
- tests/mechanic_scenarios/test_a_cornered_body_answers_a_hit_from_beyond_its_reach_through_kernel.py
- agent-working/tickets/inprogress/TCK-20261226-A-CORNERED-BODY-HIT-FROM-BEYOND-ITS-REACH-DOES-NOTHING.md
- agent-working/stored_artifacts/TCK-20261226-A-CORNERED-BODY-HIT-FROM-BEYOND-ITS-REACH-DOES-NOTHING/investigation.md
- agent-working/stored_artifacts/TCK-20261226-A-CORNERED-BODY-HIT-FROM-BEYOND-ITS-REACH-DOES-NOTHING/plan.md
- agent-working/stored_artifacts/TCK-20261226-A-CORNERED-BODY-HIT-FROM-BEYOND-ITS-REACH-DOES-NOTHING/test_plan.md


## Completion Summary
The cornered question no longer asks whether the engaged attacker is in reach, so a body with no way out turns on one that hits it from range. A kernel scenario covers each acceptance row for a wolf and a townsperson with the old reach test as control. No test has run, so no acceptance box is ticked and the world's-edge back-and-forth count is unknown.

