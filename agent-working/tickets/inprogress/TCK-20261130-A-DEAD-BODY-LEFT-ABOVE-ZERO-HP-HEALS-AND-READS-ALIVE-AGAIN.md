---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261130-A-DEAD-BODY-LEFT-ABOVE-ZERO-HP-HEALS-AND-READS-ALIVE-AGAIN
phase: inprogress
date: 2026-11-30
tags: [combat, lifecycle]
---

# TCK-20261130-A-DEAD-BODY-LEFT-ABOVE-ZERO-HP-HEALS-AND-READS-ALIVE-AGAIN

## Title
A dead body left above 0 hp heals and reads combat.alive True again, with its death record still set

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Filed by rpg-planner on 2026-11-30, HARD (death authority; own ticket by rpg-designer's rule, drafts/rpg-designer-zero-hp-sibling-rulings.md, 3727871d: any body with a death_record reading combat.alive True). REPRODUCED.

- EXECUTED (lane A, main 6d7b8f93c, scripted state, real pipeline; script /mnt/data2/rpg-measure/zero_hp_alive/zero_hp_alive_heal_periods_repro.py e078f02d, out_heal.json; rpg-planner read the verdict):
  - H1 (town tile, hp exactly equal to a lethal hit, the town heal's +1 lands in the same tick): the body is dead (combat.alive False, active False, death record COMBAT) at hp 1. At generation 85 natural healing returns +1, hp 2, and combat.alive is True; active stays False. It repeats about every 96 generations (6 heals and 7 HARD states in 600). Same at max_hp 1000 (30 heals and 31 HARD states in 300).
  - Living controls heal (6 in 600, 30 in 300), so it isn't vacuous. H2 (level-up from its own kill, hp 112 of 100): hp_gain returns 0 at hp >= max, NOT EXERCISED as a heal; class B only (dead with hp > 0).
- Mechanism (inspected): the passive branch runs for an inactive body on the lifecycle cadence (src/engine/apply.py:117), natural_healing.hp_gain refuses only hp <= 0 or full, and the write is alive=(new_hp > 0) (apply.py:137). What it does after is not shown: active stays False, so it doesn't act in the repro.
- The two sources of hp > 0 while dead: the town heal (town_resolution.py:99 reads the tick-start body) and a level-up (evolution.py).

## Scope
1. rpg-designer's ruling: what a dead body may never read, and where the fix lives (the passive branch skips a body with a death record / combat.alive False; and/or the town heal and level-up do not leave a body killed this tick above 0 hp; and whether hp > 0 while dead is itself a defect or class B).
2. Fix by that ruling, with tests on the repro shape, a living control and the hard-law flag from the zero-hp ticket if it covers this state.
3. Count states with a death record and combat.alive True in a gate world if a run is ordered (no run now). Docs, a divergence and parity in the same change.

## Out of Scope
- Any fix before the ruling and the owner's yes.
- The zero-hp ticket (its own fix, separate site).

## Acceptance Criteria
- No applied state has a body with a death record and combat.alive True; tests fail on main.

## Related Tickets
- TCK-20261130-A-BODY-AT-ZERO-HP-STAYS-ALIVE-AND-ACTS-WHEN-TWO-NON-LETHAL-HITS-IN-ONE-TICK-TOGETHER-TAKE-ITS-LAST-HP
- TCK-20261001-RETIRE-HERO-REBIRTH-UNDECLARED-RESURRECTION (done), TCK-20261001-DEFEAT-REBIRTH-CONVERTED-TO-DEATH-BY-PASSIVE-HP-GATE (done, 2.61), TCK-20261011-EVERY-LIVING-KIND-HEALS-NATURALLY-FASTER-AT-REST-ROW-65 (done)
- overlap scan: search_docs (dead body natural healing alive death record): those three are the family; none covers a heal on a body with a death record.

## Related Docs
- docs/simulation/lifecycle_systems_contract.md, docs/guidelines/intentional_divergences.md 2.59, 2.61, docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/zero_hp_alive/out_heal.json

## Related Code Areas
- src/engine/apply.py, src/engine/natural_healing.py, src/engine/town_resolution.py, src/engine/evolution.py

## Assumptions / Open Questions
- Whether a live world reaches it (a body killed exactly at the hit on a town tile, below max hp) is not counted.

## Durable state, lifecycle and clocks
- None new expected.

## Problem
A body that died at hp 1 (a lethal hit that left it at 1, or a same-tick heal) keeps `combat.hp > 0` with `combat.alive False`, `lifecycle.active False` and a death record. The passive branch in `src/engine/apply.py` still runs for an inactive body on the lifecycle cadence, natural healing grants +1 about every 96 generations, and the branch writes `alive=(new_hp > 0)`. The dead body then reads `combat.alive True` with its death record still set. Executed on main 6d7b8f93c by lane A: 6 heals and 7 such states in 600 generations (30 and 31 at max_hp 1000). A second, narrower hole: `patches.py` computes `alive=(new_hp > 0)` when `alive_set` is None, so a bare positive `hp_delta` on a dead body at hp 1 reads alive (DIRECT apply: hp 2, alive True; through `refine` the update never arrives).

## Approach
Owner yes #715 7281007424 item 2, designer ruling drafts/rpg-designer-dead-body-heals-ruling.md, plan text /mnt/data2/rpg-measure/zero_hp_alive/dead_body_heals_plan_text.md (bf3c4662).
(a) `apply.py` passive branch: a body whose `combat.alive` is False gets no heal, no starving drain and no `alive` rewrite; age and the rest of the branch keep running.
(b) `patches.py` CombatPatch: with `alive_set` None, `alive = new_combat.alive and new_hp > 0`; an explicit `alive_set` is untouched. Reachability through refine is NOT shown (two tries did not exercise it, and the living control did not level up); the direct-apply test is the evidence.
(c) `hard_law_monitor.py`: a second law id (a death record with `combat.alive` True) in its own pass over dirty ids BEFORE the inactive skip; kept a separate method from lane A's zero-hp flag.
Not changed: the heal writers (town heal, level-up +20), hp 0 on death, an explicit `alive_set=True`. A dead body with hp > 0 is class B, post-M1.

## Revert Path
Revert the PR: the three guards and the new law id are independent of data and of every pin; no state shape or registry changes.
## Implementation Notes
- 2026-11-30: rpg-designer ruling (drafts/rpg-designer-dead-body-heals-ruling.md): HARD, own branch, after the zero-hp branch, both before item 4 slice 1. Fix: (a) apply.py passive branch: a body with combat.alive False gets no heal, no drain and no alive rewrite; (b) patches.py:430 with alive_set None: alive = stored alive and new_hp > 0, only after a row shows it on main (a bare hp_delta on a dead body at hp 1). hp > 0 while dead is class B, post-M1. A second hard-law id (death record with combat.alive True, checked before the monitor's inactive skip) goes in this branch. Tests, mutants, own job R1-R3 are in the file.
## Test Summary
## Files Changed
## Completion Summary
