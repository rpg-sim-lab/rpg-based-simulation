---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261212-SIMQ-SURVIVAL-PILLAR-SCORES-HUNGER-MEALS-AND-NEED-DEATHS
phase: done
date: 2026-12-12
tags: []
---

# Plan: PR C, the SURVIVAL pillar (inspected only; nothing run)

## What the code says today
- scorers/table.py scores by event type only: no payload condition, so body_died cannot be scored by cause.
- scoring_weights.yaml rows carry plain numbers. The weights ticket's step 2 (categories, per-event cap, rate normalisation) has not landed.
- simq_reanchor.reanchor iterates the pillars already in grade_anchors.json, and spread mode refuses a pillar not in it: it cannot add SURVIVAL to the 81 run keys.
- test_grade_regression requires exactly 10 pillars per entry; its comparison loops over the anchor's pillars, so an extra live pillar is ignored there.
- quality_report weights every pillar 1.0 in the overall score, so overall moves wherever SURVIVAL has 3 or more events.

## Commits
1. Optional row condition `when: {payload: <key>, in: [..]}` (schema, TableScorer, tests: match, no match, bad key refused at load).
2. PillarId.SURVIVAL, pillars.yaml entry (scorer: table, min_events 3), default profile weight 1.0, rows below, the five events leave unscored_events, event ledger and contract docs.
3. Gate and E2E event-data reads: deaths by cause and kind, births (adds) by source, meals per body-day, as report-only gate rows from the ledger counters. No validity row added.
4. Report-only goal variety (from the OBS_GOAL_CHOICE_TRACE file when the flag is on; absent otherwise). Reflex-bypass share: see Q4.
5. Anchor ask: separate, after a ruled run (8 seeds, audit_mode, host slot), with the tool change from Q3.

## Proposed rows (the step-2 category numbers, written as plain weights; planner defaults, no tuning)
| event | condition | rule | weight |
|---|---|---|---|
| meal_eaten | none | meal_taken | +1 (routine) |
| hunger_weakened_entered | none | hunger_weakened | -2 (minor_fault) |
| hunger_starving_entered | none | hunger_starving | -2 (minor_fault) |
| starving_ticks_milestone | none | stuck_starving | -8 (fault) |
| body_died | cause in STARVATION, SLEEP_DEPRIVATION, HAZARD | need_death | -8 (fault) |

COMBAT and DEFEAT stay with COMBAT's entity_killed; OLD_AGE is not a survival failure; UNKNOWN stays the gate's job. Shelter pressure: no rows, no lodging or rest event exists yet; biological_state_changed is off in LIGHT and stays unscored (its yaml comment is reworded).

## Questions for rpg-planner
- Q1: categories have not landed. Plain category-valued numbers now (my recommendation, step 2 converts them), or land the categories first?
- Q2: are the rows, causes and weights above right?
- Q3: anchoring needs an add-pillar mode in tools/test_architecture/simq_reanchor.py (testing reviews the method). Recommendation: PR C ships SURVIVAL ungraded by anchors (anchors untouched, 10 per key), and the add-pillar mode plus the 8-seed anchor and the len==10 change go in the next PR with your ruling. Is a live, unanchored pillar that moves the overall score acceptable, or should the profile weight be 0 until anchored?
- Q4: I know of no run-time count of reflex bypasses. Recommendation: leave it out of PR C and file it, unless you name a source.
