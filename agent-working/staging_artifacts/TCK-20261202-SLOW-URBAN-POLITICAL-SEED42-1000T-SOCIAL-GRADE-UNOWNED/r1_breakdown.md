# SOCIAL per-rule breakdown, A vs B

- A: /data/vboxuser/social-score-breakdown-r1/r1/trees/6021160c4655838c080f67e9b539f9352d5a8e3f (run urban_political_42_1000_79647_b084c60d)
- B: /data/vboxuser/social-score-breakdown-r1/r1/trees/183db2e9cc19e61a0fabcae2821554838c6b4445 (run urban_political_42_1000_80152_6bb2e0fb)

## Positive control

- A own: PASS []
- B own: PASS []
- A: normalized_score 42.107604 vs expected 42.108: PASS
- B: normalized_score 31.599000 vs expected 31.599: PASS

## Normaliser

| | A | B |
|---|---|---|
| raw_score | 29349.000 | 31599.000 |
| event_count | 7806 | 8416 |
| negative_count | 171 | 158 |
| last_event_tick | 697 | 1000 |
| tick | 1000 | 1000 |
| denominator | 697 | 1000 |
| normalized_score | 42.108 | 31.599 |
| grade | S | S |
| add() returned False | 0 | 0 |
| scorer errors | {} | {} |
| tree changed paths | 0 | 0 |

## Per tag

| tag | A count | A sum | A share | A first-last | B count | B sum | B share | B first-last | B - A sum | event types (A / B) |
|---|---|---|---|---|---|---|---|---|---|---|
| contract_broken | 0 | 0.000 | 0.000 | --- | 0 | 0.000 | 0.000 | --- | 0.000 | {} / {} |
| contract_complete | 207 | 1242.000 | 0.042 | 104-697 | 274 | 1644.000 | 0.052 | 104-1000 | 402.000 | {'contract_completed': 207} / {'contract_completed': 274} |
| contract_honored | 610 | 1830.000 | 0.062 | 28-671 | 857 | 2571.000 | 0.081 | 28-1000 | 741.000 | {'contract_milestone_completed': 610} / {'contract_milestone_completed': 857} |
| cooperation_active | 6447 | 25788.000 | 0.879 | 3-697 | 6682 | 26728.000 | 0.846 | 3-1000 | 940.000 | {'cooperation_event': 6447} / {'cooperation_event': 6682} |
| cooperation_dormant | 0 | 0.000 | 0.000 | --- | 0 | 0.000 | 0.000 | --- | 0.000 | {} / {} |
| grief_urgency | 0 | 0.000 | 0.000 | --- | 0 | 0.000 | 0.000 | --- | 0.000 | {} / {} |
| group_enforcement | 82 | 82.000 | 0.003 | 56-697 | 76 | 76.000 | 0.002 | 56-953 | -6.000 | {'group_expelled': 82} / {'group_expelled': 76} |
| group_forming | 82 | 164.000 | 0.006 | 5-598 | 78 | 156.000 | 0.005 | 5-933 | -8.000 | {'group_joined': 82} / {'group_joined': 78} |
| negotiation_active | 207 | 414.000 | 0.014 | 4-597 | 290 | 580.000 | 0.018 | 4-932 | 166.000 | {'contract_offer_accepted': 207} / {'contract_offer_accepted': 290} |
| nemesis_relation | 0 | 0.000 | 0.000 | --- | 0 | 0.000 | 0.000 | --- | 0.000 | {} / {} |
| offer_dead | 171 | -171.000 | -0.006 | 15-608 | 158 | -158.000 | -0.005 | 15-989 | 13.000 | {'contract_expired_offer': 171} / {'contract_expired_offer': 158} |
| relationship_depth | 0 | 0.000 | 0.000 | --- | 1 | 2.000 | 0.000 | 446-446 | 2.000 | {} / {'social_memory_created': 1} |
| reputation_flat | 0 | 0.000 | 0.000 | --- | 0 | 0.000 | 0.000 | --- | 0.000 | {} / {} |
| reputation_shifting | 0 | 0.000 | 0.000 | --- | 0 | 0.000 | 0.000 | --- | 0.000 | {} / {} |

## Raw counts, engine event names

