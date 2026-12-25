---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261225-COUNT-THE-WINNING-GOAL-AND-TIME-SAVED-MOMENTS-BEFORE-AMBITIONS
artifact_type: report
tags: []
date: 2026-12-25
phase: open
---

# Goal baseline tables, both worlds

## Goal baseline: sandbox_world seed 42, 7200 ticks, 316a69d82
Trace rows written 7613, dropped 0. Same final hash with trace and counters off: True.

### human
Goal competitions: 33. No candidate above zero (own row, not counted as under a threshold): 0.0% (0/33). No winner: 0.0% (0/33).

| winner | passes | winning score |
|---|---|---|
| z_adventure_route | 18 | n=18 p10=19.2 median=31.0 mean=27.6 p90=31.0 |
| hunger | 13 | n=13 p10=21.7 median=26.7 mean=26.7 p90=31.7 |
| occupation_change | 2 | n=2 p10=75.9 median=78.6 mean=78.6 p90=81.3 |

| best candidate under | passes | bodies: any pass | bodies: median pass | bodies: every pass |
|---|---|---|---|---|
| 25 | 30.3% (10/33) | 100.0% (1/1) | 0.0% (0/1) | 0.0% (0/1) |
| 50 | 93.9% (31/33) | 100.0% (1/1) | 100.0% (1/1) | 0.0% (0/1) |

Gap best to second: n=33 p10=4.6 median=5.9 mean=8.2 p90=6.3; passes with one candidate only: 0.

### human/blacksmith
Goal competitions: 361. No candidate above zero (own row, not counted as under a threshold): 0.0% (0/361). No winner: 0.0% (0/361).

| winner | passes | winning score |
|---|---|---|
| town_return | 127 | n=127 p10=27.7 median=58.7 mean=55.8 p90=77.9 |
| fatigue | 89 | n=89 p10=25.9 median=35.4 mean=36.7 p90=49.2 |
| reach_location | 57 | n=57 p10=32.5 median=32.5 mean=32.5 p90=32.5 |
| hunger | 42 | n=42 p10=37.5 median=45.0 mean=49.2 p90=64.1 |
| resolve_blocker | 36 | n=36 p10=19.2 median=96.1 mean=78.0 p90=96.1 |
| guild | 5 | n=5 p10=5.0 median=5.0 mean=9.0 p90=25.0 |
| recover | 3 | n=3 p10=21.2 median=26.8 mean=27.6 p90=34.8 |
| combat_engage | 2 | n=2 p10=100.9 median=102.1 mean=102.1 p90=103.3 |

| best candidate under | passes | bodies: any pass | bodies: median pass | bodies: every pass |
|---|---|---|---|---|
| 25 | 8.0% (29/361) | 100.0% (1/1) | 0.0% (0/1) | 0.0% (0/1) |
| 50 | 59.8% (216/361) | 100.0% (1/1) | 100.0% (1/1) | 0.0% (0/1) |

Gap best to second: n=361 p10=1.1 median=10.6 mean=13.2 p90=31.1; passes with one candidate only: 0.

### human/guard
Goal competitions: 1105. No candidate above zero (own row, not counted as under a threshold): 0.0% (0/1105). No winner: 0.2% (2/1105).

| winner | passes | winning score |
|---|---|---|
| resolve_blocker | 394 | n=394 p10=68.6 median=91.4 mean=85.4 p90=95.0 |
| fatigue | 280 | n=280 p10=48.9 median=73.0 mean=82.5 p90=145.4 |
| hunger | 233 | n=233 p10=38.5 median=89.6 mean=87.9 p90=134.6 |
| town_return | 69 | n=69 p10=30.3 median=45.3 mean=45.1 p90=61.3 |
| guild | 66 | n=66 p10=5.0 median=5.0 mean=9.8 p90=25.0 |
| recover | 27 | n=27 p10=28.4 median=38.4 mean=36.2 p90=40.0 |
| combat_engage | 15 | n=15 p10=100.8 median=125.6 mean=121.0 p90=135.4 |
| harvesting | 10 | n=10 p10=18.1 median=23.7 mean=21.3 p90=25.3 |
| reach_location | 9 | n=9 p10=32.5 median=32.5 mean=32.5 p90=32.5 |

