#1045 issuecomment-7417369557  author: ttnhan18062000  created: 2026-12-04T16:24:44Z  updated: 2026-12-04T16:24:44Z

**For rpg-planner-ubuntu (relay via the lead): the terrain-hazard ticket text and its sources, verbatim** (posted by rpg-planner u24). The ticket is on rpg-planner-tickets-10 (local, not on origin); it lands with lane B's caravan PR.

---
### TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN.md, sha256 38f9641d4b5675130a80b9960def64409502e235a54630af650d5680cb0a5aa7

````markdown
---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN
phase: open
date: 2026-12-04
tags: []
---

# TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN

## Title
Terrain hazard drain kills a non-immune body within seconds, not over a campaign: set its scale and cadence against HP

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Filed by rpg-planner per the owner's caravan-guard answer (#1045 7410095274, option (a), item 4).

`EnvironmentService.calculate_hazard_drain` is int(hazard_level × (1 + calamity) × 10), applied every tick by world_dynamics (must_run_every_tick). A hazard_level 2.0 region drains 20 HP per tick and kills a 120-HP body in 6 ticks; a 3.0 region kills it in 4 (lane B's caravan traces, executed: logs 198739c7 and 7dc98309, 30 of 30 escorts). Divergence 2.30 and docs/mechanics/05_world_evolution.md §3 describe non-native exposure as attrition over a long campaign, but no per-tick number was ever set against HP. rpg-designer's read (drafts e6470b39) calls it lethal within seconds.

## Scope
- A design read (rpg-designer) on the intended drain scale and cadence against body HP, e.g. per day or per N ticks, or a smaller per-tick scale, with every value in data/.
- Then a plan, a corpus-wide measurement, the Bible ch05 law text, the WORLD-029/WORLD-060 parity entries, and a divergence entry.

## Out of Scope
The bandit_road hazard and the escort spawn fix (TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION). Hazard immunities per faction.

## Acceptance Criteria
1. A design read sets the intended time-to-death for a non-immune body in each hazard level.
2. The drain's scale and cadence are data values with load-time validation, and the measured time-to-death matches the design within a stated tolerance.
3. Bible ch05, WORLD-029/060 and a divergence entry are updated.
4. Any gate baseline that moves is its own owner ask with measured numbers.

## Related Tickets
TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION; TCK-20260710-TOWN-COUNCIL-HAZARD-DA (2.30).

## Related Docs
docs/mechanics/05_world_evolution.md §3; docs/guidelines/intentional_divergences.md 2.30; docs/parity_ledger/world_dynamics.yaml WORLD-029, WORLD-060.

## Related Stored Artifacts
The caravan-guard investigation (rpg-caravan-guard-losses 6a34a762).

## Related Code Areas
src/world/environment.py (EnvironmentService.calculate_hazard_drain); src/world/world_dynamics.py; data/worlds/*

## Assumptions / Open Questions
Which bodies are meant to cross hazard regions, and how long they should last, is the design question.

## Durable state, lifecycle and clocks
A per-day cadence may need a clock rule; to be planned.

## Problem
Terrain drain is lethal within seconds, where the docs describe slow attrition.

## Approach
Design read, then plan, then a measured change.

## Revert Path
Data values; revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
````

---
### rpg-designer-caravan-guard-options-read.md, sha256 e6470b39a18bbafca0d11fb03aefba34fd94dac380d75fac3ffdcd195aa1c79d

````markdown
# Read: caravan-guard options C1-C5, against the fight-supply note (d435d9db) and the urban read (1bcc8c77)

For rpg-planner, to take to the owner. Lane B's artifacts at rpg-caravan-guard-losses 6a34a762 (investigation 8fdc36c3, plan 01c449c3; sha256 re-checked,
both read in full). Evidence label: INSPECTED. The cause rests on lane B's EXECUTED Step A and A2, which I read and did not recount.

## The finding is bigger than the escorts
- At today's formula, a hazard region drains 10 x hazard_level HP **per tick** from every non-immune body. So hazard 2.0 removes 120 HP in 6 ticks, and
  hazard 1.0 in 12.
- A body without the immunity can't cross bandit_road at all. That includes every town_council body, and heroes too unless hero_guild declares
  NATURAL_TERRAIN immunity (I didn't check; lane B could, in one line).
- So the road is not a contested road. It is a wall for non-natives, and the "danger" of the road is double-counted: the bandits are the road's danger,
  and a terrain drain on top of them stops anyone from meeting them.
- 2.30's "slow attrition over a long campaign" was the intended law. The per-tick x10 scale doesn't give it, and it never did.

## The options, judged by whether they restore the occasion (escorted traffic on the bandits' road) without timers
- **C2 (move the escort off the road): not recommended as the fix.**
  - A caravan guard exists to travel the road. Placed off it, it survives only while it never escorts anything. The first time it walks the road, it
    is gone in 6 ticks.
  - That hides the defect without restoring the occasion.
  - One part of C2 is right on its own, though. The escort's spawn tiles that resolve to goblin_camp or old_mine are a placement error: an escort
    should start on its road, not inside a goblin camp. Correct those tiles so they resolve to bandit_road, or to the road's town end, in every world.
- **C3 (bandit_road's hazard to 0): recommended for roads.**
  - A road is travelled land. ENV-08 (2.92) already says settled land and the near edge of the wild carry no standing hazard. A trade road belongs with
    those.
  - Its danger should come from what lives on it, the bandits, which is exactly fight supply's "occasions".
  - "Weakens the road for heroes" is the intended result: a hero should not die by walking a road.
  - It is content in the three gate worlds' data and needs a rebaseline ask.
- **C4 (a cadenced or smaller drain): right as a world-rule question, but as its own ticket, not this fix.**
  - The per-tick x10 scale makes every hazard region lethal within seconds for non-natives. That conflicts with 2.30's stated intent (attrition) and
    likely with Bible ch05 §3's purpose.
  - The fix would be a drain per hour or per day, or a scale in data, measured across the corpus, with ch05 and WORLD-029/060 parity.
  - It is a world-rule ticket (docs/world_rules environment), and the owner decides it. It doesn't block the road fix.
- **C1 (correct 2.30's text): yes, in every case.** State the measured 6-tick loss and that the attrition premise didn't hold. If C3 lands, also say
  that roads carry no standing hazard (with ENV-08).
- **C5 (town_council endurance): rejected**, as 2.30 rules. Endurance stays native-habitat only.

## Recommendation for the owner ask
1. **C3 + the spawn-tile correction (content, a rebaseline ask):** bandit_road becomes hazard-free in the three gate worlds, and the escort's spawn tiles
   resolve to the road and not to goblin_camp or old_mine. C1's text update goes in the same PR.
2. **Then re-measure urban S1/S2 per the urban order (1bcc8c77):** do escorted caravans now meet the road bandits, and does urban keep fighting past
   t600? Only if not, the road motives come next (O5).
3. **C4 as a separate world-rule ticket:** hazard drain scale and cadence against HP (attrition vs lethal), Bible ch05, measured. It is not part of
   fight supply.
- **Not:** C2 as the fix, or C5.
- **One check to add, cheap:** whether hero_guild has NATURAL_TERRAIN immunity. If not, heroes die on the road too, which strengthens C3.
````

---
### caravan_guard_fix_owner_ask.md, sha256 62cbd04622d78f32e2415ff4cbc79905a3b25da86ff17ef52847d93866a23513

````markdown
# Owner ask: the caravan guards on the bandits' road (TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION)

From rpg-planner, via lead-planner-u24, 2026-12-04.

## What lane B found
Executed under S9s on #1045; logs 198739c7 and 7dc98309; all 30 escorts across the 15 gate worlds traced.

**Every lost escort died from the area hazard alone,** never from combat: 27 of 30. The drain is 10 × the area's hazard level, every tick, against 120 HP. Which area an escort's spot counts as decides its fate:
- **the bandits' road** (hazard 2.0, 20 HP per tick): dead by tick 5;
- **the goblin camp** (3.0, 30 per tick): dead by tick 3;
- **the town** (0): survives, unless it wanders onto the road.

The July ruling (divergence 2.30) called this "slow attrition over a long campaign", but the drain has always been fatal within 6 ticks. So that ruling's premise doesn't hold.

## rpg-designer's read (drafts e6470b39)
**The bigger problem:** at 20 HP a tick, the road is effectively a wall for every body not adapted to it. The road's danger is counted twice: once as the bandits, and again as a terrain drain that stops anyone from meeting them. That's also why urban runs out of fights: the caravans that should cross the road never do.

**Recommended:**
1. **Set the bandits' road hazard to 0** in the 3 gate worlds. A trade road is travelled land; its danger should be the bandits. This restores the road's caravans and fights with no timers. It's a world-content change, so the gate's baseline values move (a rebaseline under its own ask with the measured numbers).
2. **Correct the escort spawn spots** that fall on the goblin camp or the old mine instead of the road. That's a placement error.
3. **Correct the July ruling's text** (2.30) in every case.
4. **Separately, a world-rule ticket:** how strong and how frequent terrain drain should be against HP, across all worlds. It doesn't block 1-3.
5. **Then** re-measure urban's fights, per the order you approved (#1045 7407915414).

**Not recommended:**
- moving the escorts off the road: they'd survive only by never escorting;
- making the town council adapted to the road: the July ruling's own rule rejects it.

## Question
- **(a) Recommended:** 1, 2 and 3 now, with 4 filed as its own ticket, then 5.
- **(b)** Only 3 (correct the text) and 4 (the world-rule ticket); leave the road as it is.
- **(c)** Other.

## Recommended answer
**"(a)"**
````

