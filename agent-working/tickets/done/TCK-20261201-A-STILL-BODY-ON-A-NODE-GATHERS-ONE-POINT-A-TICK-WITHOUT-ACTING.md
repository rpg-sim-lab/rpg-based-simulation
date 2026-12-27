---
status: historical
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261201-A-STILL-BODY-ON-A-NODE-GATHERS-ONE-POINT-A-TICK-WITHOUT-ACTING
phase: done
date: 2026-12-01
tags: [economy]
---

# TCK-20261201-A-STILL-BODY-ON-A-NODE-GATHERS-ONE-POINT-A-TICK-WITHOUT-ACTING

## Title
A still body whose navigation target is a node gathers one point a tick without acting, about ten times the act's rate, and may gain a point from a tile away

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R3

## Estimate
files 8; src medium; layers 2

## Request Summary
Filed by rpg-planner on 2026-12-01 from rpg-designer's read of gather_distance_diag (run by lane C, S9 #715 7302855394; out_base/diag.txt 09752884, out_fix/diag.txt 6bf1c93d, /mnt/data2/rpg-measure/act_strip/gdiag_gd1). Post-M1. Pre-existing: executed on main 86cf9178 and on the strip head 2bebc51e, frontier_living_world, seed 42, 300 ticks. The strip doesn't change it.

Executed:
- A gather has two progress rates. By a routed act: +1 on the strip (+2 on main) about every 11 ticks. With no routed act at all: +1 per tick, for a body that stands still. Examples on the strip: body 4 at node 10000, 9 points from no act in ticks 268 to 277; body 50 at node 10006, 13 of 14 points with no act, about 15 ticks a gather, where the same bodies by acts take 88 to 99 ticks.
- Share of progress points with no routed act: main 136 of 249, strip 163 of 246. So more than half of the progress in that world comes without acts, on both versions.
- Distance: every completed gather stood at 0 or 1 tile from its node (no candidate more than 1 tile away at either the tick-start or the new position). Five rises with no act and the target more than 1 tile away happened on both arms, identical: a node at 2 tiles (tick 74) and corpses at 2, 3, 5 and 6 tiles; none completed in 300 ticks. A gather completed from a distance was NOT seen.

By reading only, cause not captured: `InteractionPhase.route_interaction_intent` (src/engine/pipeline_phases/interactions.py) stages +1 for a body whose navigation target is a node, ground item or corpse tile, with no position check.

## Scope
1. First step, read-only: capture which phase stages the act-less rise (staged update per phase, plain = spied).
2. rpg-designer rules which rate is the law before any fix: an act costs readiness 100, so the act rate is the stated one and the act-less one pays nothing. The Bible chapter that should say it is named in the same step.
3. The fix and its red tests through the real tick, after 2.

## Out of Scope
- The act-proposal strip and its gather windows. Any claim of remote gathering.

## Acceptance Criteria
- The phase is captured and recorded; the law for both rates is written in the Bible; the tests fail on main and pass after the fix on both executor routes; a paired own job reports gathers and starvation.

## Related Tickets
- TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE (found while measuring it)
- TCK-20261201-A-GATHER-STARTED-BY-AN-ARRIVAL-DECISION-COUNTS-ITS-FIRST-PROGRESS-TWICE
- TCK-20261201-THE-TOWN-FALLBACK-RESETS-A-GATHERER-THAT-CARRIES-AN-ITEM
- overlap scan: search_docs, graphify query and a grep of open tickets for route_interaction_intent and InteractionPhase, 2026-12-01; no open duplicate.

## Related Docs
- docs/mechanics/03_economic_laws.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/act_strip/gdiag_gd1

## Related Code Areas
- src/engine/pipeline_phases/interactions.py, src/engine/interaction.py, src/engine/domain/core_actions.py

## Assumptions / Open Questions
- Which rate is the law: rpg-designer (Bible).

- Question from rpg-designer, not part of this PR: the harvest stamina cost (`HARVEST_COST`, 5) seems to have no caller beyond its own helper, while the Bible lists it. Is gathering meant to cost stamina?

## Durable state, lifecycle and clocks
- InteractionComponent.progress is durable; it advances every tick on the act-less path.

## Problem
More than half of a world's gathering progress costs no act, readiness or time.

## Approach
**Ruling by rpg-designer, 2026-12-25 (from a read of main; nothing run): the data's number is ticks at the node.** 15 means 15 ticks, not 15 acts. It replaces the note in Scope 2 that the act rate is the stated one.
1. One act starts the work and costs its 100 readiness once. After that the work gives one point every tick.
2. A tick counts only while the body has chosen this work and holds it, stands within the present reach, and the node can yield. Standing on the tile, or having the node as walk target, gives nothing.
3. A step, an attack made, a chosen flight or an empty node ends the hold. What happens to half-done work stays as it is.
4. One path adds the point; never two points for one tick.
5. Looting from the ground and from corpses follows the same rule with its own times.