| best candidate under | passes | bodies: any pass | bodies: median pass | bodies: every pass |
|---|---|---|---|---|
| 25 | 7.4% (82/1105) | 100.0% (3/3) | 0.0% (0/3) | 0.0% (0/3) |
| 50 | 22.9% (253/1105) | 100.0% (3/3) | 0.0% (0/3) | 0.0% (0/3) |

Gap best to second: n=1105 p10=2.5 median=23.3 mean=30.2 p90=65.3; passes with one candidate only: 0.

### human/merchant
Goal competitions: 364. No candidate above zero (own row, not counted as under a threshold): 0.0% (0/364). No winner: 0.0% (0/364).

| winner | passes | winning score |
|---|---|---|
| town_return | 89 | n=89 p10=41.7 median=51.7 mean=52.6 p90=64.0 |
| fatigue | 84 | n=84 p10=23.6 median=43.7 mean=42.5 p90=58.8 |
| resolve_blocker | 60 | n=60 p10=40.8 median=101.9 mean=86.2 p90=101.9 |
| hunger | 48 | n=48 p10=23.9 median=46.5 mean=45.1 p90=56.5 |
| reach_location | 35 | n=35 p10=32.5 median=32.5 mean=32.5 p90=32.5 |
| recover | 22 | n=22 p10=24.8 median=40.0 mean=36.8 p90=40.0 |
| guild | 14 | n=14 p10=5.0 median=5.0 mean=7.6 p90=22.8 |
| harvesting | 6 | n=6 p10=5.4 median=5.4 mean=5.4 p90=5.4 |
| combat_engage | 6 | n=6 p10=70.0 median=83.9 mean=79.7 p90=83.9 |

| best candidate under | passes | bodies: any pass | bodies: median pass | bodies: every pass |
|---|---|---|---|---|
| 25 | 12.9% (47/364) | 100.0% (1/1) | 0.0% (0/1) | 0.0% (0/1) |
| 50 | 56.9% (207/364) | 100.0% (1/1) | 100.0% (1/1) | 0.0% (0/1) |

Gap best to second: n=364 p10=1.6 median=10.0 mean=16.6 p90=47.3; passes with one candidate only: 0.

### human/worker
Goal competitions: 2656. No candidate above zero (own row, not counted as under a threshold): 0.0% (0/2656). No winner: 0.0% (0/2656).

| winner | passes | winning score |
|---|---|---|
| resolve_blocker | 801 | n=801 p10=20.8 median=92.8 mean=81.9 p90=103.8 |
| hunger | 785 | n=785 p10=28.9 median=58.1 mean=73.9 p90=142.4 |
| fatigue | 575 | n=575 p10=36.0 median=72.5 mean=82.7 p90=146.3 |
| town_return | 220 | n=220 p10=31.1 median=48.2 mean=47.5 p90=62.4 |
| harvesting | 116 | n=116 p10=10.9 median=41.1 mean=51.6 p90=93.9 |
| combat_engage | 53 | n=53 p10=102.4 median=123.0 mean=116.5 p90=128.0 |
| guild | 43 | n=43 p10=5.0 median=5.0 mean=8.1 p90=22.3 |
| recover | 34 | n=34 p10=22.4 median=30.0 mean=31.2 p90=40.0 |
| region_stabilization | 19 | n=19 p10=97.2 median=100.0 mean=98.8 p90=100.0 |
| reach_location | 9 | n=9 p10=32.5 median=32.5 mean=32.5 p90=32.5 |
| defeat_enemy | 1 | n=1 p10=32.5 median=32.5 mean=32.5 p90=32.5 |

| best candidate under | passes | bodies: any pass | bodies: median pass | bodies: every pass |
|---|---|---|---|---|
| 25 | 9.3% (246/2656) | 100.0% (8/8) | 0.0% (0/8) | 0.0% (0/8) |
| 50 | 31.4% (835/2656) | 100.0% (8/8) | 12.5% (1/8) | 0.0% (0/8) |

Gap best to second: n=2656 p10=2.1 median=18.8 mean=28.8 p90=64.8; passes with one candidate only: 0.

