---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261213-TOKEN-REPORT-PER-SEAT-TURNS-COST-AND-CONTEXT
artifact_type: investigation
tags: [agent-monitoring, process-improvement]
---

# Seat cost baseline

Window: 7 days ending 2026-12-13T04:41:56Z. Host u24desktop transcripts only; seats on the other host are not in it.
## Per seat: cost per turn and context

| seat | turns | peer turns | peer share | tokens per turn, median | tokens per turn, mean | context median | context p90 | context max | turns >= 250k | share >= 250k | subagent tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|
| agent-working-implementer-u24 | 222 | 207 | 93% | 770,100 | 1,317,532 | 230,660 | 474,183 | 565,273 | 97 | 44% | 0 |
| agent-working-planner-u24 | 280 | 266 | 95% | 780,191 | 1,012,479 | 207,246 | 467,960 | 565,548 | 99 | 35% | 1,449,436 |
| lead-planner-u24 | 741 | 600 | 81% | 721,048 | 1,021,466 | 267,934 | 594,317 | 766,913 | 409 | 55% | 11,883,184 |
| platform-planner-u24 | 14 | 14 | 100% | 414,184 | 395,398 | 151,708 | 170,464 | 171,151 | 0 | 0% | 0 |
| rpg-designer | 108 | 108 | 100% | 463,590 | 937,376 | 162,079 | 217,672 | 569,154 | 6 | 6% | 6,006,598 |
| rpg-implementer | 585 | 483 | 83% | 997,905 | 1,942,831 | 244,544 | 443,965 | 566,520 | 283 | 48% | 6,667,254 |
| rpg-implementer-2 | 265 | 229 | 86% | 751,332 | 1,343,983 | 198,951 | 383,127 | 561,721 | 89 | 34% | 0 |
| rpg-implementer-3 | 86 | 74 | 86% | 488,986 | 1,148,808 | 178,196 | 346,012 | 538,096 | 20 | 23% | 0 |
| rpg-planner | 1,285 | 1,202 | 94% | 760,822 | 915,493 | 259,395 | 452,840 | 744,670 | 679 | 53% | 24,174,338 |
| testing-implementer | 226 | 178 | 79% | 589,296 | 1,021,904 | 185,884 | 379,376 | 564,128 | 55 | 24% | 0 |
| testing-planner | 349 | 315 | 90% | 686,045 | 901,549 | 205,299 | 395,335 | 566,905 | 119 | 34% | 0 |
| all seats and sessions | 4,161 | 3,676 | 88% | 753,593 | 1,142,315 | 231,355 | 466,221 | 766,913 | 1,856 | 45% | 50,180,810 |

window: 11 of the roster's 32 seats had activity; (other sessions) holds 0% of the tokens in this table.
A turn counts in main sessions only and belongs to the window of its last message. Context is that message's input, cache read and cache write tokens. A message with zero usage (a failed call) is ignored.

