---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-TOKEN-REPORT-CUT-METRICS
artifact_type: report
tags: [ai, governance, delivery]
---

# Seat-communication baseline, token classes and cost-weighted peer share, 2026-12-21

Step 2c of C4 (owner #1093 7900370266). It re-runs the token report over the same windows as `seat-comms-baseline-2026-12-19.md` with the new class split. The 12-19 file is untouched; the changed-lines and PR metrics stay there.

- before = 2026-12-07T00:00:00Z to 2026-12-13T00:00:00Z; after = 2026-12-13T00:00:00Z to 2026-12-19T00:00:00Z (`--compare-at 2026-12-13T00:00:00Z --days 6 --until 2026-12-19T00:00:00Z`).
- Tool head 7180f38c447e3b557edfc158f88efc5455b31f5b; host queue job q191 (kit sha256 754509830e406b00...), rc 0; `tests/tools/test_token_report.py` 36 passed in the same job.
- Raw totals match the 12-19 run: main tokens 4,165,542,081 before / 2,098,206,521 after; subagent tokens 48,731,374 / 141,997,994; turns 3,629 / 2,460. Nothing differs.
- Cost is **modelled**: relative weights from `tools/agent-monitoring/token_cost_weights.json` (fresh input 1.0, cache write 5m 1.25, cache write 1h 2.0, cache read 0.1, output 5.0). It is a model, not a bill.
- No-split count: 0 of 16,405 messages before and 0 of 13,552 after (share 0%); every message carried the 5m/1h split, so no cache write is left out of the cost.

## Peer-triggered share by seat kind

| kind | window | turns | peer turns | share by turns | share by modelled cost |
|---|---|---|---|---|---|
| implementer | before | 1,232 | 1,048 | 85% | 85% |
| implementer | after | 839 | 597 | 71% | 70% |
| coordination | before | 2,397 | 2,168 | 90% | 87% |
| coordination | after | 1,621 | 1,283 | 79% | 77% |
| RPG seats | before | 2,131 | 1,916 | 90% | 88% |
| RPG seats | after | 1,339 | 1,077 | 80% | 75% |

## Modelled cost, all seats and sessions

| window | fresh input | cache write 5m | cache write 1h | cache read | output | cost (modelled) |
|---|---|---|---|---|---|---|
| before | 40,770 | 3,475,438 | 60,156,630 | 4,139,132,089 | 11,168,984 | 594,456,456 |
| after | 32,354 | 11,485,138 | 46,209,101 | 2,172,810,170 | 9,355,799 | 370,866,991 |

Per-seat rows are in the full report output below (section "Per seat: tokens by class and modelled cost").

## Full report output

## Per seat: cost per turn and context

| seat | turns | peer turns | peer share | tokens per turn, median | tokens per turn, mean | context median | context p90 | context max | turns >= 250k | share >= 250k | subagent tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|
| agent-working-implementer-u24 | 169 / 137 | 158 / 106 | 93% / 77% | 743,222 / 751,946 | 1,158,585 / 1,167,319 | 205,334 / 180,317 | 372,012 / 242,813 | 565,273 / 258,467 | 63 / 6 | 37% / 4% | 0 / 7,651,741 |
| agent-working-planner-u24 | 222 / 230 | 216 / 177 | 97% / 77% | 822,136 / 703,858 | 1,032,035 / 832,763 | 208,538 / 168,831 | 484,871 / 231,301 | 565,548 / 260,294 | 85 / 9 | 38% / 4% | 0 / 7,424,312 |
| lead-planner-u24 | 620 / 560 | 498 / 375 | 80% / 67% | 797,063 / 451,220 | 1,108,234 / 567,822 | 307,716 / 163,180 | 616,726 / 233,390 | 766,913 / 271,485 | 388 / 30 | 63% / 5% | 11,883,184 / 5,478,396 |
| platform-planner-u24 | 14 / - | 14 / - | 100% / - | 414,184 / - | 395,398 / - | 151,708 / - | 170,464 / - | 171,151 / - | 0 / - | 0% / - | 0 / - |
| rpg-designer | 96 / 41 | 96 / 41 | 100% / 100% | 506,056 / 534,550 | 1,000,257 / 639,839 | 169,310 / 186,869 | 218,276 / 224,874 | 569,154 / 232,926 | 6 / 0 | 6% / 0% | 6,006,598 / 5,315,260 |
| rpg-implementer | 547 / 295 | 450 / 200 | 82% / 68% | 965,310 / 802,798 | 1,775,847 / 1,306,085 | 243,469 / 205,921 | 443,965 / 345,921 | 566,520 / 511,542 | 262 / 97 | 48% / 33% | 6,667,254 / 13,443,690 |
| rpg-implementer-2 | 250 / 342 | 219 / 248 | 88% / 73% | 754,893 / 653,622 | 1,355,593 / 929,990 | 201,752 / 183,582 | 383,246 / 269,536 | 561,721 / 343,643 | 86 / 63 | 34% / 18% | 0 / 55,828,807 |
| rpg-implementer-3 | 83 / - | 72 / - | 87% / - | 471,589 / - | 1,152,795 / - | 173,259 / - | 346,012 / - | 538,096 / - | 20 / - | 24% / - | 0 / - |
| rpg-planner | 1,155 / 661 | 1,079 / 588 | 93% / 89% | 763,598 / 632,106 | 921,919 / 780,696 | 261,933 / 178,858 | 462,672 / 245,234 | 744,670 / 278,908 | 622 / 49 | 54% / 7% | 24,174,338 / 43,346,232 |
| testing-designer | - / 2 | - / 0 | - / 0% | - / 59,837 | - / 59,837 | - / 59,561 | - / 60,857 | - / 60,857 | - / 0 | - / 0% | - / 0 |
| testing-implementer | 183 / 65 | 149 / 43 | 81% / 66% | 651,729 / 757,010 | 1,140,427 / 1,101,469 | 196,267 / 190,618 | 400,462 / 258,138 | 564,128 / 272,777 | 55 / 11 | 30% / 17% | 0 / 0 |
| testing-planner | 290 / 127 | 265 / 102 | 91% / 80% | 716,967 / 624,939 | 939,588 / 877,383 | 216,116 / 179,211 | 404,840 / 255,234 | 566,905 / 296,091 | 110 / 19 | 38% / 15% | 0 / 3,509,556 |
| all seats and sessions | 3,629 / 2,460 | 3,216 / 1,880 | 89% / 76% | 773,068 / 604,648 | 1,147,848 / 852,929 | 239,145 / 178,856 | 476,452 / 254,215 | 766,913 / 511,542 | 1,697 / 284 | 47% / 12% | 48,731,374 / 141,997,994 |

Cells are before / after the cut at 2026-12-13T00:00Z; before starts 2026-12-07T00:00Z.
before: 11 of the roster's 32 seats had activity; (other sessions) holds 0% of the tokens in this table.
after: 10 of the roster's 32 seats had activity; (other sessions) holds 0% of the tokens in this table.
A turn counts in main sessions only and belongs to the window of its last message. Context is that message's input, cache read and cache write tokens. A message with zero usage (a failed call) is ignored.


## Per seat: tokens by class and modelled cost

| seat | messages | fresh input | cache write 5m | cache write 1h | cache write, no split | cache read | output | messages without split | share without split | cost (modelled) |
|---|---|---|---|---|---|---|---|---|---|---|
| agent-working-implementer-u24 | 914 / 1,071 | 2,188 / 2,416 | 0 / 1,123,919 | 4,526,573 / 4,479,538 | 0 / 0 | 190,824,632 / 160,685,489 | 759,416 / 971,167 | 0 / 0 | 0% / 0% | 31,934,877 / 31,290,775 |
| agent-working-planner-u24 | 974 / 1,332 | 2,450 / 3,152 | 0 / 670,562 | 4,946,288 / 4,752,436 | 0 / 0 | 223,602,293 / 192,798,738 | 560,731 / 734,824 | 0 / 0 | 0% / 0% | 35,058,910 / 33,300,220 |
| lead-planner-u24 | 2,100 / 2,074 | 5,586 / 5,392 | 318,458 / 386,546 | 11,286,570 / 6,209,129 | 0 / 0 | 685,706,279 / 315,871,378 | 1,060,054 / 986,265 | 0 / 0 | 0% / 0% | 96,847,696 / 49,425,295 |
| platform-planner-u24 | 37 / - | 100 / - | 0 / - | 482,005 / - | 0 / - | 5,036,543 / - | 16,919 / - | 0 / - | 0% / - | 1,552,359 / - |
| rpg-designer | 598 / 210 | 1,396 / 490 | 339,094 / 156,004 | 3,498,702 / 2,132,843 | 0 / 0 | 97,643,941 / 29,123,539 | 548,125 / 135,764 | 0 / 0 | 0% / 0% | 19,927,687 / 8,052,355 |
| rpg-implementer | 3,650 / 1,869 | 8,448 / 4,340 | 583,995 / 1,450,911 | 10,511,476 / 8,057,536 | 0 / 0 | 964,083,715 / 387,595,671 | 2,867,903 / 1,630,246 | 0 / 0 | 0% / 0% | 132,509,280 / 64,843,848 |
| rpg-implementer-2 | 1,513 / 2,212 | 3,546 / 5,148 | 0 / 4,859,324 | 5,423,251 / 7,275,516 | 0 / 0 | 332,179,609 / 359,666,061 | 1,291,900 / 2,079,361 | 0 / 0 | 0% / 0% | 50,527,509 / 66,993,746 |
| rpg-implementer-3 | 395 / - | 956 / - | 0 / - | 1,640,866 / - | 0 / - | 93,708,229 / - | 331,936 / - | 0 / - | 0% / - | 14,313,191 / - |
| rpg-planner | 4,149 / 3,642 | 10,894 / 8,736 | 2,233,891 / 2,614,289 | 9,159,837 / 8,461,738 | 0 / 0 | 1,075,258,079 / 546,230,530 | 2,328,278 / 2,071,217 | 0 / 0 | 0% / 0% | 140,290,130 / 85,179,211 |
| testing-designer | - / 2 | - / 4 | - / 0 | - / 60,855 | - / 0 | - / 58,263 | - / 552 | - / 0 | - / 0% | - / 130,300 |
| testing-implementer | 909 / 433 | 2,206 / 998 | 0 / 0 | 3,975,239 / 1,688,724 | 0 / 0 | 203,989,418 / 69,546,167 | 731,285 / 359,582 | 0 / 0 | 0% / 0% | 32,008,051 / 12,130,973 |
| testing-planner | 1,166 / 707 | 3,000 / 1,678 | 0 / 223,583 | 4,705,823 / 3,090,786 | 0 / 0 | 267,099,351 / 111,234,334 | 672,437 / 386,821 | 0 / 0 | 0% / 0% | 39,486,766 / 19,520,267 |
| all seats and sessions | 16,405 / 13,552 | 40,770 / 32,354 | 3,475,438 / 11,485,138 | 60,156,630 / 46,209,101 | 0 / 0 | 4,139,132,089 / 2,172,810,170 | 11,168,984 / 9,355,799 | 0 / 0 | 0% / 0% | 594,456,456 / 370,866,990 |

Cost (modelled) = 1 x fresh input + 1.25 x cache write 5m + 2 x cache write 1h + 0.1 x cache read + 5 x output, weights from token_cost_weights.json. It is a modelled figure: there is no billing source.
Each assistant message counts once. A message without the 5m/1h cache-write split is counted under "messages without split"; its cache write is shown as "cache write, no split" and is left out of the modelled cost. No split is ever estimated.
Cells are before / after the cut at 2026-12-13T00:00Z.


## Peer-triggered share by seat kind

| seat kind | turn share | cost-weighted share (modelled) | messages without split |
|---|---|---|---|
| implementer | 1048/1232 = 85% / 597/839 = 71% | 85% / 70% | 0 / 0 |
| coordination | 2168/2397 = 90% / 1283/1621 = 79% | 87% / 77% | 0 / 0 |
| RPG seats | 1916/2131 = 90% / 1077/1339 = 80% | 88% / 75% | 0 / 0 |

Main-session turns only; a turn belongs to the window of its last message. Cost-weighted share = modelled cost of peer-triggered turns over the modelled cost of all turns of the kind. Kinds overlap: an RPG seat that is an implementer is in both; sessions outside the roster are in no kind.
The PR list hit its limit of 500; PRs merged before 2026-10-19T04:48Z may be missing.

PR rows count every message attributed to the PR in any transcript present up to 2026-12-19T00:00Z. They are not a subset of the window total. `partial`: the PR was opened before the oldest transcript timestamp.