### small_plant_eater/wild_creature
Goal competitions: 870. No candidate above zero (own row, not counted as under a threshold): 0.0% (0/870). No winner: 7.7% (67/870).

| winner | passes | winning score |
|---|---|---|
| hunger | 372 | n=372 p10=29.7 median=43.7 mean=44.1 p90=56.0 |
| resolve_blocker | 211 | n=211 p10=53.9 median=80.8 mean=79.8 p90=98.5 |
| fatigue | 96 | n=96 p10=30.9 median=39.9 mean=44.3 p90=55.5 |
| harvesting | 57 | n=57 p10=54.0 median=64.9 mean=62.7 p90=71.1 |
| reach_location | 51 | n=51 p10=32.5 median=32.5 mean=32.5 p90=32.5 |
| recover | 8 | n=8 p10=40.0 median=42.1 mean=44.0 p90=51.5 |
| region_stabilization | 8 | n=8 p10=94.3 median=99.9 mean=97.7 p90=100.0 |

| best candidate under | passes | bodies: any pass | bodies: median pass | bodies: every pass |
|---|---|---|---|---|
| 25 | 8.5% (74/870) | 100.0% (6/6) | 0.0% (0/6) | 0.0% (0/6) |
| 50 | 56.1% (488/870) | 100.0% (6/6) | 66.7% (4/6) | 0.0% (0/6) |

Gap best to second: n=869 p10=2.3 median=13.0 mean=18.1 p90=46.1; passes with one candidate only: 1.

### wolf/alpha
Goal competitions: 457. No candidate above zero (own row, not counted as under a threshold): 0.0% (0/457). No winner: 0.0% (0/457).

| winner | passes | winning score |
|---|---|---|
| hunger | 310 | n=310 p10=140.2 median=160.0 mean=150.1 p90=160.0 |
| region_stabilization | 114 | n=114 p10=45.1 median=100.0 mean=89.0 p90=100.0 |
| fatigue | 28 | n=28 p10=23.4 median=32.7 mean=39.3 p90=44.5 |
| combat_engage | 5 | n=5 p10=103.4 median=103.6 mean=103.7 p90=103.9 |

| best candidate under | passes | bodies: any pass | bodies: median pass | bodies: every pass |
|---|---|---|---|---|
| 25 | 0.0% (0/457) | 0.0% (0/1) | 0.0% (0/1) | 0.0% (0/1) |
| 50 | 12.0% (55/457) | 100.0% (1/1) | 0.0% (0/1) | 0.0% (0/1) |

Gap best to second: n=457 p10=7.3 median=78.1 mean=71.1 p90=121.0; passes with one candidate only: 0.

### wolf/predator_hunter
Goal competitions: 1767. No candidate above zero (own row, not counted as under a threshold): 0.0% (0/1767). No winner: 1.5% (26/1767).

| winner | passes | winning score |
|---|---|---|
| hunger | 1142 | n=1142 p10=45.4 median=152.1 mean=129.5 p90=160.0 |
| region_stabilization | 288 | n=288 p10=20.4 median=100.0 mean=85.7 p90=100.0 |
| fatigue | 178 | n=178 p10=28.3 median=40.5 mean=49.5 p90=78.5 |
| resolve_blocker | 46 | n=46 p10=89.8 median=102.7 mean=97.0 p90=102.7 |
| reach_location | 38 | n=38 p10=32.5 median=32.5 mean=32.5 p90=32.5 |
| recover | 31 | n=31 p10=33.8 median=61.9 mean=52.1 p90=65.5 |
| combat_engage | 16 | n=16 p10=110.8 median=148.8 mean=141.3 p90=150.0 |
| defeat_enemy | 1 | n=1 p10=32.5 median=32.5 mean=32.5 p90=32.5 |
| harvesting | 1 | n=1 p10=61.1 median=61.1 mean=61.1 p90=61.1 |

| best candidate under | passes | bodies: any pass | bodies: median pass | bodies: every pass |
|---|---|---|---|---|
| 25 | 3.8% (68/1767) | 75.0% (3/4) | 0.0% (0/4) | 0.0% (0/4) |
| 50 | 18.2% (322/1767) | 100.0% (4/4) | 0.0% (0/4) | 0.0% (0/4) |

