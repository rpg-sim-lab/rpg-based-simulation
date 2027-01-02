---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261225-A-LODGER-THAT-GOT-UP-TO-EAT-DOES-NOT-GO-BACK-TO-ITS-REST
artifact_type: investigation
date: 2027-01-02
tags: []
---

# Investigation

1. LODGER (TCK-20261225-A-LODGER-THAT-GOT-UP-TO-EAT-DOES-NOT-GO-BACK-TO-ITS-REST): PARTLY. R, inn bed, debt 40, 30 gold: human eats t11, fatigue t20, lodged t30; goblin by day eats t11, town_return t20, rest SUSPENSION_EXPIRED t220, bed t530 at debt 65. Cause: off-hours fatigue x0.6 = 23.7 against town 25.6; TownScorer counts sleep debt (scorers.py:244). Second fault, both kinds: asleep at debt 13-27, hunger 21-32 takes the goal, the rest is suspended; `_rested_sleep_ends_fatigue` (engine/pipeline_phases/actions.py:137) completes only a current ACTIVE rest. Patch tried (R): no debt in TownScorer; a suspended fatigue record of an awake body under 20 becomes COMPLETED, above 20 it does not expire (beside suspension_expiry_update, intelligence.py:989). Works, debt-15 control does not return. Worlds move. Tests: test_suspension_expiry, town goal tests.
2. NO HOME (TCK-20261225-NO-REST-GOAL-CHOOSES-A-HOME-SO-AN-INTERRUPTED-REST-AT-HOME-IS-DROPPED): STILL. known_bed names "inn" (ai/goals/ways.py:63,68); sleep, recover, adventure-recover use it. Change: pick by "REST" in seen_state.serves, as known_sale_place; drop BED_KINDS (engine/tactical_rest.py:47). R patch: both return t60, pay 10, end COMPLETED; 0 gold rests on the ground. Turns test_a_home_is_not_an_inn_and_a_body.. in test_a_bed_is_chosen_from_known_places.py. 24 worlds compile with 0 homes: nothing moves. Homes have no owner (limit).
3. BOTH NEEDS (TCK-20261103-A-CREATURE-WITH-BOTH-NEEDS-PRESSING-NEITHER-SLEEPS-NOR-FEEDS-ENOUGH): PARTLY. Alone at 90/90: 0 collapses, at 97/97 1-2. Worlds: urban_political 44 7200 t: 9 (two bodies; was 463), crowded_frontier 45: 0, frontier_living_world 45: 9 (a spider 7). Body 23: 6 collapses t6058-6218. Cause A: a collapse is woken by hunger 57 (interruption_settings.yaml holds.sleep; engine/interruption.py:43). Change: own `collapse` hold 95 in data. Cause B: crowd at the inn door, being traced. Tests: test_a_hungry_sleeper_gets_up_to_eat.
4. REST_PRESSURE (TCK-20261213-REST-PRESSURE-ONLY-FALLS-AND-HAS-NO-FLOOR): STILL, max 0, min -70,620. Writers core_actions.py:158,172, patches.py:143, state.py:137,149, update_models/body.py, builder.py:582,592. Dead readers routine.py:47, work_queue.py:133, perception.py:87, semantic_entity_index.py:175. LIVE reader observability/extraction/vitals.py:47-63 (payload, maybe events). Also tools/rpg_measure/subject_trace_spy.py, ~12 test files, docs (substrate.yaml:4303, infrastructure.yaml:11878, survival-needs.md:50,224, state.md:28, entities.md:51, performance_contract.md:150, divergences :2935, event coverage :408). Checkpoint: REMOVED_FIELDS row (checkpoint_schema.py:25); check saved update records. Every state hash changes, behaviour not: own commit for the pins.
5. NO SEQUENCE TEST (TCK-20261214-NO-TEST-FOLLOWS-A-REST-HERE-PROJECT-THROUGH-SUSPEND-AND-RESUME-TO-A-BED): gap, no defect. R human: rest_here, suspended, eats, same record resumes, re-pointed to the inn when it gets gold. Objective id changes (fatigue_rest_here -> fatigue_20003), project id stays. Names now repoint_resting_step, _step_at_candidate. Missing: contested branch for the rest_here tile.
Mine: restart line 20 (literal scorers.py:162) into data beside rested_debt.

## Rulings rpg-designer 2027-01-02
Yes to all four. 1 town goal without sleep debt. 2 a sleeping body keeps its rest goal until wake line 5 or a real wake (limit 8 of divergence 2.267); fold TCK-20261213-A-SLEEPING-BODY-DOES-NOT-CHANGE-ITS-PROJECT or say why not. 3 57 wakes a chosen sleep, 95 a collapse; a hit wakes both; amendment of 2.115 and 2.267, second hold value in interruption_settings.yaml. CONDITION: what makes a sleep a collapse is read from something that exists (how the held sleep began), holds the whole sleep; if it needs a new saved field STOP and tell him. Scene: collapse at hunger 60 sleeps to debt 5 then eats; at 90 is woken at 95 and goes for food; chosen sleep at 57 gets up, eats, returns. COUNT in the runs: starved within a day after a collapse, before and after; if it rises tell him before the PR. 4 under 20 once up: done at the next decision. Crowd: send him the cause before choosing a rule.
