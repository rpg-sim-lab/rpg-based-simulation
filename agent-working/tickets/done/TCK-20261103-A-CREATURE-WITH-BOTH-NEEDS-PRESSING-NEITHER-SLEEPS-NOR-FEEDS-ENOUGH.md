---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261103-A-CREATURE-WITH-BOTH-NEEDS-PRESSING-NEITHER-SLEEPS-NOR-FEEDS-ENOUGH
phase: done
date: 2026-11-03
tags: []
---

# TCK-20261103-A-CREATURE-WITH-BOTH-NEEDS-PRESSING-NEITHER-SLEEPS-NOR-FEEDS-ENOUGH

## Title
A body with hunger and tiredness both pressing eats and sleeps

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Requested by rpg-designer on 2026-11-03 from lane A's probe A (frontier s43 and s45, pinned, base 65d43dfa9 and ENG head e844e2845, hashes equal to paired).

On ENG's head, more wild creatures survive in frontier. The survivors fall into a loop with both needs pressing and collapse repeatedly: e844 s45 has 117 collapses from 4 subjects (64, 44, 5, 4), s46 134 from 5. On base, those herd members are dead by the end.

Direct reads:
- in the 200t before each collapse, rest was refused by in_danger on 0.6% of pressing-debt ticks, with no acting hostile and none on a gate wait;
- 96% of collapses come with hunger pressing too;
- actions: no action 9222, INTERACT (forage) 7809, SLEEP 6369;
- forage is open on every sampled pressing tick, and node supply is equal between arms;
- under both pressing: failed forage ("insufficient readiness"), FLEE_THREAT, REST.

Lane A's reading [I]: a pre-existing loop that only shows because they survive.

This is A' territory for non-persons, where two pressing needs don't resolve.

Added 2026-11-15 from HOLD stage 2 (TCK-20261111-A-HOLD-MODE-MOVE-STILL-TAKES-A-STEP; hold_spy_v7 69e529f9; cells /mnt/data2/rpg-measure/holdmove/stage2/cells/{fix,base}_frontier_marches_s44_v7.json; fix tree b9d78c427). rpg-designer ruled this its own finding, separate from the HOLD fix and from TCK-20261114-A-COLLAPSED-SLEEPER-WALKS-UNDER-A-LIVE-SLEEP-TASK; it is the same loop as above, so it is recorded here rather than as a new ticket. Working name: "A collapsed grazer is woken by hunger every ten ticks, gathers, and collapses again without eating or sleeping off its debt".
- Fix fm s44, e64 (wild_creature): for about 2,400 ticks it repeats a ~30-tick cycle: collapse SLEEP (10 ticks), then INTERACT gather (11), then idle ENTITY_ACT (9), then SLEEP again. Sleep debt stays about 98 against a wake line of 58.8. Hunger wakes it as soon as debt dips under 98 (decision 2.115), so the sleep never runs off the debt. hp falls 20 -> 14, which looks like starvation drain [I].
- Fix fm s44, e65: same shape at t4965-5000. Debt 98.1, hp 13. Its episode is too short for a trace, so the cycle match is inferred [I].
- Base fm s44, e64: also in a live collapse SLEEP at t5000 under HOLD, per lane A's field check. So the loop is very likely present without the HOLD fix too [I]; the trace should confirm.
- Trace questions from rpg-designer (read-only, later, not blocking HOLD): (a) does it ever actually EAT inside the loop? (b) is the same loop in base s44?

Added 2026-12-29 (rpg-planner; recording q1015 on throwaway 1c6f54471e, urban_political seed 44, 7200 ticks, pinned). The loop is not only the wild creatures': townspeople fall into it too, and it is most of what the daily run counts as collapses.
- 463 collapses from 14 bodies; the four worst have 78, 71, 65 and 65. Each of the 12 worst shown began after tick 2,500, and nine of them still collapsed in the last 100 ticks or so of the run.
- The cycle, read tick by tick for two people (ids 28 and 12): collapse at debt 98, woken after about 10 ticks at debt 97, awake for 20 to 30 ticks within a tile or two of the same spot, collapse again. Hunger is 88 to 100 throughout; health falls from 93 to 69 and from 80 to 60.
- Id 12 held 144 coins and 4 items during all of it. So coin was not what it lacked; what it carried and whether food was for sale in reach were not recorded.
- Cause of the waking: the hold of a sleep is 57 for a chosen sleep, a rest and a collapse alike, and hunger's strength is its own value, checked every 10 ticks (divergence 2.115). A collapsed body whose hunger is above 57 therefore wakes long before its debt lets it do anything.
- Not known: why the awake 20 to 30 ticks end without a meal. That is the root question; a longer collapse alone would only make the starving quieter.