Gap best to second: n=1767 p10=3.3 median=55.4 mean=55.6 p90=123.5; passes with one candidate only: 0.

### How often bodies think (counts, not cost)

| kind | bodies | living body-ticks | expiry-entry passes | evaluate calls | without a trace row | decide() calls | evaluate per 100 living ticks |
|---|---|---|---|---|---|---|---|
| human | 1 | 660 | 33 | 33 | 0 | no decide() on this tree | 5.00 |
| human/blacksmith | 1 | 7201 | 361 | 375 | 14 | no decide() on this tree | 5.21 |
| human/guard | 3 | 21603 | 1105 | 1125 | 20 | no decide() on this tree | 5.21 |
| human/merchant | 1 | 7201 | 364 | 389 | 25 | no decide() on this tree | 5.40 |
| human/worker | 8 | 51891 | 2658 | 2808 | 152 | no decide() on this tree | 5.41 |
| small_plant_eater/wild_creature | 6 | 17272 | 870 | 929 | 59 | no decide() on this tree | 5.38 |
| wolf/alpha | 1 | 7201 | 457 | 461 | 4 | no decide() on this tree | 6.40 |
| wolf/predator_hunter | 4 | 28804 | 1767 | 1801 | 34 | no decide() on this tree | 6.25 |

## Goal baseline: crowded_frontier seed 42, 7200 ticks, 316a69d82
Trace rows written 9289, dropped 0. Same final hash with trace and counters off: True.

### goblin/leader
Goal competitions: 455. No candidate above zero (own row, not counted as under a threshold): 0.0% (0/455). No winner: 0.0% (0/455).

| winner | passes | winning score |
|---|---|---|
| hunger | 289 | n=289 p10=78.7 median=160.0 mean=143.6 p90=160.0 |
| region_stabilization | 91 | n=91 p10=71.8 median=100.0 mean=94.3 p90=100.0 |
| fatigue | 45 | n=45 p10=32.6 median=42.6 mean=61.9 p90=160.0 |
| combat_engage | 29 | n=29 p10=148.8 median=150.0 mean=149.6 p90=150.0 |
| recover | 1 | n=1 p10=41.5 median=41.5 mean=41.5 p90=41.5 |

| best candidate under | passes | bodies: any pass | bodies: median pass | bodies: every pass |
|---|---|---|---|---|
| 25 | 0.0% (0/455) | 0.0% (0/1) | 0.0% (0/1) | 0.0% (0/1) |
| 50 | 7.9% (36/455) | 100.0% (1/1) | 0.0% (0/1) | 0.0% (0/1) |

Gap best to second: n=455 p10=2.4 median=52.0 mean=55.8 p90=127.7; passes with one candidate only: 0.

### goblin/raider
Goal competitions: 517. No candidate above zero (own row, not counted as under a threshold): 0.0% (0/517). No winner: 1.2% (6/517).

| winner | passes | winning score |
|---|---|---|
| hunger | 221 | n=221 p10=95.3 median=155.3 mean=140.4 p90=160.0 |
| region_stabilization | 163 | n=163 p10=85.0 median=100.0 mean=96.4 p90=100.0 |
| combat_engage | 58 | n=58 p10=86.7 median=138.6 mean=119.8 p90=146.4 |
| fatigue | 39 | n=39 p10=37.7 median=47.8 mean=59.7 p90=104.7 |
| resolve_blocker | 16 | n=16 p10=102.8 median=102.8 mean=102.8 p90=102.8 |
| recover | 14 | n=14 p10=43.0 median=112.0 mean=97.0 p90=113.8 |

| best candidate under | passes | bodies: any pass | bodies: median pass | bodies: every pass |
|---|---|---|---|---|
| 25 | 1.2% (6/517) | 50.0% (2/4) | 0.0% (0/4) | 0.0% (0/4) |
| 50 | 1.9% (10/517) | 75.0% (3/4) | 0.0% (0/4) | 0.0% (0/4) |

Gap best to second: n=517 p10=5.0 median=29.5 mean=45.4 p90=113.3; passes with one candidate only: 0.