| event type | A | B | B - A |
|---|---|---|---|
| contract_offer_created | 378 | 448 | +70 |
| contract_offer_accepted | 207 | 290 | +83 |
| contract_expired_offer | 171 | 158 | -13 |
| contract_milestone_completed | 610 | 857 | +247 |
| contract_completed | 207 | 274 | +67 |
| contract_lapsed | 0 | 0 | +0 |
| combat_damage | 11 | 10 | -1 |
| combat_engagement_ended | 41 | 23 | -18 |
| combat_engagement_started | 32 | 23 | -9 |
| combat_initiated | 32 | 23 | -9 |
| combat_resolved | 14 | 10 | -4 |
| death_ledger_live | 1 | 1 | +0 |
| death_ledger_tally | 1 | 1 | +0 |
| entity_killed | 10 | 9 | -1 |
| group_expelled | 82 | 76 | -6 |
| level_up | 12 | 3 | -9 |
| near_death_survival | 14 | 13 | -1 |
| skill_unlocked | 2 | 0 | -2 |
| xp_granted | 35 | 31 | -4 |

## Raw counts, as the hub scores them (after translation)

| event type | A | B | B - A |
|---|---|---|---|
| contract_offer_created | 378 | 448 | +70 |
| contract_offer_accepted | 207 | 290 | +83 |
| contract_expired_offer | 171 | 158 | -13 |
| contract_milestone_completed | 610 | 857 | +247 |
| contract_completed | 207 | 274 | +67 |
| contract_lapsed | 0 | 0 | +0 |
| combat_damage | 11 | 10 | -1 |
| combat_engagement_ended | 41 | 23 | -18 |
| combat_engagement_started | 32 | 23 | -9 |
| combat_initiated | 32 | 23 | -9 |
| combat_resolved | 14 | 10 | -4 |
| death_ledger_live | 1 | 1 | +0 |
| death_ledger_tally | 1 | 1 | +0 |
| entity_killed | 10 | 9 | -1 |
| group_expelled | 82 | 76 | -6 |
| level_up | 12 | 3 | -9 |
| near_death_survival | 14 | 13 | -1 |
| skill_unlocked | 2 | 0 | -2 |
| xp_granted | 35 | 31 | -4 |

## Largest moves (|B - A| summed delta, raw points; no cause stated)

1. cooperation_active: +940.000
2. contract_honored: +741.000
3. contract_complete: +402.000

## When the arms part (bins of the largest moves)

**cooperation_active**, per 100-tick bin (count A / B; summed delta B - A)

| bin | A | B | B - A delta |
|---|---|---|---|
| 0 | 745 | 745 | +0.000 |
| 100 | 947 | 947 | +0.000 |
| 200 | 1693 | 1480 | -852.000 |
| 300 | 1528 | 1249 | -1116.000 |
| 400 | 1141 | 573 | -2272.000 |
| 500 | 197 | 564 | +1468.000 |
| 600 | 196 | 402 | +824.000 |
| 700 | 0 | 255 | +1020.000 |
| 800 | 0 | 189 | +756.000 |
| 900 | 0 | 276 | +1104.000 |
| 1000 | 0 | 2 | +8.000 |

**contract_honored**, per 100-tick bin (count A / B; summed delta B - A)

| bin | A | B | B - A delta |
|---|---|---|---|
| 0 | 75 | 75 | +0.000 |
| 100 | 104 | 104 | +0.000 |
| 200 | 142 | 122 | -60.000 |
| 300 | 166 | 56 | -330.000 |
| 400 | 57 | 14 | -129.000 |
| 500 | 63 | 186 | +369.000 |
| 600 | 3 | 32 | +87.000 |
| 700 | 0 | 53 | +159.000 |
| 800 | 0 | 106 | +318.000 |
| 900 | 0 | 108 | +324.000 |
| 1000 | 0 | 1 | +3.000 |

**contract_complete**, per 100-tick bin (count A / B; summed delta B - A)

| bin | A | B | B - A delta |
|---|---|---|---|
| 100 | 46 | 46 | +0.000 |
| 200 | 27 | 27 | +0.000 |
| 300 | 69 | 44 | -150.000 |
| 400 | 43 | 7 | -216.000 |
| 500 | 12 | 34 | +132.000 |
| 600 | 10 | 35 | +150.000 |
| 700 | 0 | 15 | +90.000 |
| 800 | 0 | 25 | +150.000 |
| 900 | 0 | 40 | +240.000 |
| 1000 | 0 | 1 | +6.000 |

