---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261225-A-LODGER-THAT-GOT-UP-TO-EAT-DOES-NOT-GO-BACK-TO-ITS-REST
artifact_type: plan
date: 2027-01-02
tags: []
---

# Plan: a broken rest is taken up again

Six tickets, one branch (`rpg-ubuntu-broken-rest`, on top of the hungry batch), one commit per ticket. Rules: rpg-designer, batch B and his answers of 2027-01-02 (below). No new saved field, no random draw, no kind or faction named in `src`; one field is removed.

**In one sentence:** a body that goes to bed stays with its rest until it is rested, and one that got up still tired goes to bed again, in any bed that takes it.

## The rules

1. **Tiredness has one goal, the bed.** The return to town no longer counts sleep debt: the town centre gives no sleep.
2. **A sleeping body keeps its goal** until it is rested (wake line 5) or something wakes it (hunger at the hold of its sleep, a hit). No goal choice is made for it meanwhile.
3. **One restart line of 20.** A rest starts from debt 20, new or taken up again; the number moves from the code to the data beside `rested_debt`. A body that is up with a suspended rest and a debt under 20 ends that rest as COMPLETED at its next decision. Above 20 nothing special: the sleep goal bids as always; if the suspended record has expired by then, a new one starts. So there is no exception to the 200-tick limit on a suspension.
4. **A home is a bed.** The rest goals find the nearest known place that gives a rest and admits the body, by the service its sign shows, as a shop is found by its sale.
5. **A collapse is woken by hunger only from 95**, a chosen sleep from 57 as today; a hit wakes both. What makes a sleep a collapse is `COLLAPSE_FLAG` in the held task (`collapse_update`, `src/engine/sleep_debt.py`), which stands for the whole sleep. A second hold in `interruption_settings.yaml`.
6. **`rest_pressure` goes**, with the branches that read it. They never run, so nothing takes their place.

## Step 1 (one worker run): goals and beds

1. TCK home (`TCK-20261225-NO-REST-GOAL-CHOOSES-A-HOME-SO-AN-INTERRUPTED-REST-AT-HOME-IS-DROPPED`): `known_bed` (`src/ai/goals/ways.py`) selects by `"REST" in seen_state.serves`, as `known_sale_place` does for a sale, and the own-lodging line no longer asks for the kind "inn". `BED_KINDS` (`src/engine/tactical_rest.py`) goes if the sign says the same. Turned round: `test_a_home_is_not_an_inn_and_a_body…` in `test_a_bed_is_chosen_from_known_places.py`. Without coin a body rests on the ground, as today.
2. TCK sleeping body (`TCK-20261213-A-SLEEPING-BODY-DOES-NOT-CHANGE-ITS-PROJECT`): rule 2, one place in the strategic pass, for every kind. Only the choice of a goal is left out; expiry, blockers and what a wake does stay. A collapsed body keeps the goal it had.
3. TCK lodger (`TCK-20261225-A-LODGER-THAT-GOT-UP-TO-EAT-DOES-NOT-GO-BACK-TO-ITS-REST`): rule 1 (`TownScorer`), rule 3 (`SleepScorer`'s literal 20.0 to data; the end under 20 beside `suspension_expiry_update`). `_rested_sleep_ends_fatigue` stays.
   Scenes: human and goblin, inn and home bed, debt 40, hungry, food near: up, eat, asleep again, exactly one COMPLETED rest at the end. Control: debt 15 after the meal: no return, and the rest is over at the next decision.

## Step 2 (one worker run): collapse and the missing sequence

4. TCK both needs (`TCK-20261103-A-CREATURE-WITH-BOTH-NEEDS-PRESSING-NEITHER-SLEEPS-NOR-FEEDS-ENOUGH`): rule 5. Scenes: collapse at hunger 60 sleeps to debt 5, then eats; collapse at hunger 90 is woken at 95 and goes for food; a chosen sleep at hunger 57 gets up, eats and returns. Count, same seeds before and after (urban_political 44, 7,200 ticks; frontier_living_world 45 and crowded_frontier 45, 5,000 ticks): collapses, and bodies starved within a day after a collapse. If the second number rises: stop, rpg-designer hears it before the PR.
5. TCK sequence (`TCK-20261214-NO-TEST-FOLLOWS-A-REST-HERE-PROJECT-THROUGH-SUSPEND-AND-RESUME-TO-A-BED`): a test only. `fatigue_rest_here` suspended, the same project resumes, and is re-pointed to an inn when the body has coin; both kinds (goblin in its rest hours). And the contested branch (`repoint_resting_step`, `_step_at_candidate`) for a rest_here tile, won and lost.

## Step 3 (one worker run): `rest_pressure` goes

6. TCK (`TCK-20261213-REST-PRESSURE-ONLY-FALLS-AND-HAS-NO-FLOOR`): readers, writers and places are listed in investigation.md. Old saves: a row in `REMOVED_FIELDS` (`src/core/checkpoint_schema.py`), also for a saved update record if one can carry it. The event in `src/observability/extraction/vitals.py` is the only reader that runs: say what it reported and what is left of it. Every state hash changes and no behaviour does: pins in a commit of their own, after a comparison of the same run with and without the field left out of the hash.

## Step 4 (planner)

Chapter 4, SURV rules, amendments of divergences 2.115 and 2.267 (its limit 8 goes), ledger rows, wide tests, review, PR.

## Limits to name

Homes have no owner: any person with coin for a bed is admitted and pays; no shipped world has a home. The crowd at the inn's door (urban_political 44) is traced apart.

## Design-fit

Not due: no durable record, shared mechanism or cross-domain seam is added.

## rpg-designer's answers of 2027-01-02

Yes to all four points. Condition on 5: read from something that exists, for the whole sleep. 57 for a chosen sleep corrects his page ("only past its critical line"), since that body eats and goes back to bed.

## Amended 2027-01-02

Rule 5 (a collapse woken by hunger only from 95) is left out, with rpg-designer's yes: no body collapsed twice in the three counted worlds once asking projects stopped filling the project places. The ticket of step 2 closes on that count.