Proposed rule (rpg-designer and rpg-planner, 2026-12-29; narrows divergence 2.115, so it needs the owner's yes; count first, then build). Hunger cannot end a collapse until the sleep debt is under 80, the weakened line. A blow still wakes the body at once; a chosen sleep and a rest stay as they are.
- Data: the holds get a row for a collapse above anything hunger reaches (101), the hit's strength goes above that (200), and one number, 80, below which a collapse is held like any other sleep. The collapse mark on the task already exists: nothing new is stored.
- Why it may cure and not only quiet the loop (read and computed, not run): at debt 97 the sleep goal scores about 153 to 156 and hunger its value plus 60, so a woken body with hunger under about 93 to 96 chooses sleep again. At debt 80 hunger wins for roughly 300 ticks.
- Hazards: the function that rebuilds the previous tick for a woken body must rebuild the debt too; the unit test that pins waking just under 98 changes with the rule; the scenes that start from a collapse are checked; 2.115, chapters 01 and 04 change in the same PR.
- To disclose: a starving person loses about 3% of full health during the roughly 180 ticks, and one already below that can die asleep; kinds that gain debt more slowly sleep longer.
- Scene: a person and an animal, both collapsed at hunger 90 with food in reach, wake under 80 and eat before the next collapse; control with the collapse hold at 57; a third body hit while collapsed wakes at once.

Count 5 for people, 2026-12-29 (rpg-planner; recording q1025 on throwaway 1c91150ed8, the same world, seed and length; 146 awake spells of 7 people between two collapses, shown below by the hunger at the waking).
| hunger at the waking | spells | food was the main goal | ended without a meal |
|---|---|---|---|
| under 93 | 22 | 20 | 21 |
| 93 to 96 | 11 | 11 | 11 |
| over 96 | 113 | 113 | 111 |
- The reading in the proposed rule is wrong for these people: with hunger under 93 they still choose food in 20 of 22 spells, not sleep.
- What stops the meal is the last step. The inn is 1 or 2 tiles away (median), and the walk to it fails: a body stands on the tile in 102 of 146 spells, or the walker gives up its way round in 62 (a spell can have both). In no spell was the meal refused at the counter.
- So the crowd at the inn's door is the cause here, and the short collapse only repeats it. Sleeping longer would not make the door free; the same crowd belongs to TCK-20261101-A-WALKER-WAITS-AT-A-DOOR-TILE-AN-AWAKE-HOLDER-KEEPS and TCK-20261124-A-CROWDED-PLACE-HAS-A-REAL-QUEUE.
- Limits: one world, one seed, people only. Who stands on the tiles was not recorded.

## Scope
Counts first:
1. Fatigue vs forage goal scores at each tick with both needs pressing (the probe recorded actions, not scores).
2. What "insufficient readiness" refuses, and why it repeats.
3. How often each creature completes a sleep or a meal between collapses; whether collapse resets anything that restarts the loop.
4. Seeds beyond s43 and s45; base vs ENG head.
5. For people in a town: during the awake part of the cycle, what the body tries, what food is for sale within its reach, whether it can pay, and what refuses the meal. Per awake stretch: the goal chosen, hunger under or over 96, day or night, the act tried and its refusal. If the stretches with less hunger mostly chose food, the reading in the proposed rule is wrong.
6. The rule, after 5: what a collapse holds against (rpg-designer).

## Out of Scope
- ENG's gate: rpg-designer counts its wild_creature watch as answered, not cleared, and ENG's row discloses this.
- A' for persons (TCK-20261030-SLEEP-WINS-OVER-STARVING-HUNGER-WHEN-NO-BED).

## Problem
A wild creature with hunger and sleep both pressing collapsed again and again in the long runs, and stood awake in between.

## Approach
Count first, then repair what the counts show: full project places (TCK-20270102-A-QUESTION-NOBODY-CAN-ANSWER-FILLS-A-BODYS-PLACES) and the rest rules of this batch.

## Durable state, lifecycle and clocks
None.

## Revert Path
Nothing of its own to revert.

## Acceptance Criteria
- Counts 1-4 reported, [D]/[I] marked; rpg-designer rules on shape.
- Hot-loop: no for counts.

## Related Tickets
- TCK-20261030-SLEEP-WINS-OVER-STARVING-HUNGER-WHEN-NO-BED (A')
- TCK-20261031-AN-ENGAGEMENT-OVERRIDES-A-PRESSING-NEED (ENG)

overlap scan: 2 hits at most, none duplicate (the other need tickets of this batch, or other goals)

## Related Docs
- docs/world_rules/life-body/survival-needs.md (SURV-02, SURV-07); docs/mechanics/01_entity_anatomy.md (staged sleep debt)

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261225-A-LODGER-THAT-GOT-UP-TO-EAT-DOES-NOT-GO-BACK-TO-ITS-REST/ (plan, investigation)

## Related Code Areas
- src/engine/sleep_debt.py, src/engine/opening_steps.py (`_forage_step`), src/ai/goals/scorers.py

## Assumptions / Open Questions
- Dispatch needs an owner yes.

## Implementation Notes
- 2026-11-16 (rpg-designer ruling, rpg-planner): its V3 case frontier_living_world/45/53 no longer fails at 9c398a068 (M1-base; rpg gate run 43840618903, stale_known_entries); the known entry is removed from tools/test_architecture/rpg_gate_known.yaml. This ticket still owes its own-job counts. If the case fails again, under M1 pace it is a BALANCE red (an m1_disclosure row), not a stop.
- 2027-01-02: counted on urban_political 44 (7,200 ticks) and frontier_living_world 45 and crowded_frontier 45 (5,000 ticks), probe `count.py`. The cause of the repeated collapses was neither need: asking projects nobody could answer held every project place, so a tired body could not start a rest (TCK-20270102-A-QUESTION-NOBODY-CAN-ANSWER-FILLS-A-BODYS-PLACES).
- Planned and left out, agreed with rpg-designer: letting a collapsed body sleep through hunger until 95. No body collapsed twice in any of the three worlds, so the rule would answer nothing that happens.

## Test Summary
Town world urban_political 44 over 7,200 ticks: collapses 9 on main, 3 with #1553, 0 with this batch; nobody starved.

| world, seed, ticks | | main | question repair | with the rest batch |
|---|---|---|---|---|
| urban_political 44, 7,200 | collapses | 9 | 3 | 0 |
| | stood awake on one tile over 1,000 ticks | 20 | 1 | 0 |
| | alive of 30 | 25 | 25 | 26 |
| frontier_living_world 45, 5,000 | collapses | - | 3 | 1 |
| crowded_frontier 45, 5,000 | collapses | - | 0 | 0 |

Starved: 0 in every run. Eight long stands are left in frontier_living_world: six undead with no needs and nobody in view (wanted), two of them counted twice while they recover.

- Wide run on 6b33bf44a with main 15252e3c7 (tests/unit, integration, mechanic_scenarios, api, visual_assets, architecture, cli, tools, not slow): 33,393 passed, 10 failed. Three were pins of the removed need (repaired, pass); six pass when run alone; `test_bravery_quartile_combat_rate_2x` is red on main.

## Files Changed
- No source change of its own; docs/guidelines/intentional_divergences.md 2.380 names the rule left out.

## Completion Summary
A body with hunger and tiredness both pressing no longer collapses again and again: 9 collapses in three days of a town world became 0, with nobody starved. The cause was full project places, not the needs themselves, and the rest rules of this batch close what was left.