### goblin/scout
Goal competitions: 717. No candidate above zero (own row, not counted as under a threshold): 0.0% (0/717). No winner: 0.4% (3/717).

| winner | passes | winning score |
|---|---|---|
| hunger | 380 | n=380 p10=94.0 median=160.0 mean=143.6 p90=160.0 |
| region_stabilization | 191 | n=191 p10=76.4 median=100.0 mean=94.9 p90=100.0 |
| fatigue | 61 | n=61 p10=40.4 median=54.3 mean=76.5 p90=146.0 |
| combat_engage | 59 | n=59 p10=108.9 median=118.6 mean=123.3 p90=149.7 |
| recover | 23 | n=23 p10=43.9 median=50.3 mean=50.2 p90=55.2 |

| best candidate under | passes | bodies: any pass | bodies: median pass | bodies: every pass |
|---|---|---|---|---|
| 25 | 0.4% (3/717) | 25.0% (1/4) | 0.0% (0/4) | 0.0% (0/4) |
| 50 | 2.4% (17/717) | 100.0% (4/4) | 0.0% (0/4) | 0.0% (0/4) |

Gap best to second: n=717 p10=2.1 median=28.0 mean=41.1 p90=98.6; passes with one candidate only: 0.

### human
Goal competitions: 428. No candidate above zero (own row, not counted as under a threshold): 0.0% (0/428). No winner: 0.0% (0/428).

| winner | passes | winning score |
|---|---|---|
| hunger | 182 | n=182 p10=31.9 median=104.1 mean=96.3 p90=157.9 |
| fatigue | 109 | n=109 p10=33.5 median=61.9 mean=71.1 p90=124.5 |
| town_return | 53 | n=53 p10=47.5 median=54.5 mean=56.5 p90=69.0 |
| z_adventure_route | 42 | n=42 p10=22.8 median=29.9 mean=27.4 p90=29.9 |
| resolve_blocker | 17 | n=17 p10=76.1 median=100.7 mean=92.5 p90=100.7 |
| harvesting | 14 | n=14 p10=8.7 median=8.7 mean=8.7 p90=8.7 |
| combat_engage | 6 | n=6 p10=117.7 median=117.7 mean=117.7 p90=117.7 |
| reach_location | 4 | n=4 p10=32.5 median=32.5 mean=32.5 p90=32.5 |
| reach_resource | 1 | n=1 p10=32.5 median=32.5 mean=32.5 p90=32.5 |

| best candidate under | passes | bodies: any pass | bodies: median pass | bodies: every pass |
|---|---|---|---|---|
| 25 | 8.4% (36/428) | 100.0% (2/2) | 0.0% (0/2) | 0.0% (0/2) |
| 50 | 33.2% (142/428) | 100.0% (2/2) | 0.0% (0/2) | 0.0% (0/2) |

Gap best to second: n=428 p10=2.5 median=15.9 mean=26.9 p90=66.7; passes with one candidate only: 0.

### human/blacksmith
Goal competitions: 21. No candidate above zero (own row, not counted as under a threshold): 0.0% (0/21). No winner: 0.0% (0/21).

| winner | passes | winning score |
|---|---|---|
| combat_engage | 11 | n=11 p10=98.5 median=111.7 mean=108.6 p90=111.7 |
| recover | 5 | n=5 p10=20.4 median=34.8 mean=31.0 p90=36.4 |
| guild | 3 | n=3 p10=5.0 median=5.0 mean=5.0 p90=5.0 |
| resolve_blocker | 1 | n=1 p10=19.2 median=19.2 mean=19.2 p90=19.2 |
| combat_retreat | 1 | n=1 p10=127.0 median=127.0 mean=127.0 p90=127.0 |

| best candidate under | passes | bodies: any pass | bodies: median pass | bodies: every pass |
|---|---|---|---|---|
| 25 | 23.8% (5/21) | 100.0% (1/1) | 0.0% (0/1) | 0.0% (0/1) |
| 50 | 42.9% (9/21) | 100.0% (1/1) | 0.0% (0/1) | 0.0% (0/1) |

Gap best to second: n=21 p10=3.4 median=21.1 mean=46.5 p90=92.5; passes with one candidate only: 0.

