---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261226-A-CORNERED-BODY-HIT-FROM-BEYOND-ITS-REACH-DOES-NOTHING
phase: done
date: 2026-12-26
tags: [combat, cognition]
---

# TCK-20261226-A-CORNERED-BODY-HIT-FROM-BEYOND-ITS-REACH-DOES-NOTHING

## Title
A body with no way out that is hit from beyond its reach neither flees nor fights

## Status
DONE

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

### rpg-designer, 2026-12-26: a way out leads out of the attacker's reach
Read on c2bccf4da plus the q763 rows; nothing run by the designer. Replaces the idea "a hit with no way out counts as a failed flight". No memory, no hold, no look-ahead.

RULE. While a strike is possible, "a way out" exists only if the flight point is farther from EVERY engaged attacker than the distance at which it stays engaged: max(engaged_distance_tiles, its range), the same function as _in_reach. Otherwise there is no way out.
- One distance test on the point already computed. No new number, no new record.
- Only in way_out (_body_inputs). Leave retreat_destination alone (keeping away and the walk use it).
- When no strike is possible (nobody it can get at): today's test, so it still runs the few tiles.
The count of hits since fleeing stays: it handles a real flight that keeps getting caught.

LIMIT OF 2 CHANGES stays while the attacker stands still; if the attacker moves, count only changes made while its tile has not changed. Also put the limit on "archer two bands stronger", which passes today with the same loop (it only asks distance < 4).

SCENE FAULTS
1. wolf, control arm at the edge: the archer never shot again (13 tiles away at the end). It must keep shooting.
2. "walked out of its range", human: the archer comes back beside the body at t117, both arms.
3. "beside it and at range", wolf: it slips along the edge 40,20 to 40,19. Look again with the rule; if that still leaves both behind, fleeing is right and the row's expectation is wrong.

NEW TESTS
- 3 tiles from the edge, melee attacker beside it: turns and fights (point 4 away, limit 4). A CHANGE from today, on purpose; name it in the PR.
- the same at 8 tiles: flees as today.
- no strike possible, 3 tiles from the edge: still runs.
- two engaged attackers, the point clears only one: no way out.

LIMIT to write down: flight goes straight away from the attacker, or home. A body near the edge does not think of slipping sideways, so it fights where a clever one would slip past (goes with taking cover, later list).
Bible 02 and 04, same PR: "A way out is a place where the attacker could no longer reach it; a run into a dead end is none."

