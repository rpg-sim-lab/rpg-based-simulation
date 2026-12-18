# Design note: a relation()-scoped holder for the diet check's facts (R2, tick-cost fix)

Status: APPROVED WITH CONDITIONS (2026-12-19); updated to match the conditions. Written 2026-12-19 by rpg-implementer-2. Not a plan v7; if approved it becomes a plan.md addendum.

## Problem (q96, head 9b78109d)
Tick median head/base: crowded_frontier 1.039, frontier_living_world 1.079, urban_political 1.029; bar 1.03. The two-stage lazy `refuses_body` cut the q94 overhead (1.108/1.123/1.119) by about two thirds. What remains is `source_identity` resolves of facts that `relation()` already resolved or will resolve again within the same call.

## Counts (q95 cProfile, frontier_living_world s42, 1000 ticks, PRE-lazy head 794ec4b32)
- relation() 226,850 calls; can_eat 516,792 = 2.28 per relation(); refuses_body 425,411.
- source_identity 1,778,611 calls. faction_hostile alone does 2 per relation() (about 453k). R2 added about 1.28M (facts 851,645, culture 426,234) before the lazy fix.
- Per relation() the same two entities are asked up to 4 times (2 early-exit asks, up to 3 in appraise), so each entity's facts can be resolved up to 4 times.
- Estimate (not measured on the lazy head): one holder per relation() caps facts resolves at 2 per relation() (one per entity), from up to 4 per entity. That saves about half of the remaining facts resolves on cross-species pairs. A kit run measures it; I make no tick-ratio claim.

## What is memoised
For the one pair (eater, other): each entity's `BodyFacts` (species, faction) and each direction's taboo set (`body_taboos(eater_facts)`). Nothing about the world, only the two entities' facts as read at that call.

## Key and lifetime
Held in a small local object created at the top of `relation()` and passed down: `_PairFacts(entity, other, source)`, lookups by which side (`entity` or `other`), no dict, no key hashing of entities. Lifetime: ONE `relation()` call (and `appraise`/`can_eat` it calls). Dropped on return. Never across calls, ticks, or saves; it is not durable state and not stored on any entity or on a module.

## Why no per-entity or tick cache
Faction and species can change within a tick (`faction_set`, spawn, death, faction swaps through the resolver's `properties["faction_id"]`), so a tick or entity cache can be stale and would need invalidation hooks that nothing owns. Per-call scope needs none and cannot change an answer: the facts are read once, at the instant of the call, instead of up to 4 times at the same instant. The existing catalogue-keyed caches (species list, faction list, union) stay as they are; they hold catalogue data, not entity facts.

## Signatures (as approved: architecture-reviewer APPROVED_WITH_NOTES, rpg-designer OK with notes)
- Public `can_eat`, `refuses_body`, `appraise` keep their CURRENT signatures. Each is a thin wrapper that builds a fresh `_PairFacts` and calls a private `_can_eat` / `_refuses_body` / `_appraise`. `relation()` builds ONE `_PairFacts` and threads it through the private functions.
- `_PairFacts` is private: not exported, never accepted or returned by a public function. `tactical_rest`, `known_places` (`refuses_body_kind`) and every test call see no API change. `hostility.relation()` imports the private names from `appraisal` (same package, one call site).
- It is a perf device, not a shared mechanism: no other consumer is planned (truth identity must not spread; perceived identity comes at P6/P7).
- NO seeding from `source` in this version: the holder resolves facts itself through `facts()`. `faction_hostile` has early returns (perception, wild creature), so its resolve is not always there to share anyway. If the ratios still miss, seeding with an equivalence pin is the next proposal.
- No change to `src/core/food_taboos.py`, `BodyFacts`, `culture_taboos_of`, schema or data.

## Tests
(a) lifetime pin: a weakref to every holder built by relation(), can_eat and refuses_body is dead after the call; (b) the wrong-pair read is fresh and counted, and a gate-world relation() pass has 0 fallback reads; (c) the holder's BodyFacts equal `facts()` for the same bodies, including the legacy_fallback branch; (d) the existing laziness spy still passes unchanged.

## Risks
Answer-preserving by construction (facts read once instead of up to 4 times at the same instant); verified by trajectory equality (q96 equal; rerun with the kit). If q97 still misses 1.03 the next candidates are seeding from `source` and the perception gate (24 s of 166 s cumulative in q95). I make no ratio claim until measured.

## Two named smells for the fresh-eyes DESIGN section (rpg-planner, no change now)
1. `hostility.py` imports private names (`_appraise`, `_can_eat`, `_PairFacts`) across modules. The reviewer may suggest a package-private seam.
2. `_pair_fallback_reads` is a module-level mutable counter (a test-only observable of the wrong-pair read).
