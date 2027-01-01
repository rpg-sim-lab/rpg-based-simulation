---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-AFTER-REPORT
artifact_type: report
tags: [ai, governance, delivery]
---

# Seat communication: before and after the first two changes

**No saving can be credited to these two changes.** Cost per PR fell clearly in the six days after them, but far more game work was merged in those days, and other changes started in the same week. What can be read more directly moved a little: fewer turns are started by another seat's message.

- Baseline: seat-comms-baseline-2026-12-19.md and seat-comms-baseline-2026-12-21-split.md.
- Changes: the host queue (C3, 2026-12-21T18:51:14Z) and status lines (C2, 2026-12-22T08:43:11Z).
- Each is compared six days before against six days after its own start. The two starts are 14 hours apart, so the two columns below are nearly the same days and are not two proofs.
- Costs are estimates from list prices, for u24desktop only. This report gives changes, not amounts.

## The four metrics

| Metric | C3 | C2 |
|---|---:|---:|
| RPG seats: cost per PR that touches src | -63% | -66% |
| RPG seats: cost per changed line in src and data | -70% | -59% |
| Merged PRs per day, all | 9.0 to 43.5 | 10.8 to 41.7 |
| Merged PRs per day that touch src | 2.0 to 17.8 | 2.0 to 18.2 |
| Turns started by another seat, planners, designers and lead | 82% to 73% | 82% to 72% |
| Turns started by another seat, RPG seats | 82% to 77% | 82% to 77% |
| Turns started by another seat, implementers | 70% to 67% | 69% to 68% |
| First request of a session, median, all seats | -6% | -6% |

The noise limit was fixed at 15% before any of these numbers were read. The two ordinary baseline windows differ by 13.3% (cost per src PR) and 14.6% (cost per changed src and data line).

## Median per PR

| PRs | How many, C3 | Cost, C3 | Tokens, C3 | How many, C2 | Cost, C2 | Tokens, C2 |
|---|---:|---:|---:|---:|---:|---:|
| All | 54 and 261 | -35% | -46% | 65 and 250 | -30% | -32% |
| With src or data lines | 12 and 110 | -46% | -61% | 13 and 111 | -24% | -48% |
| The same, built by u24 RPG seats | 9 and 67 | -22% | -25% | 9 and 70 | -21% | -29% |

The last row is the fairest one: it leaves out PRs with fewer than 3 million tokens of u24 RPG seats, which are mostly PRs built on the ubuntu host. Its fall of about a fifth is only a little over the noise limit, and it rests on 9 PRs before the change.

## Why the large falls prove little

1. **Little game work before.** With about two src PRs a day, planning, reviews and waiting weigh far more on each PR than with 18 a day.
2. **PRs of both hosts, cost of one.** Of the PRs with src or data lines after the change, 46 of 110 (C3) and 44 of 111 (C2) have an ubuntu branch name. Before it was 3 of 12 and 4 of 13.
3. **Other changes in the same days:** lighter evidence rules for game PRs (#1093 8024911069), Sonnet for implementers (8056112941), automatic compaction, and the first background workers.
4. **More work was moved to subagents.** Their tokens grew more than sixfold while all tokens grew 2.7 times (C3).

## Background workers (C1), added 2027-01-01

**Mixed: the work used far fewer tokens, but not clearly less cost.** Six days before against six days after 2026-12-26T15:15:42Z, when workers replaced the regular game and testing implementer seats on u24 (#1093 8096321376).

| Metric | C1 |
|---|---:|
| RPG seats: tokens per changed line in src and data | -49% |
| RPG seats: cost per changed line in src and data | -18% |
| RPG seats: tokens per PR that touches src | -22% |
| RPG seats: cost per PR that touches src | +24% |
| Merged PRs per day, all | 40.7 to 17.7 |
| Merged PRs per day that touch src | 15.5 to 9.2 |
| Turns started by another seat, planners, designers and lead | 75% to 54% |
| Turns started by another seat, RPG seats | 78% to 52% |
| Turns started by another seat, implementers | 67% to 42%, and 40% by a planner's step for a worker |
| First request of a session, median, implementers | -60% |

| Median per PR | How many | Cost | Tokens |
|---|---:|---:|---:|
| All | 244 and 106 | +16% | -19% |
| With src or data lines | 95 and 56 | +66% | +30% |
| The same, built by u24 RPG seats | 55 and 45 | -32% | -58% |

- **Clear of the noise limit of 15%, and in opposite directions:** cost per src PR rose by 24%, cost per changed src and data line fell by 18%. The PRs after the switch are larger, and deliveries were made larger on purpose in those days, so the line is the better measure and the fall is small.
- **The fairest row is the last one,** as in the first table; there both fell.
- **Tokens fell more than cost,** because each token cost more on average. Two things can explain it, and neither was measured apart: planners and designers, who run the dearer model, are about 70% of the seats' tokens after the switch, and every fresh worker writes its context anew.
- **The seats talk less:** the share of turns started by another seat's message fell by 20 points and more in every group. This is the clearest change, and it follows from the design: a worker gets its step once and reports once.

It does not show that workers alone did this. Pull requests of both hosts are counted against the cost of u24; 41 of 95 src or data PRs had an ubuntu branch name before and 8 of 56 after, because that host was off for most of the second window, which makes the time after look dearer. In the same days CLAUDE.md and the rules pages were shortened, and the pace was lowered and raised again.

## Still open

- **Ubuntu.** That host was off from 2026-12-27 to 2027-01-01, so its costs are missing.

## How it was run

`token_report.py --days 6 --compare-at <start> --until <start + 6 days>` for each change on main c273f9d936, and one run with `--days 13 --until 2026-12-28T08:43:11Z` for the medians, so all PR rows use one PR list. All three ended with 0 and every section was filled. A PR counts for a seat by the branch, or by the PRs and tickets that a turn names, so rows per PR are estimates.

C1: the same two commands on 2027-01-01, with `--until 2027-01-01T15:15:42Z` and `--days 12` for the medians. Both ended with 0.
