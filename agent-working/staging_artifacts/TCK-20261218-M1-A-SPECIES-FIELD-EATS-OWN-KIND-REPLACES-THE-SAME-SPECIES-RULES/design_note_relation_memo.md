# Design note: a relation()-scoped holder for the diet check's facts (R2, tick-cost fix)

Status: PROPOSAL for architecture review. No code until the review is back. Written 2026-12-19 by rpg-implementer-2. Not a plan v7; if approved it becomes a plan.md addendum.

## Problem (q96, head 9b78109d)
Tick median head/base: crowded_frontier 1.039, frontier_living_world 1.079, urban_political 1.029; bar 1.03. The two-stage lazy `refuses_body` cut the q94 overhead (1.108/1.123/1.119) by about two thirds. What remains is `source_identity` resolves of facts that `relation()` already resolved or will resolve again within the same call.

## Counts (q95 cProfile, frontier_living_world s42, 1000 ticks, PRE-lazy head 794ec4b32)
- relation() 226,850 calls; can_eat 516,792 = 2.28 per relation(); refuses_body 425,411.
- source_identity 1,778,611 calls. faction_hostile alone does 2 per relation() (about 453k). R2 added about 1.28M (facts 851,645, culture 426,234) before the lazy fix.
- Per relation() the same two entities are asked up to 4 times (2 early-exit asks, up to 3 in appraise), so each entity's facts can be resolved up to 4 times.
- Estimate (not measured on the lazy head): with one holder per relation(), facts resolve at most once per entity (2 per relation()), and zero extra when seeded from `source` / faction_hostile's own resolve. Saves about 55% of the remaining facts resolves on cross-species pairs, and all of them where `source` is passed (engagement_candidates, tactical_avoid pass it). Needs a q97 profile to confirm; I make no tick-ratio claim.

## What is memoised
For the one pair (eater, other): each entity's `BodyFacts` (species, faction) and each direction's taboo set (`body_taboos(eater_facts)`). Nothing about the world, only the two entities' facts as read at that call.

## Key and lifetime
Held in a small local object created at the top of `relation()` and passed down: `_PairFacts(entity, other, source)`, lookups by which side (`entity` or `other`), no dict, no key hashing of entities. Lifetime: ONE `relation()` call (and `appraise`/`can_eat` it calls). Dropped on return. Never across calls, ticks, or saves; it is not durable state and not stored on any entity or on a module.

## Why no per-entity or tick cache
Faction and species can change within a tick (`faction_set`, spawn, death, faction swaps through the resolver's `properties["faction_id"]`), so a tick or entity cache can be stale and would need invalidation hooks that nothing owns. Per-call scope needs none and cannot change an answer: the facts are read once, at the instant of the call, instead of up to 4 times at the same instant. The existing catalogue-keyed caches (species list, faction list, union) stay as they are; they hold catalogue data, not entity facts.

## Signatures that change (every caller, from grep of src/)
- `can_eat(eater, other)` -> `can_eat(eater, other, facts=None)`; callers: hostility.py:84 (x2), appraisal.py:223, :225.
- `refuses_body(eater, body)` -> `refuses_body(eater, body, facts=None)`; callers: appraisal.py:173 (inside can_eat), tactical_rest.py:138.
- `appraise(entity, other, *, night, tick)` -> adds `facts=None`; callers: hostility.py:`relation()` only (a public name; tests call it directly and keep working: default None builds a holder).
- `relation()`/`faction_hostile` unchanged publicly. `facts` is optional everywhere, so `known_places.py:578` (`refuses_body_kind`), `tactical_rest.py:138` and every test call work unchanged with no holder.
- No change to `src/core/food_taboos.py`, `BodyFacts`, `culture_taboos_of`, schema or data.

## Other consumers that could reuse the holder (not in this change)
Combat targeting (`engagement_candidates`, which already passes `source` per neighbour), looting and burial (tactical_rest / known_places carcass checks, which today resolve the dead body's facts separately). They would pass a holder in; none is changed here.

## Risks and checks
- Answer-preserving by construction; verified by trajectory equality (q96 already equal, rerun after the change), the existing laziness and weakref/cache pins, and a new pin that a holder-fed call and a holder-less call agree for every (eater, body) pair in the 3 gate worlds.
- A holder passed with a different pair than the call's entities would be a silent wrong answer: the holder checks `entity is`/`other is` identity and falls back to a fresh read otherwise.
- Cost of the holder itself is two small attribute reads; if q97 still misses 1.03 the next candidate is the perception gate (24.4 s cum of 166 s in q95), not this holder.
