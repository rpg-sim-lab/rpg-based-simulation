---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261226-A-TIE-IS-ENOUGH-AGAINST-THE-REPORTED-ATTACKER
artifact_type: plan
date: 2026-12-26
tags: [combat, cognition]
---

# Plan

1. `appraisal.at_least_equal`: the one "not below" question on `judge_power`. `can_overcome` unchanged.
2. `hostility.relation`: `SIDE_ATTACKER` asks `at_least_equal`.
3. `side_defence.struck_my_side`; `attacked_my_side` is it plus the wild condition.
4. `strike_candidates.may_start_on`: a perceived body that struck my side is judged by `at_least_equal`.
5. Tests; docs text held in the ticket (PR #1405 edits the same chapters).

## Shared seam: design question

No durable record is added; everything is derived from the held reports each time. The shared mechanism is the threshold: two readers (relation and `may_start_on`) ask one function, so they cannot disagree about a tie.
`may_start_on` now reads the danger reports itself through `struck_my_side`, which couples the strike candidate to "standing for one's side" alone.
A second reason to stand at a tie (for example a ward or an order) would need that predicate widened or a reason passed in. No second consumer exists today, so none is built.

## Revert

Revert the commit. No saved data changes.

## Added 2026-12-29

Planner rulings after the own-side branch (divergence 2.327) was merged in. Where they differ from the steps above, these hold.

1. One reason function, `side_defence.perceives_attacker_of_my_side(..., wild_only)`: the relation and the report end ask with the wild condition, `may_start_on` without.
2. A body whose `answer_weight` is 0 gets no tie. `at_least_equal` became `appraisal.strong_enough_to_stand` (band above, or a tie and a help value). `answer_weight` moved from `danger_reports` to `body_verdicts`, which avoids an import cycle. No kind is named.
3. Scene rows: three guards, walled-in guard, cave spider with help value 0 / 0.5 (and a third arm with the help value not asked, so the first can fail).
4. `decide._cornered_by` renamed `_candidate_on_me`. No behaviour change.
5. Chapter 04 and divergence 2.328 written here (PR #1405 is in the base).
6. The `strike_candidates` allowance in the P1 perception test is removed: the read moved into the side module.
