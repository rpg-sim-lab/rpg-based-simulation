# Design note: a relation()-scoped holder for the diet check's facts (R2, tick-cost fix)

Status: WITHDRAWN (2026-12-19). Written 2026-12-19 by rpg-implementer-2. Not a plan v7; if approved it becomes a plan.md addendum.

## Problem (q96, head 9b78109d)
Tick median head/base: crowded_frontier 1.039, frontier_living_world 1.079, urban_political 1.029; bar 1.03. The two-stage lazy `refuses_body` cut the q94 overhead (1.108/1.123/1.119) by about two thirds. What remains is `source_identity` resolves of facts that `relation()` already resolved or will resolve again within the same call.

## Counts (q95 cProfile, frontier_living_world s42, 1000 ticks, PRE-lazy head 794ec4b32)
- relation() 226,850 calls; can_eat 516,792 = 2.28 per relation(); refuses_body 425,411.
- source_identity 1,778,611 calls. faction_hostile alone does 2 per relation() (about 453k). R2 added about 1.28M (facts 851,645, culture 426,234) before the lazy fix.
- Per relation() the same two entities are asked up to 4 times (2 early-exit asks, up to 3 in appraise), so each entity's facts can be resolved up to 4 times.
- Estimate (not measured on the lazy head): with one holder per relation(), facts resolve at most once per entity (2 per relation()), and zero extra when seeded from `source` / faction_hostile's own resolve. Saves about 55% of the remaining facts resolves on cross-species pairs, and all of them where `source` is passed (engagement_candidates, tactical_avoid pass it). Needs a q97 profile to confirm; I make no tick-ratio claim.

## Withdrawn
Pair-facts holder withdrawn: q98 profile, -1.15% FLW, 0 UP at equal call counts. It needed a new public seam (appraise_pair) plus the n3-private-name-import fix, and the facts share is the small part of the residual.
The q98 profile (out_profile_v2/delta.txt) puts about half of the tick delta in the species-level diet gate: `can_eat` goes from 0.36 to 2.17 calls per relation(), each reading `get_kind_properties` twice and stage 1 of `refuses_body`. The replacement is a species-pair memo on the catalogue-instance taboo cache (rpg-planner ruling, no new plan-stage review: same lifetime as the already reviewed `body_taboos` memo).

## Tripwire (fresh-eyes review 2a)
When a second culture-list consumer arrives (burial, looting, targeting), split `culture_of(body)` out of `culture_taboos_of` and do not copy the faction stand-in into the new consumer.
