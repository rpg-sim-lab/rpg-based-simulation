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
The options below assume H1. Each is labelled with the kind of change it needs. No fix is pre-judged; the owner chooses.

| option | what | kind of change | notes |
|---|---|---|---|
| O1 | Urban is information only for the level-3 band until this ticket's fix lands; the band is judged on crowded and frontier | bar change (pre-registered for the next read, never applied retroactively) | the designer's §2 suggestion; worded to match lane A's fight-XP plan, which proposes the same bar to the owner; no sim change |
| O2 | Give urban a steady hostile supply: a module that brings bandits back (an authored arrival or lair rule) | world data, if an arrival or lair rule already exists in content that urban can reference; a code change if none fits | needs checking which arrival or lair mechanics exist and are gate-safe; changes urban's gate baseline, so it needs a rebaseline ask |
| O3 | More initial hostiles in urban (raise the bandit count, or add a wild or creature module) | world data | lengthens the burst but does not sustain it; also changes the baseline |
| O4 | Town-side conflict (brawls, crime, guards against offenders) | code: new mechanics | a design question for rpg-designer; out of this ticket |

## What a measurement would add and its cost
- **Step A** settles H1 against H2 from outputs we already have, in seconds, with no simulation.
- **Step B** is needed only if a bandit survives untouched. It costs about 17 minutes of host time for 5 cells.
- **No run is needed for O1.** Options O2 and O3 would each need their own measured ticket, with a works/doesn't signal and a revert path.

## Guards
- No `src/`, `data/` or test change on this branch.
- The kit lives on evidence/urban-fights-kit only.
- Output files go under /mnt/data2/rpg-measure/urbanfights/.
- I delete nothing: the scratch __pycache__ goes on rpg-planner's delete list.
