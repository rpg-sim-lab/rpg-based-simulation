---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-TOKEN-REPORT-CUT-METRICS
artifact_type: report
tags: [ai, governance, delivery]
---

# Seat-communication baseline, frozen 2026-12-19

Frozen baseline for the seat-communication epic (plan 19902700f, owner #1093 7865194672). The after-report (C5) reads this file. It is the aligned version: the same UTC bounds for tokens, changed lines and PRs, with both ends pinned.

- before = 2026-12-07T00:00:00Z to 2026-12-13T00:00:00Z
- after = 2026-12-13T00:00:00Z to 2026-12-19T00:00:00Z
- origin/main at ca6a3f47053dbbf44cd8e7393ca1538e8f573b53 when the git and gh numbers were taken. Run by host queue job q122 (kit sha256 e3ea17fc5808bb46...), rc 0.

## The four metrics, per window

"RPG tokens" = main + subagent tokens summed over rpg-planner, rpg-implementer, rpg-implementer-2, rpg-implementer-3 and rpg-designer.

| metric | before | after |
|---|---|---|
| RPG tokens | 2,604M | 1,364M |
| All seats' tokens | 4,214M | 2,240M |
| Changed lines, src+data (added + deleted) | 4,446 (+3,870 -576) | 2,442 (+1,871 -571) |
| Changed lines, all paths | 45,974 (+41,693 -4,281) | 64,877 (+60,781 -4,096) |
| RPG tokens per changed src+data line | 585,618 | 558,378 |
| PRs merged, all | 33 | 54 |
| PRs merged that touch src/ | 18 | 10 |
| RPG tokens per PR (touches src) | 145M | 136M |
| RPG tokens per PR (all PRs) | 79M | 25M |
| PRs merged per day (all / touches src) | 5.5 / 3.0 | 9.0 / 1.7 |
| Peer-triggered turn share, implementer seats | 1048/1232 = 85% | 597/839 = 71% |
| Peer-triggered turn share, coordination seats | 2168/2397 = 90% | 1283/1621 = 79% |
| Peer-triggered turn share, RPG seats only | 1916/2131 = 90% | 1077/1339 = 80% |

Peer share counts main-session turns whose trigger is a peer message (token_report's "peer turns / turns"). Seat kind: a seat whose name contains "implementer" is an implementer seat, every other seat is a coordination seat; this reproduces token_report's own "Seat kind" table.

## Commands

All times UTC, TZ=UTC, explicit Z bounds. Run in the agent-working-seat-comms-token-report worktree.

- Tokens, turns, peer share: `python3 tools/agent-monitoring/token_report.py --compare-at 2026-12-13T00:00:00Z --days 6 --until 2026-12-19T00:00:00Z --json tokens.json`
- Changed lines: `git log origin/main --since=<start> --until=<end> --format= --numstat -- src data`, and the same without the path filter (added + deleted; a binary "-" counts 0). `--since/--until` filter by committer date; on squash-merged main that is the merge time, so it lines up with the PR windows below.
- PRs: `gh pr list --state merged --limit 500 --search "merged:<start>..<end>" --json number,mergedAt,files,title`, counted by merge time; "touches src" = any file path starting with `src/`.

## Beside the lead's quote

| quote | command / source | tokens | lines | PRs |
|---|---|---|---|---|
| Lead A (before) | `--days 6 --until 2026-12-13T00:00:00Z`; PRs by commit subject | 2,604M RPG | 4,446 (+3870 -576) | 18 |
| This file, before | aligned, above | 2,604M RPG | 4,446 (+3,870 -576) | 18 touching src (33 all) |
| Lead B (after) | `--days 6 --until 2026-12-19T23:59:00Z`, run about 10:40Z 12-19 | 1,322M RPG | 2,710 (+2098 -612, git through 12-20) | 11 |
| This file, after | aligned, above | 1,364M RPG | 2,442 (+1,871 -571) | 10 touching src (54 all) |

Differences, from the lead's own list of flaws:
1. B's token window started 12-13T23:59 while its git window started 12-13T00:00, about a day apart. This file starts both at 12-13T00:00Z. The after-tokens differ for that reason (1,364M against 1,322M).
2. B was cut off at run time (about 10:40Z 12-19). This file ends at 12-19T00:00Z, a fixed bound, so a rerun gives the same numbers apart from transcripts that arrive late.
3. `git --since/--until` without a zone uses local time; this file pins `TZ=UTC` and explicit Z times, which likely explains the difference in the after-lines (2,442 against 2,710).
4. The quoted PR counts (18 and 11) are PRs that touch src, counted by commit subject. The before side matches this file exactly (18 touching src, tokens per PR 145M). The "all PRs" row counts every merged PR, including process PRs.
The before side reproduces the lead's quote: 2,604M, 4,446 lines (+3870 -576), 18 PRs and 145M tokens per PR.

## Per seat (tokens, peer turns / turns)

| seat | before | after |
|---|---|---|
| agent-working-implementer-u24 | 196M (158/169 peer) | 168M (106/137 peer) |
| agent-working-planner-u24 | 229M (216/222 peer) | 199M (177/230 peer) |
| lead-planner-u24 | 699M (498/620 peer) | 323M (375/560 peer) |
| platform-planner-u24 | 6M (14/14 peer) | - |
| rpg-designer | 102M (96/96 peer) | 32M (41/41 peer) |
| rpg-implementer | 978M (450/547 peer) | 399M (200/295 peer) |
| rpg-implementer-2 | 339M (219/250 peer) | 374M (248/342 peer) |
| rpg-implementer-3 | 96M (72/83 peer) | - |
| rpg-planner | 1,089M (1079/1155 peer) | 559M (588/661 peer) |
| testing-designer | - | 0M (0/2 peer) |
| testing-implementer | 209M (149/183 peer) | 72M (43/65 peer) |
| testing-planner | 272M (265/290 peer) | 115M (102/127 peer) |

## Limits

- The token report's trigger and stage columns are heuristic labels (see its own notes). The PR list in token_report hit its 500-PR limit, so PRs merged before 2026-10-18T13:35Z may be missing from its per-PR table; this file does not use that table.
- Transcripts that arrive after 2026-12-19 for these windows would raise the numbers; the file records the run, it is not recomputed.
- Headless sessions are not separated from user turns yet; step (3) of the ticket adds that.
