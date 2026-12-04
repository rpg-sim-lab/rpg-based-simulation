---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261204-URBAN-GATE-WORLDS-HAVE-TOO-FEW-FIGHTS-FOR-ANY-BODY-TO-REACH-LEVEL-3
artifact_type: plan
tags: [progression]
---

# Plan: why urban_political's fighting is a short early burst

Draft at main af27dfe22. This is an investigation only: no src change, no value change, no world-data change. Every run gets its own S9, and every host job waits for rpg-planner's HOST GO and runs alone through busy_gate.

## Step A: read the i1 outputs (S9 asked; seconds; no simulation)
- **Kit:** evidence/urban-fights-kit 287782d96, tools/rpg_measure/urban_fights_i1_timeline.py (sha256 fc191e89).
- **Input:** the 15 i1 cell JSONs. The script writes nothing, and its output goes to /mnt/data2/rpg-measure/urbanfights/i1_timeline.out.
- **Decides H1 vs H2/H3** (see investigation.md). Pre-registered reading, per urban cell:
  - **H1 shown:** the top struck ids are within 14-17 (the bandits), every bandit that fought is gone before the cell's last blow, and the blows at or after t1200 are ≤ 5% of the cell's blows.
  - **H2 open:** a bandit id is alive at the end AND its last own blow is before t1200.
  - **H3 present:** any non-bandit id is among the top 3 struck.
- **Comparison rows:** the crowded and frontier cells give the same rows, so we can see whether their fighting continues past t1200.
- **Next step depends on the reading:** if H1 holds in all 5 urban cells, I skip Step B and go to Step C.

## Step B (only if H2 is open): one measured urban run per open cell
- **What it measures:** per tick, the alive bandits, their region, the nearest town body's distance, and whether `attack_allowed` holds for that pair. This is the same read-only spy pattern as the levelling kit; it adds a new kit file, which goes to rpg-planner and needs its own S9.
- **Cost (ARITHMETIC):** i1 shows wall time of about 209 s per urban cell for 5000 ticks (s42 `wall_s_per_tick.total` 208.7). So at most 5 cells is about 17-18 minutes, plus the spy overhead.

## Step C: report a cause and options to rpg-designer and the owner (AC1, AC2)
The cause is shown (investigation.md, Step A and Step B results): H1 in every urban cell, plus H2 as separation in s43 and s45. Each option is labelled with the kind of change it needs. No fix is pre-judged; the owner chooses.

| option | what | kind of change | notes |
|---|---|---|---|
| O1 | Urban is information only for the level-3 band until this ticket's fix lands; the band is judged on crowded and frontier | bar change (pre-registered for the next read, never retroactive) | the designer's §2 suggestion; worded to match lane A's fight-XP plan; no sim change |
| O2 | A steady hostile supply for urban (bandits that return over time) | **behaviour (code)**: no mechanism exists to use from data | INSPECTED: the world-clock raid is retired (divergence 2.64) and the camp-triggered raid is retired (owner D70; src/world/raid.py notes). Raids may return only as a declared feature with a settlement Place target, which is new work and needs an owner decision |
| O3 | More initial hostiles in urban (a larger bandit group, or a creature module such as the goblin, wolf or spider modules the other gate worlds use) | **world data** | lengthens the opening burst, but by H1 it does not sustain fighting; changes urban's gate baseline, so it needs a rebaseline ask |
| O4 | Town-side conflict (brawls, crime, guards against offenders) | **behaviour (code)**: new mechanics | a design question for rpg-designer; out of this ticket |
| O5 | Bring the road bandit and the town together: a guard patrol of bandit_road, or a raiding goal that brings a road bandit back toward the towns | **behaviour (code)**: a patrol hook exists but nothing produces it | INSPECTED: `RoutineService.get_role_utility_boost` boosts a GUARD's `PATROLLING` project (src/systems/world_systems/routine.py:144), but no code creates a PATROLLING project (grep of src). The adventure HUNT_WEAK_ENEMY route gets a guard boost under DEFEND_BORDER (src/domains/adventure/scoring.py:193), but it needs a known enemy, and the bandit sits 45-70 tiles away, out of perception. **Flag:** the road's only town-side bodies, the 2 caravan guards and 2 merchants on bandit_road, are gone by t5 (guards) and by about t35-170 (merchants) in nearly every cell (separate ticket TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION). Fixing that ticket alone may put town bodies back on the road near the bandit, so it should be measured before any O5 code |

## What a measurement would add and its cost
- **Step A** settles H1 against H2 from outputs we already have, in seconds, with no simulation.
- **Step B** was needed (H2 open in s43 and s45). It ran for those 2 cells in about 7 minutes, guard matched (S9 #1045 7405868033).
- **No run is needed for O1.** Options O2 and O3 would each need their own measured ticket, with a works/doesn't signal and a revert path.

## Guards
- No `src/`, `data/` or test change on this branch.
- The kit lives on evidence/urban-fights-kit only.
- Output files go under /mnt/data2/rpg-measure/urbanfights/.
- I delete nothing: the scratch __pycache__ goes on rpg-planner's delete list.