### human/guard
Goal competitions: 1602. No candidate above zero (own row, not counted as under a threshold): 0.0% (0/1602). No winner: 0.2% (3/1602).

| winner | passes | winning score |
|---|---|---|
| resolve_blocker | 556 | n=556 p10=66.1 median=91.4 mean=85.8 p90=97.4 |
| fatigue | 427 | n=427 p10=35.0 median=71.3 mean=78.7 p90=141.9 |
| hunger | 284 | n=284 p10=37.0 median=57.7 mean=73.8 p90=129.0 |
| combat_engage | 140 | n=140 p10=68.8 median=89.1 mean=93.1 p90=131.9 |
| guild | 70 | n=70 p10=5.0 median=5.0 mean=9.5 p90=25.0 |
| town_return | 60 | n=60 p10=30.2 median=47.5 mean=48.6 p90=68.3 |
| harvesting | 30 | n=30 p10=16.7 median=75.9 mean=65.4 p90=75.9 |
| reach_location | 16 | n=16 p10=32.5 median=32.5 mean=32.5 p90=32.5 |
| recover | 12 | n=12 p10=23.2 median=34.8 mean=42.2 p90=78.9 |
| region_stabilization | 3 | n=3 p10=97.6 median=99.7 mean=99.1 p90=100.0 |
| combat_retreat | 1 | n=1 p10=135.0 median=135.0 mean=135.0 p90=135.0 |

| best candidate under | passes | bodies: any pass | bodies: median pass | bodies: every pass |
|---|---|---|---|---|
| 25 | 6.9% (111/1602) | 100.0% (5/5) | 0.0% (0/5) | 0.0% (0/5) |
| 50 | 22.4% (359/1602) | 100.0% (5/5) | 20.0% (1/5) | 0.0% (0/5) |

Gap best to second: n=1602 p10=3.1 median=26.5 mean=31.7 p90=67.6; passes with one candidate only: 0.

### human/hero
Goal competitions: 468. No candidate above zero (own row, not counted as under a threshold): 0.0% (0/468). No winner: 0.0% (0/468).

| winner | passes | winning score |
|---|---|---|
| hunger | 132 | n=132 p10=28.4 median=53.5 mean=75.5 p90=144.4 |
| fatigue | 107 | n=107 p10=45.7 median=82.1 mean=85.9 p90=143.7 |
| resolve_blocker | 65 | n=65 p10=46.5 median=84.2 mean=74.4 p90=84.2 |
| guild | 62 | n=62 p10=5.0 median=5.0 mean=14.4 p90=25.0 |
| harvesting | 45 | n=45 p10=54.5 median=73.5 mean=70.0 p90=73.5 |
| combat_engage | 25 | n=25 p10=105.0 median=105.8 mean=106.0 p90=108.2 |
| town_return | 23 | n=23 p10=26.1 median=56.1 mean=48.2 p90=63.8 |
| guild_join | 7 | n=7 p10=5.2 median=5.2 mean=5.2 p90=5.2 |
| combat_retreat | 1 | n=1 p10=108.5 median=108.5 mean=108.5 p90=108.5 |
| z_adventure_route | 1 | n=1 p10=24.9 median=24.9 mean=24.9 p90=24.9 |

| best candidate under | passes | bodies: any pass | bodies: median pass | bodies: every pass |
|---|---|---|---|---|
| 25 | 12.6% (59/468) | 66.7% (2/3) | 0.0% (0/3) | 0.0% (0/3) |
| 50 | 35.7% (167/468) | 66.7% (2/3) | 33.3% (1/3) | 0.0% (0/3) |

Gap best to second: n=468 p10=0.1 median=13.8 mean=22.6 p90=56.4; passes with one candidate only: 0.

### human/merchant
Goal competitions: 406. No candidate above zero (own row, not counted as under a threshold): 0.0% (0/406). No winner: 0.0% (0/406).