Measured on 129a3265a (q677, one townsperson, iron vein, 15 required): one progress point about every 11 ticks, the item landed at tick 168.

Order: its own PR, after scored brain PR 2, apart from the selling and blocker PRs, before the slice 6 baseline. The read-only step of Scope 1 comes first. The Bible's economic chapter states the law in the same PR, and its line on charges says "per completed harvest" if the code does that.

Real-kernel rows: a node of 15 gives its item after about 15 ticks plus the start; a body there with another goal gathers nothing; a body two tiles away gathers nothing; a flight ends the work; two bodies at one node each make their own progress and the last charge goes to one.

To disclose in the PR: gathering by acts becomes up to about 11 times faster, nodes empty sooner, more goods reach the shops. If the world gets too rich, the numbers in data go up in a later PR; the rule is not slowed.

**Finding by rpg-implementer-ubuntu, 2026-12-25 (main 1937b1fd5, real kernel ticks; the same for a node, an item on the ground and a corpse):**
- The still-body gain checks no reach. A still body with a target 6 tiles away completed its gather in 10 ticks, and a walker gains between its steps.
- At a node only, the arrival step and the act both add in the same tick: 0 to 2.
- The gain runs only for bodies that something else moved or updated in that tick. An untouched body gathers 0. The fix must not hang on that set.
- Today a step, a hit of 10 or more (or over 5% of max health), an empty node or a new target ends the work. A smaller hit, the body's own attack and a stun do not.
- What ends it after the fix (rpg-designer, 2026-12-25): point 3 of the ruling, a hit taken by today's line (unchanged), and any state in which the engine refuses all the body's acts (frozen, stunned, asleep, dead, inactive: one shared check, no stun-only line). Ended means progress 0 afterwards, not paused: a body with no update in that tick must be reset too, and the test checks for 0. No stun arises in play today, so that is one unit row and no claim about runs.
- Reach is the one the gather act uses, one check for node, ground item and corpse. The PR discloses that gathers finished from a distance stop.

## Revert Path
Revert the fix commit.

## Implementation Notes
- Rpg-planner ruling A (2026-12-26): nodes only. Ground items and corpses keep the walk-target path, pinned by tests; nothing chooses to loot them, filed as TCK-20261226-NOTHING-CHOOSES-TO-LOOT-A-GROUND-ITEM-OR-A-CORPSE. Point 5 of the designer's ruling lands there.
- One act starts the work and pays once; `InteractionPhase.advance_held_gathering` is the one adder for nodes. The interaction phases also run on a tick that marks nobody dirty while a gather is held.
- The act refuses before paying when out of reach or when the bag cannot take the yield. On main a full bag paid readiness every 11 ticks and gathered nothing.
- The strip of an ENTITY_ACT proposal now drops the interaction target: kept, a work starts with no readiness paid.
- The adventure HARVEST_RESOURCE path holds no task; nothing in src produces that objective kind, so it is left alone.
- Wolf rounds scenario: window 600 to 420 (rpg-planner choice). The ecology system seeds a stone outcrop on tick 1, the wolf now gathers it fast and follows a material blocker with no place to the town centre at about tick 440. TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH restores 600.
- Open, not part of this change: the harvest stamina cost question above.

## Test Summary
- New: tests/integration/kernel/test_a_node_is_gathered_by_one_held_work.py (both routes); 28 of its 30 rows fail on main.
- On 36191dd23df0: tests/unit, tests/mechanic_scenarios, tests/architecture, integration kernel, optimization and adventure 16432 passed; executor equivalence 5 passed alone; code health OK; mypy 0.
- Moved: tests that counted progress with no held task now hold it; arrival stages the task only; the walk target no longer takes a node; strip mutants rewritten around the one adder; forage asserts gold never falls (the worker sells spare wood); near-forest scenario gives the task at the node.
- Meal scene, 80 ticks: meals at ticks 40, 50, 60 before and 40, 60 after. Before, the body kept collecting with no task because its walk target stayed on the node.
- wilderness_survival, seed 42, 600 ticks: gathers 25 before, 93 after; 17 alive both.

## Files Changed
- src/engine: interactions, actor_validity, actions and trust pipeline phases, pipeline, phase_graph, core_actions, tactical_objective, access_audit declarations.
- docs/mechanics/03_economic_laws.md section 3.
- tests as above; the loot follow-up ticket; one scope line in the blocker ticket.

## Completion Summary
A node is gathered by one held work at one point a tick: 15 required ticks means 15 ticks. Standing on a node, or walking to it, gathers nothing.
