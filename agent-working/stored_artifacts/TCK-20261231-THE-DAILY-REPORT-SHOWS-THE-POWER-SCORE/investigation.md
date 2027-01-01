---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261231-THE-DAILY-REPORT-SHOWS-THE-POWER-SCORE
artifact_type: investigation
date: 2027-01-01
tags: [testing]
---

# Investigation

Everything needed is at hand in the step that measures one run (`nightly_batch_metrics.compute`), which has the game's code, the run's event file, its cause record and its final state. The uploaded records do not hold the stats, so the numbers are made there and travel in `summary.json`.

- **Stats at a fight's start:** the event `combat_engagement_started` (one per hit on a body at full health) has both snapshots with health, attack, defence, quickness and graze (since abb16772f9). The attacker is `target_id`, the struck body `entity_id`. Attack and defence are rounded to one decimal; that is good enough here.
- **One fight gives several of these events.** When the struck body hits back at an unhurt attacker, a second one is written. Counting events would count fights twice and call the defender the one who began. Fights must be put together from the blows.
- **Blows, helpers, end:** the cause record has one `attack` row per blow with both ids, and one `death` row with the killer. In batch 53050047176 the blows of a pair, parted where no blow fell for more than 100 ticks, give 778 fights; 308 of them are one against one and end with one killing the other, 302 are one against one without a death. With 50 or 200 ticks the 308 become 313 or 303, so the choice matters little. 100 is the value of the earlier hand counts.
- So table 2 does not need TCK-20261228-A-FIGHT-RECORDS-WHY-IT-STARTED-AND-HOW-IT-ENDED.
- **Stats at the end:** the final state holds the bodies with their final stats.
- **Not every fight can be judged:** the event exists only when the struck body was at full health. The report says how many fights were judged.
- **The formula** is in `tools/rpg_measure/power_score/first_test_result.yaml` with its weights and scale; the product is the same as `fit.FORMULAS["product"]`.