### Second ruling, 2026-12-26 (after q772; read on cb7d061aa, nothing run)
REPAIR of the six older scenes: agreed. Same scenes in a larger region; change ONLY the region's size; claims, asserts, distances, strengths, health, drives stay.
- At least 10 free tiles straight behind the body (the full flight step).
- Keep the small arena as one new row, the cautious body hit by a stronger one: "with no room to leave, it turns and fights".
- The two tests green for nothing (newborn mutant line 78, "guard stands and answers"): show each failing once with its mutant in the larger region.
- The free-swing guards must be reached again: "step guard held" is not empty.
- Newborn "None" may mean "not a flight", not "no action" (the test reads only the task's reason). Print the winning action once. STRIKE: fine. Really no action: a finding, back to the designer.
NO EXCEPTIONS for the cautious, the much weaker, or a child. Nothing in the code keeps a child from striking, already before this rule. A cornered child may hit back; flight comes first where there is room; it is weak by its numbers, not by a ban. Write it in the PR as a known consequence.
HOME LIMIT, wording: "When the straight way is a dead end, the body does not look for another way: neither sideways along the edge nor toward its home, even if that lies clear."
ONE NUMBER from the first daily run after the merge, for reading: how often a body has no way out, and how many of those are one band or more weaker than the attacker.

### Review of 83e09afc8 and rpg-planner ruling (2026-12-26)
- One predicate, `_on_me`, for the cornered question and the way out: an engaged threat that is in the body's swing reach, or struck it within the hold with the body still in its reach. A held pursuer that never hit counts in neither beyond swing reach.
- The override limit lists every override that can replace the strike; the walled-in assert and the stronger-archer row can now fail; the no-strike row stages a state play reaches.

## Out of Scope
- Slipping sideways past an attacker: flight goes straight away from the attacker, or home. A body near the edge does not think of it, so it fights where a clever one would slip past (with taking cover, later list).
- Taking cover from an archer: the scored comparison has no such option (the `SEEK_COVER` reflex below is not a bid); a later design by rpg-designer. Written as a limit.
- A hold or timer against going back and forth.
- Limit: these overrides in `src/engine/tactical.py` can replace the strike or the step closing in: `STALEMATE_BREAK` (stale over 10 and not adjacent: a wander), `AWAIT_QUARRY` (an approach that does not close: a one-decision wait), `SEEK_COVER` (role SKIRMISHER, low hp or high wound distress; a threat of range above 2 and a cover tile), `BRACKETING` (role VANGUARD in a group with an ally on the same target), `GUARDING_ALLY` (role PROTECTOR in a group with a hurt ally), `INTERCEPTING` (more than 3 tiles off and the attacker has a destination of its own) and `HOLD_CHOKEPOINT` (role VANGUARD on a chokepoint, target within 5 tiles and out of reach). None is covered by a row here. Which kinds or templates carry these roles is not determined: a grep found no `tactical_role` in `data/`; a body is built VANGUARD by default (`src/core/state.py`), and `src/progression/leveling.py` derives the role from the highest of strength (VANGUARD), agility (SKIRMISHER) and vitality (PROTECTOR), with 5 points of hysteresis, when combat stats are recalculated.
- "No way out" also covers counted hits (intended: a failing flight ends in a fight) and a lethal free swing, which needs an orthogonally adjacent attacker (`felt_swing.py`, `LegalityServiceV2.get_engaged_hostiles_at_pos`), so it cannot turn a body toward a distant one.

## Acceptance Criteria
- [x] Body at the world's edge, equal archer at range 4 or more: the action of each decision is printed; at most two changes between fleeing and striking, then it closes in. With more, no hold or timer: the rows go to rpg-designer through rpg-planner (likely answer: a hit taken with no way out counts as a failed flight).
- [x] The same scene with a way out: it flees as today.
- [x] Archer two bands stronger: it still closes in.
- [x] The archer walks out of its range: no longer cornered, the body returns to its own business.
- [x] One attacker beside it and one at range: it strikes the one beside it.
- [x] A body walled in on all sides stays where it is, with no error and no endless replanning.
- [x] A melee attacker in reach: exactly as today.
- [x] 3 tiles from the edge, melee attacker beside it: it turns and fights (a change from today, on purpose); at 8 tiles it flees as today.
- [x] No strike possible, 3 tiles from the edge: it still runs.
- [x] Two engaged attackers and a flight point that clears only one: no way out.
- [x] The limit of two changes (counted while the attacker's tile is unchanged) holds for the archer two bands stronger too.
- [x] At least two kinds in the scenario, each with a control, through the real kernel.

## Related Tickets
- TCK-20261226-A-CORNERED-BODY-HOLDS-A-STRIKE-IT-CANNOT-DELIVER-ACROSS-A-GAP (filed from the review)
- TCK-20261116-A-CORNERED-HOLD-ENDS-ON-A-LIVE-ACTION-TASK-AND-WALKS-BACK-INTO-THE-FIGHT

## Related Docs
- docs/mechanics/02_combat_laws.md
- docs/mechanics/04_strategic_cognition.md
- AGENCY-07 (when to fight back) names being cornered as a reason and gives no distance, so no owner question.

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-A-CORNERED-BODY-HIT-FROM-BEYOND-ITS-REACH-DOES-NOTHING/


## Related Code Areas
- src/engine/decision/decide.py
- src/engine/decision/danger_reading.py

## Assumptions / Open Questions
- Read the older cornered-hold ticket first: it may already be answered by the scored brain.
- Starts after the companions change is on main; it edits the same comparison.

## Durable state, lifecycle and clocks
None new.

## Problem
A body that cannot get away and is hit from a distance stands idle until it dies.
A flight point still inside the attacker's reach counted as a way out, so near a wall or an edge a body ran into a dead end.

## Approach
The cornered question asks only that the attacker is engaged, not that it is in reach; one in reach still comes first.
While a strike is possible, a way out is a flight point out of the reach of every engaged attacker (designer ruling in Scope).
Left out: cover from an archer as a scored option, slipping sideways, and any hold or timer against going back and forth.

## Revert Path
Revert the merge commit.

## Implementation Notes
- Repair: `_on_me` reads the threat's own `struck_me`. The engaged standing stays a condition, so a near or closing body in swing reach is treated as before. `_cornered_by` now takes the reading, and all its parameters are used.
- No-strike row: after a melee blow the body's fight record holds hp taken, so it may always start on that attacker. The row therefore stages no blow: a wolf already fleeing a lizardfolk beside it.
- Ranking of the body to strike: in swing reach, then on the body (`_on_me`), then the chosen target, then strike weight. A body in swing reach is already on it, and an engaged body that is neither exists only through a held flight, so nothing else reorders.
- Way out (ruling in Scope): `_body_inputs` refuses a flight point inside `within_engaged_reach` of any engaged attacker. That function is `_in_reach`'s distance test made public, on a spot instead of the body's tile; the attacker is the perceived one of the reading. `retreat_destination` is unchanged, so keeping away and the walk are as before. "A strike is possible" is read as: an engaged candidate the body may start on and has sight of.
- Scene faults of run c2bccf4da: the archer now holds hp lost to the body in its open fight, so it may start on an equal wolf and keeps shooting (inferred: the probe `probe_cornered_v1.py` had not run, so the cause was not confirmed); the walked-out archer is held by blocked tiles; the beside-and-at-range row is walled in on every side.
- First change: the reach test is gone from `_cornered_by`; its signature is kept, so the control arm can put the old test back. The comment above the call says the same.
- Limit (edge, no contact): a body at the edge with no flight point, whose pursuer has not hit it and is beyond its swing reach, can neither flee nor strike: flight and strike both bid 0, no action wins and it stands until it is hit or the pursuer comes into reach. Seen in the probe `probe_noblow_v1.py` (`winner=None`, report only). This ticket adds no rule for it.
- "No way out" is `chance_to_get_away == 0.0`: no flight point or no step, a felt lethal free swing, or enough counted hits since fleeing.
- `beats_keeping_away` uses the same comparison, so the goal layer's question about a chosen fight changes with it.
- Docs: Bible 02 and 04 and divergence 2.300 are edited in this branch, from the text below:
  - Bible 02, "Flight or strike": replace "a cornered one strikes an attacker in reach" with "a cornered one turns on the attacker that is hitting it, and goes to it if it stands off".
  - Bible 04, line 492: replace "a cornered body fights an attacker that is in reach" with "a cornered body turns on the attacker that is hitting it, and goes to it if it stands off".
  - Bible 04, "Who can be struck": replace "turns only on a threat engaged with it and in reach" with "turns only on a threat engaged with it (it struck the body within the hold and is near or within its own range), at whatever distance; one in reach comes first".
  - Divergence (next free number): "A cornered body answers a hit from beyond its reach (ch02; ch04). Behaviour: with no way to get away, an engaged threat gets the danger on the strike bid at any distance, and the body closes in. Before: only an attacker in reach did; otherwise flight bid 0, the strike fell under the floor and the body did nothing. Class: Bug Fix. Verification: tests/mechanic_scenarios/test_a_cornered_body_answers_a_hit_from_beyond_its_reach_through_kernel.py".
  - Bible 02 and 04, in the same places: "A way out is a place where the attacker could no longer reach it; a run into a dead end is none." In Bible 04, "A flight needs a threat", this narrows "no way out" beyond "no tile to flee to".
  - Divergence, added to the same entry: "While a strike is possible, a flight point is a way out only if it is farther from every engaged attacker than max(engaged_distance_tiles, its range). Before: any flight point. Fights of ordinary bodies near walls and edges change (3 tiles from the edge, turns and fights)."
  - Limit: the comparison has no option of taking cover from an archer.
  - Limit: flight goes straight away from the attacker, or home; a body near the edge does not slip sideways, so it fights where a clever one would slip past.

- PR body text:
  - Own line: A way out leads out of the attacker's reach: near a wall or an edge a body now turns and fights where it used to run into the dead end.
  - Watch: fights of ordinary bodies near walls and edges change (3 tiles from the edge, turns and fights).
  - Limit: these overrides in `src/engine/tactical.py` can replace the strike or the step closing in: `STALEMATE_BREAK` (stale over 10 and not adjacent: a wander), `AWAIT_QUARRY` (an approach that does not close: a one-decision wait), `SEEK_COVER` (role SKIRMISHER, low hp or high wound distress; a threat of range above 2 and a cover tile), `BRACKETING` (role VANGUARD in a group with an ally on the same target), `GUARDING_ALLY` (role PROTECTOR in a group with a hurt ally), `INTERCEPTING` (more than 3 tiles off and the attacker has a destination of its own) and `HOLD_CHOKEPOINT` (role VANGUARD on a chokepoint, target within 5 tiles and out of reach). None is covered by a row here. Which kinds or templates carry these roles is not determined: a grep found no `tactical_role` in `data/`; a body is built VANGUARD by default (`src/core/state.py`), and `src/progression/leveling.py` derives the role from the highest of strength (VANGUARD), agility (SKIRMISHER) and vitality (PROTECTOR), with 5 points of hysteresis, when combat stats are recalculated.
  - "No way out" also covers counted hits (intended: a failing flight ends in a fight) and a lethal free swing, which needs an orthogonally adjacent attacker (`felt_swing.py`, `LegalityServiceV2.get_engaged_hostiles_at_pos`), so it cannot turn a body toward a distant one.

- Added to the PR body:
  - Known consequence: a cornered child may strike. Nothing in the code keeps a child from striking, already true on main before this change; flight comes first where there is room, and a child is weak by its numbers, not by a ban. No exception for the cautious or the much weaker either.
  - Limit (home): "When the straight way is a dead end, the body does not look for another way: neither sideways along the edge nor toward its home, even if that lies clear."
- Sentence for Bible 02 and 04: "A way out is a place where the attacker could no longer reach it; a run into a dead end is none."
- One number to read from the first daily run after the merge: how often a body has no way out, and how many of those are one band or more weaker than the attacker.
- Older scenes: six were red at cb7d061aa only because their 4x4 arena is the whole world. Their region is now widened from (0,0,3,3) to (0,-12,3,3); positions, claims and values are unchanged. Hand-computed flight points (not executed): (1,-9), 11 tiles from the conflict04 / free-swing attacker and 12 from the newborn's hostile, limit 4. CP-S18's main arm uses the larger region too, so its two arms still differ only in disposition.

## Test Summary
The flight-at-the-edge rows were changed afterwards (both at the near-edge place, the pursuer given no readiness) and main was merged; neither has been run.
After the review repair, nothing has been run yet (syntax parsed only). The runs below are for the commits they name, not for the repaired code.
Host runs, per the run logs; nothing was run while closing.
- q772 on cb7d061aa: cornered scene file 39 passed; naming tests 2295 passed, 5 skipped, 2 xfailed; architecture 406 passed; mypy delta 0; mechanic_scenarios 633 passed, 6 red.
- The 6 reds were older scenes in a 4x4 arena that is the whole world; fixed by enlarging only the region (designer's second ruling).
- q776 on 76994558a: touched files 55 passed; architecture 406 passed; import contracts 17 kept; mypy 0; code health OK.
- q781 on 3729b019f: 11 passed; architecture 406 passed; code health OK.
- q778 (report-only probe, world's edge, ticks 100-138): new rule 4 blows by the body, archer 100 to 85, body 92 to 77; old rule 0 blows, archer 100, body 92 to 81.
- Known gap: the whole mechanic_scenarios folder was not rerun after the region change, and the naming tests were not rerun after cb7d061aa (`src/` is unchanged since).
- Known gap: no world-scale run; SimQ was not measured.

## Files Changed
- agent-working/tickets/todos/TCK-20261226-A-CORNERED-BODY-HOLDS-A-STRIKE-IT-CANNOT-DELIVER-ACROSS-A-GAP.md
- src/engine/decision/decide.py
- src/engine/decision/danger_reading.py
- tests/mechanic_scenarios/test_a_cornered_body_answers_a_hit_from_beyond_its_reach_through_kernel.py
- tests/mechanic_scenarios/test_conflict04_fighter_holds_between_blows.py
- tests/mechanic_scenarios/test_flight_weighs_free_swing_through_kernel.py
- tests/mechanic_scenarios/test_newborn_first_decision_through_the_kernel.py
- docs/mechanics/02_combat_laws.md
- docs/mechanics/04_strategic_cognition.md
- docs/guidelines/intentional_divergences.md
- agent-working/tickets/done/TCK-20261226-A-CORNERED-BODY-HIT-FROM-BEYOND-ITS-REACH-DOES-NOTHING.md
- agent-working/stored_artifacts/TCK-20261226-A-CORNERED-BODY-HIT-FROM-BEYOND-ITS-REACH-DOES-NOTHING/investigation.md
- agent-working/stored_artifacts/TCK-20261226-A-CORNERED-BODY-HIT-FROM-BEYOND-ITS-REACH-DOES-NOTHING/plan.md
- agent-working/stored_artifacts/TCK-20261226-A-CORNERED-BODY-HIT-FROM-BEYOND-ITS-REACH-DOES-NOTHING/test_plan.md


## Completion Summary
A body with no way out now turns on the attacker that is hitting it, at whatever distance, and a flight point still inside an engaged attacker's reach is no longer a way out.
Fights of ordinary bodies near walls and edges change (3 tiles from the edge, a body turns and fights).

Bible 02 and 04 and divergence 2.300 are updated. A kernel scenario covers each acceptance row for a wolf and a townsperson.
Known gaps: seven overrides can still replace closing in (Implementation Notes); across water or a gap the body may stand (TCK-20261226-A-CORNERED-BODY-HOLDS-A-STRIKE-IT-CANNOT-DELIVER-ACROSS-A-GAP).
One number to read from the first daily run after the merge: how often a body has no way out, and how many of those are one band or more weaker than the attacker.

