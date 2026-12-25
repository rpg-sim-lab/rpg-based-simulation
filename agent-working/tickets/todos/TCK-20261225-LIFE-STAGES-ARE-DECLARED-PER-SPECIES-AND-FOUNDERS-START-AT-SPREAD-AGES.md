---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261225-LIFE-STAGES-ARE-DECLARED-PER-SPECIES-AND-FOUNDERS-START-AT-SPREAD-AGES
phase: open
date: 2026-12-25
tags: [lifecycle]
---

# TCK-20261225-LIFE-STAGES-ARE-DECLARED-PER-SPECIES-AND-FOUNDERS-START-AT-SPREAD-AGES

## Title
Life stages are declared per species in data, founders start at spread ages, and young has one definition

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 12; src medium; layers 2

## Request Summary
Follow-up of the calendar study (TCK-20261118-TEMPORAL-SCALE-AUDIT-CAN-THE-CURRENT-CALENDAR-CARRY-MULTI-GENERATION-RUNS). The owner chose the direction on 2026-12-25 (#1093 8060150857): kinds age in days; the numbers are provisional and live in data; no test or rule depends on an exact value.

## Scope
1. Maturity, elder and death ages per species, in data.
2. Founders, generated monsters and risen bodies start at spread ages with the matching stage.
3. One definition of young, used by the routine boost and the life stage.
4. The world-evolution and entity chapters of the Mechanics Bible state the values from data.
5. The age of death varies per body (seeded, about 10 to 15% either side, the range in data).
6. Birth spacing per species is set together with the death rate.

## Out of Scope
The calendar itself (TCK-20261119-THE-CALENDAR-IS-DECLARED-IN-CONFIGURATION-NOT-IN-CODE). Death rates.

## Acceptance Criteria
1. No life-stage boundary or lifespan literal in src.
2. Two species with different values grow up at different ages in one real-kernel run, with a control.
3. Founders of one world do not all reach a stage on the same tick.
4. Litter mates do not die of age on one tick, and the same seed gives the same ages.
5. The first long run records the count of bodies per kind.

## Related Tickets
- TCK-20261118-TEMPORAL-SCALE-AUDIT-CAN-THE-CURRENT-CALENDAR-CARRY-MULTI-GENERATION-RUNS
- TCK-20261127-LIFE-STAGE-AGE-BOUNDARIES-MOVE-TO-DATA (same values, one set; the first step of item 1)
- TCK-20261129-PARENTS-DEFEND-AND-STAY-NEAR-THEIR-YOUNG
- TCK-20260904-TEMPORAL-FANTASY-YEAR-AGING-MIGRATION (the confirmed ages the chosen direction would replace)
- TCK-20261119-THE-CALENDAR-IS-DECLARED-IN-CONFIGURATION-NOT-IN-CODE (holds the calendar and tick tuning constants, not per-species ages)

## Related Docs
docs/brainstorm/2026-12-25-calendar-and-generations.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261118-TEMPORAL-SCALE-AUDIT-CAN-THE-CURRENT-CALENDAR-CARRY-MULTI-GENERATION-RUNS/investigation.md

## Related Code Areas
src/ai/life_stage.py; src/domains/demographics/cohort.py; src/core/state.py (LifecycleComponent); src/systems/world_systems/routine.py

## Assumptions / Open Questions
The first values per species are rpg-designer's, under Implementation Notes.

## Durable state, lifecycle and clocks
age_ticks and life_stage exist; per-species values are content, loaded once.

## Problem
One lifespan serves every species, boundaries are copied by hand, and all founders are adults of age zero.

## Approach
Data first at today's values, then the chosen values.

## Revert Path
Revert the PR.

## Implementation Notes
### Life stages per species: the first values (rpg-designer)

For TCK-20261225-LIFE-STAGES-ARE-DECLARED-PER-SPECIES-AND-FOUNDERS-START-AT-SPREAD-AGES. Owner yes: #1093 8060150857.
**Provisional.** Values chosen to support development; changing one is a data edit. No other rule and no test may depend on an exact value. Basis: content read on main and arithmetic; nothing was run.

#### The table (days; 1 day = 2,400 ticks)

| Species | Adult at | Old at | Dies at (middle) | Death range, ±12% | Founders start at | Birth spacing (today's, unchanged) |
|---|---|---|---|---|---|---|
| human | 20 | 100 | 120 | 106-134 | 20-72 | 5 |
| elf | 30 | 250 | 300 | 264-336 | 30-180 | 5 |
| dwarf | 25 | 170 | 200 | 176-224 | 25-120 | 5 |
| lizardfolk | 15 | 80 | 100 | 88-112 | 15-60 | 5 |
| orc | 15 | 70 | 85 | 75-95 | 15-51 | 5 |
| troll | 25 | 130 | 160 | 141-179 | 25-96 | 5 |
| goblin | 8 | 40 | 50 | 44-56 | 8-30 | 3 |
| wolf | 6 | 36 | 45 | 40-50 | 6-27 | 5 |
| spider | 4 | 20 | 25 | 22-28 | 4-15 | 5 |
| small plant eater | 3 | 16 | 20 | 18-22 | 3-12 | 3 |
| undead, spirit, slime, dragonkin | - | - | none | - | age 0, adult | none |

Declared per species: adult, old, death middle. Shared, once in data: death range 0.12, founder ceiling 0.6, young share 0.2, life pace 1.0.

#### Rules
1. **Death age** is drawn once per body, evenly over the range, from the world seed and the body's id: at world build for founders, at birth for newborns. It fills the body's existing maximum age.
2. **Founders** start between the adult age and 0.6 of the death middle, drawn the same way, stage adult. Nobody starts as a child (nothing feeds children yet) or as an elder (their strength loss would come with the first fights). Any body generated later as an adult follows the same rule.
3. **No old age** for a kind that nothing renews by birth. Such a kind declares no life stages: it is always adult, never young, never old, and its age still counts. Undead rise, so a risen body starts at age 0 and does not inherit the dead body's age. An origin may declare a lifespan later. Store "no old age" as absent, never as a huge number.
4. **Young** means a young adult: from the adult age through the first 0.2 of the adult years (human 20-36, goblin 8-14, wolf 6-12). It gives the exploration boost. A child is a child, not young: its stage already raises exploration by 1.5, and the boost must not come on top.
5. **Loading refuses** a species where adult < old < earliest death does not hold, one that can give birth but declares no life stages, or one whose pregnancy is not shorter than its childhood.
6. The life stage, the elder attribute change and the age bracket all read the same declaration.

#### Test worlds
One world setting, **life pace**, multiplies every age in the table. 1.0 everywhere; 0.3 in a named test world (human 6 / 30 / 36, goblin 2.4 / 12 / 15, plant eater 0.9 / 4.8 / 6). Order between kinds is kept; pregnancy and birth spacing are not scaled. Results from such a world are no evidence about levels, friendship or family.

#### What to expect (say it in the PR)
- **A 3-day daily run sees no death of age, nobody turning old and no newborn growing up.** The oldest founder is still more than 3 days from old in every kind.
- **Fewer bodies explore.** Today every founder counts as young; after this about a third do. This is the largest change in a short run.
- **Long runs can now grow.** Today no newborn ever breeds. With no deaths at all, numbers would double in about 4 days for plant eaters and spiders, 5 for wolves, 8 for goblins and 22 for people. Only food and deaths hold that back; I found no limit on body count during a run. Record the count per kind in the first long run; runaway growth is a finding, not a reason to hold this PR.
- **Goblins outbreed people.** Intended direction, but with today's town deaths it favours goblins.

#### Birth spacing
Left at today's values on purpose: deaths are too high to space births wider, and changing both at once hides which one acted. Review it when a long run shows a kind growing without a stop, or when town deaths after day one fall under about 2% a day. Elves and dwarves are the first to widen: long lives at human spacing give about 27 and 18 children per pair over a full life.

#### Tests (relations, never the values)
- Two species declared with different ages grow up in the declared order, with a control where they are equal.
- Litter mates get different death ages; the same seed gives the same ones; each lies inside the declared range.
- Founders of one world do not reach a stage on one tick; none starts as a child or an elder.
- A species with no life stages never turns old or dies of age.
- Halving the life pace halves every boundary.
- Each loading refusal has a failing case.


### The stage multipliers name goals that do not exist (rpg-implementer-2, read from source, nothing run)

`LifeStageService.get_goal_multipliers` is applied as `mods.life_stage.get(score.kind, 1.0)` to goal scores, and `score.kind` is a `GoalKind`.

| table key | stages | matches a goal kind? |
|---|---|---|
| `social`, `fatigue`, `harvesting` | child, elder | yes |
| `exploration` 1.5 | child | no (`exploration` is a project kind; the goal is `z_adventure_route`) |
| `combat` 0.2 / 0.5 | child, elder | no (the goals are `combat_engage`, `combat_retreat`) |

So children are not held back from fights, nor elders, and a child's exploration is not raised at goal scoring. Rule 4 above relies on that raise. The routine system's young boost does work: it matches the project kind.

**Plan: repair the names, keep the table where it is.** Key it by `GoalKind` members, so a name no goal has cannot be written; `exploration` becomes `ADVENTURE_ROUTE` and `combat` becomes `COMBAT_ENGAGE` (not retreat: the table means "avoid fighting"). A unit test that every key is a goal kind, and a real-kernel row: a child beside an enemy does not take the fight that an equal adult takes. Moving the multipliers to data is not in this ticket. This is a behaviour change of its own (children and elders start avoiding fights), so it can be a separate small PR ahead of the data work.

Beside it, not this ticket: `PersonalityService.get_goal_modifiers` also writes `combat`, `loot`, `trade`, `flee` and `crafting`, none of them a goal kind.

## Test Summary


## Files Changed


## Completion Summary

