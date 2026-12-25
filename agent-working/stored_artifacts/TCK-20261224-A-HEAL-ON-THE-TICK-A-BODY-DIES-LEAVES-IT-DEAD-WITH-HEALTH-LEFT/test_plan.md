---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261224-A-HEAL-ON-THE-TICK-A-BODY-DIES-LEAVES-IT-DEAD-WITH-HEALTH-LEFT
artifact_type: test_plan
date: 2026-12-24
tags: [combat, lifecycle]
---

# test_plan: TCK-20261224-A-HEAL-ON-THE-TICK-A-BODY-DIES-LEAVES-IT-DEAD-WITH-HEALTH-LEFT

| Rule | Test |
|---|---|
| the land takes the last health on a town tile: dead at 0 HP, HAZARD; one health more and the heal lands | kernel scenario, human and wolf, with control |
| every cause (hit, land, hunger, land + hunger, hit + land + hunger) against every heal | unit, 5 x 4, each with a control that has 1 HP more |
| natural healing on the tick of a fatal hit | unit, with control |
| the next hit is judged without the heal | unit |
| no near-death hardening for a body the losses kill | unit, with control |
| a loss that does not name itself | source check over every `hp_delta` writer, and a check that it sees one |
| a heal hides no hit from the death ledger | unit |

## Proof Plan

One real-kernel scenario, default flags, seed 42, through `run_with_control`. The new tests run on the code before the change too; the killed-body cases must fail there and the controls pass.

## Independent review (2026-12-24, of 5f59ba824)
No fault in a body's outcome. 4,000 random one-tick sequences (0 to 4 hits or heals, then land, later heals, hardening, lifecycle and apply, with and without hunger): no body alive at 0 HP, dead by its losses with health left, dead without a record a tick later, or alive after a mid-tick step judged it dead. Not run by the reviewer: a full world of many ticks, a distributed worker run.

| finding | what was done |
|---|---|
| no test failed with the old apply call put back in the actions and movement passes | `test_a_heal_earlier_in_the_tick_does_not_hide_a_killing_hit.py`; fails with the old call |
| attack rows skip a hit beside a larger heal | fixed in `tick_facts.attacks`, tested |
| combat events and `commitment_abandoned` read the net health change | filed: TCK-20261224-A-HEAL-ON-THE-TICK-OF-A-HIT-HIDES-THE-HIT-FROM-THE-EVENT-STREAM |
| the death ledger booked the land before the hit | hits first now, tested |
| the Bible sentence was false for old age | limited to losses; TCK-20261130-AN-OLD-AGE-DEATH-LEAVES-COMBAT-ALIVE-TRUE cited |
| a body whose stored `max_hp` is above its derived one can add unattributed health to the ledger when it dies (built by hand; none of 24 compiled worlds has such a body) | left |