| winner | passes | winning score |
|---|---|---|
| resolve_blocker | 206 | n=206 p10=40.8 median=101.9 mean=90.2 p90=101.9 |
| fatigue | 79 | n=79 p10=35.9 median=64.0 mean=59.7 p90=77.9 |
| hunger | 54 | n=54 p10=28.4 median=52.5 mean=59.6 p90=99.8 |
| combat_engage | 30 | n=30 p10=74.7 median=83.9 mean=100.3 p90=132.5 |
| recover | 20 | n=20 p10=65.9 median=88.2 mean=86.6 p90=108.6 |
| combat_retreat | 9 | n=9 p10=92.5 median=133.2 mean=124.6 p90=162.2 |
| reach_location | 5 | n=5 p10=32.5 median=32.5 mean=32.5 p90=32.5 |
| guild | 3 | n=3 p10=5.0 median=5.0 mean=5.0 p90=5.0 |

| best candidate under | passes | bodies: any pass | bodies: median pass | bodies: every pass |
|---|---|---|---|---|
| 25 | 6.2% (25/406) | 66.7% (2/3) | 0.0% (0/3) | 0.0% (0/3) |
| 50 | 19.7% (80/406) | 66.7% (2/3) | 0.0% (0/3) | 0.0% (0/3) |

Gap best to second: n=406 p10=8.1 median=40.3 mean=38.4 p90=61.8; passes with one candidate only: 0.

### human/scout
Goal competitions: 128. No candidate above zero (own row, not counted as under a threshold): 0.0% (0/128). No winner: 8.6% (11/128).

| winner | passes | winning score |
|---|---|---|
| combat_engage | 82 | n=82 p10=101.6 median=141.4 mean=135.0 p90=150.0 |
| hunger | 17 | n=17 p10=22.1 median=32.1 mean=31.4 p90=38.1 |
| recover | 10 | n=10 p10=24.4 median=73.6 mean=62.5 p90=81.7 |
| resolve_blocker | 3 | n=3 p10=96.7 median=96.7 mean=96.7 p90=96.7 |
| combat_retreat | 2 | n=2 p10=111.0 median=111.5 mean=111.5 p90=112.0 |
| fatigue | 2 | n=2 p10=25.1 median=25.6 mean=25.6 p90=26.1 |
| harvesting | 1 | n=1 p10=60.9 median=60.9 mean=60.9 p90=60.9 |

| best candidate under | passes | bodies: any pass | bodies: median pass | bodies: every pass |
|---|---|---|---|---|
| 25 | 12.5% (16/128) | 25.0% (1/4) | 0.0% (0/4) | 0.0% (0/4) |
| 50 | 25.8% (33/128) | 25.0% (1/4) | 0.0% (0/4) | 0.0% (0/4) |

Gap best to second: n=128 p10=7.8 median=69.1 mean=73.7 p90=140.8; passes with one candidate only: 0.

### human/worker
Goal competitions: 2394. No candidate above zero (own row, not counted as under a threshold): 0.0% (0/2394). No winner: 0.0% (0/2394).

| winner | passes | winning score |
|---|---|---|
| hunger | 732 | n=732 p10=29.9 median=60.9 mean=81.3 p90=160.0 |
| resolve_blocker | 724 | n=724 p10=18.6 median=91.1 mean=77.3 p90=102.9 |
| fatigue | 457 | n=457 p10=29.1 median=59.4 mean=71.0 p90=152.2 |
| town_return | 224 | n=224 p10=31.7 median=48.5 mean=47.1 p90=61.1 |
| harvesting | 91 | n=91 p10=13.2 median=93.8 mean=64.1 p90=93.9 |
| guild | 55 | n=55 p10=5.0 median=5.0 mean=7.0 p90=12.9 |
| combat_engage | 44 | n=44 p10=46.5 median=105.9 mean=102.9 p90=132.6 |
| recover | 43 | n=43 p10=22.0 median=32.0 mean=32.3 p90=40.0 |
| reach_location | 23 | n=23 p10=32.5 median=32.5 mean=32.5 p90=32.5 |
| combat_retreat | 1 | n=1 p10=128.7 median=128.7 mean=128.7 p90=128.7 |

| best candidate under | passes | bodies: any pass | bodies: median pass | bodies: every pass |
|---|---|---|---|---|
| 25 | 10.9% (261/2394) | 100.0% (8/8) | 0.0% (0/8) | 0.0% (0/8) |
| 50 | 37.3% (893/2394) | 100.0% (8/8) | 25.0% (2/8) | 0.0% (0/8) |

