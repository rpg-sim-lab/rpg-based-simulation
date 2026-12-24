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
- (Done 2026-12-24, see the design ruling below.) A design read (rpg-designer) on the intended drain scale and cadence against body HP, e.g. per day or per N ticks, or a smaller per-tick scale, with every value in data/.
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

### Five more cases, 2026-12-23 (rpg-planner-ubuntu, from the R3b trace)
rpg-planner's label: a known defect on main, not caused by R3b. crowded_frontier, 7,200 ticks, GitHub run 51226724297 at 3b57a3401. All are town_council humans who die of NATURAL_TERRAIN in the forest `goblin_camp`, at 30 HP per tick near the end.

| seed | body | tick | why it stood there |
|---|---|---|---|
| 44 | 5 | 1855 | follows its group leader, body 1 |
| 44 | 1 | 1856 | its goal lies west; the tactical reposition steps east |
| 45 | 9 | 4875 | chases body 39 |
| 45 | 10 | 4883 | chases body 39 |
| 49 | 7 | 4992 | chases body 34 |

Seed 43 body 10 (tick 329) dies the same way on main too. Rate: 4 of 8 seeds at that commit, 2 of 16 on main. Fight, follow and reposition steps do not weigh the ground they step on, so a smaller drain alone would not stop them from walking in.

### Design ruling, 2026-12-24 (rpg-designer, asked by rpg-planner; permission: owner #1093 8016021588)
The times below are arithmetic, nothing was run. Work starts only after the due-goal-pass fix and guild join C have merged, and lands before the combined SimQ re-pin, as its own PR with the owner's merge. No tuning loop: if the measurement is a surprise, the counts go to rpg-designer before D changes.

- **Shape**: the loss is a share of `max_hp`. r = level x (1 + calamity) x 1.5 if MIASMA x max_hp / D HP per tick; HP lost on tick t = floor((t + 1) x r) - floor(t x r), with t = world tick + entity id. No new state; the world tick, not the life-due ordinal. Do not round a period per HP as starvation does.
- **D = 1200 ticks** (12 hours at level 1.0 before healing), one value in `data/`, load check D > 0. No authored level changes. `near_forest` stays 0.0 and `bandit_road` stays 0.
- **Natural healing keeps running.** Time to death from full health: 1 / (level/D - 1/9600) ticks awake, 1 / (level/D - 1/4800) resting.

| level | awake | resting |
|---|---|---|
| 1.0 | 1371 | 1600 |
| 2.0 | 640 | 686 |
| 3.0 | 417 | 436 |
| 4.0 | 310 | 320 |

- **Side effect to state in the Bible**: levels up to 0.125 are out-healed by an awake, unweakened body; the old cut to zero below level 0.1 goes away (trauma growth raises levels in 0.01 steps).

**Docs that change in the same PR**
- Bible ch05 Hazard Impacts and ENV-08: the "smallest nonzero level kills" sentences become false. The ENV-08 rule text stands and now reads as staying there, not as a short visit.
- Divergence 2.92: a dated note, value not reopened. Divergence 2.30: a pointer to the new entry. A new divergence entry. WORLD-029 and WORLD-060 (both P0): new evidence.

**Tests**
- New: time to death per level 1.0 to 4.0, for a small and a large `max_hp`, within 5% of the formula; an enduring faction takes 0; the D > 0 load check.
- SPC-S16 control arm (`test_near_wild_is_survivable_deep_wild_is_not.py`): restated, not loosened. The same worker walks into `deep_forest` and stays; it dies of HAZARD inside it within the computed time. New arm: a there-and-back visit costs health and does not kill a healthy body. The scenario text changes the same way.
- `test_calamity_intensity_scales_regional_drain.py`: restated as the total over a window, same (1 + calamity) scaling.

**PR body and merge ask**
- Deep land now kills by staying (3 to 14 hours), not on contact.
- Some deaths move from HAZARD to combat or hunger, and townspeople can gather in deep land.
- Count HAZARD deaths whose last task was REST or SLEEP; if that is common it is its own ticket.
- The SimQ world-dynamics pillar is expected to move (`hazard_drain_applied` fires less often).