Gap best to second: n=2394 p10=1.5 median=13.4 mean=22.8 p90=55.0; passes with one candidate only: 0.

### orc/raider
Goal competitions: 2142. No candidate above zero (own row, not counted as under a threshold): 0.0% (0/2142). No winner: 0.0% (0/2142).

| winner | passes | winning score |
|---|---|---|
| hunger | 855 | n=855 p10=111.1 median=160.0 mean=144.6 p90=160.0 |
| fatigue | 701 | n=701 p10=33.0 median=63.1 mean=63.0 p90=90.9 |
| region_stabilization | 470 | n=470 p10=20.0 median=94.1 mean=69.3 p90=100.0 |
| recover | 79 | n=79 p10=50.7 median=65.9 mean=63.0 p90=76.9 |
| combat_engage | 17 | n=17 p10=79.8 median=148.2 mean=120.0 p90=150.0 |
| resolve_blocker | 10 | n=10 p10=82.8 median=86.1 mean=84.8 p90=86.1 |
| combat_retreat | 10 | n=10 p10=81.2 median=109.1 mean=112.0 p90=148.3 |

| best candidate under | passes | bodies: any pass | bodies: median pass | bodies: every pass |
|---|---|---|---|---|
| 25 | 5.7% (123/2142) | 100.0% (5/5) | 0.0% (0/5) | 0.0% (0/5) |
| 50 | 10.2% (219/2142) | 100.0% (5/5) | 0.0% (0/5) | 0.0% (0/5) |

Gap best to second: n=2142 p10=3.3 median=39.9 mean=46.8 p90=108.4; passes with one candidate only: 0.

### undead
Goal competitions: 11. No candidate above zero (own row, not counted as under a threshold): 0.0% (0/11). No winner: 0.0% (0/11).

| winner | passes | winning score |
|---|---|---|
| combat_engage | 11 | n=11 p10=105.8 median=109.0 mean=108.2 p90=109.0 |

| best candidate under | passes | bodies: any pass | bodies: median pass | bodies: every pass |
|---|---|---|---|---|
| 25 | 0.0% (0/11) | 0.0% (0/1) | 0.0% (0/1) | 0.0% (0/1) |
| 50 | 0.0% (0/11) | 0.0% (0/1) | 0.0% (0/1) | 0.0% (0/1) |

Gap best to second: n=11 p10=7.8 median=90.9 mean=55.2 p90=94.3; passes with one candidate only: 0.

### How often bodies think (counts, not cost)

| kind | bodies | living body-ticks | expiry-entry passes | evaluate calls | without a trace row | decide() calls | evaluate per 100 living ticks |
|---|---|---|---|---|---|---|---|
| goblin/leader | 1 | 7201 | 455 | 460 | 5 | no decide() on this tree | 6.39 |
| goblin/raider | 4 | 8318 | 517 | 524 | 7 | no decide() on this tree | 6.30 |
| goblin/scout | 4 | 11494 | 717 | 720 | 3 | no decide() on this tree | 6.26 |
| human | 2 | 8370 | 428 | 435 | 7 | no decide() on this tree | 5.20 |
| human/blacksmith | 1 | 294 | 21 | 21 | 0 | no decide() on this tree | 7.14 |
| human/guard | 5 | 29890 | 1602 | 1721 | 119 | no decide() on this tree | 5.76 |
| human/hero | 3 | 8540 | 468 | 476 | 8 | no decide() on this tree | 5.57 |
| human/merchant | 3 | 7356 | 408 | 475 | 69 | no decide() on this tree | 6.46 |
| human/scout | 4 | 1991 | 129 | 138 | 10 | no decide() on this tree | 6.93 |
| human/worker | 8 | 46046 | 2394 | 2528 | 134 | no decide() on this tree | 5.49 |
| orc/raider | 5 | 33910 | 2143 | 2144 | 2 | no decide() on this tree | 6.32 |
| undead | 1 | 229 | 11 | 12 | 1 | no decide() on this tree | 5.24 |
