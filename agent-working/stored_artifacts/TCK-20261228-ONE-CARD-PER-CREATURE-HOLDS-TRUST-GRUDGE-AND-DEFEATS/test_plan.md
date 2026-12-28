---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261228-ONE-CARD-PER-CREATURE-HOLDS-TRUST-GRUDGE-AND-DEFEATS
artifact_type: test_plan
date: 2026-12-29
tags: [social, cooperation]
---

# Test Plan

Nothing here has been run. Expected values are worked out from the source.

## 1. New unit tests

**`tests/unit/core/test_creature_cards.py`**
- `card_of` for a stranger: an empty card with that id; the store is unchanged.
- `known_ids`: a card with only a grudge, only a defeat, only a refusal or only a feeling is **not** in it; a card with trust 0.0 is.
- `regard_in`: feeling when present, also when it is 0.0; else trust; else 0.
- `keep_strongest`, with a limit given by the test: at the limit nothing goes; one above, the weakest goes; a fresh weak stranger enters; family and a sworn enemy stay against a stronger stranger; a mother of 17 children still gives a card to an attacker; two attackers that strike in turn at a body with 15 stronger old cards both keep a growing grudge; equal strength, the older tick goes; equal tick, the higher id goes; the result does not depend on insertion order.

**`tests/unit/social/test_relationships.py`** (additions)
- One blow: feeling -0.1, familiarity 0.05, grudge = damage share, trust still absent.
- One update with more new attackers than the limit leaves exactly the limit.
- An update that names no creature keeps the same `cards` object.
- `renewed_tick`: set on every touched card, not on others; an update that names a creature without a tick is refused.
- Family: set at birth in both directions, kept after a blow.

**`tests/unit/content/test_creature_card_settings.py`**: loads; a changed value changes the catalog fingerprint; bad values are refused; no shipped number pinned.

**Observability:** a body that gets only a grudge gives no `social_memory_created`; a first trust value gives one.

## 2. The static fence
`tests/static/test_creature_cards_are_read_in_one_place.py`, an AST scan of `src/`:

| Rule | Allowed |
|---|---|
| attribute `cards` on a social record, or `getattr` with that name | `core/creature_cards.py`, `core/models/social.py`, `process_update`, `social_canonical_dict`, `builder.social`, the checkpoint converter |
| a call of `cards_of` | `known_ids`, combat synergy, heir selection, fingerprint |
| the seven old names, as attribute or keyword | `checkpoint_schema.py` as strings; the campaign record's own `relationship_scores` |

If `cards` is used by an unrelated class, match on `.social.cards` and on names bound to a social record. The test proves itself on source strings: one that must be caught and one that must pass per rule. Its docstring states what it misses: `vars`, `asdict`, `attrgetter`.

## 3. Old checkpoint
`tests/unit/engine/test_checkpoint_creature_cards.py`, on a file **saved by the base commit** (built once from a real compiled world plus one social write of each sort, kept as a fixture; not hand-written):
- it loads, and each body has the same trust, feeling, familiarity, grudge, defeats, refusals, role and sworn enemies as a JSON dump saved beside it;
- a creature found only in the grudge record gets a card, and is not in `known_ids`;
- a body with 20 creatures holds 20 after loading and 16 after its next social write;
- a file with neither old records nor `cards` is refused by name;
- save and load of a new file gives an equal state and hash;
- the clean-up's own old-checkpoint tests stay green.

## 4. The scene
`tests/mechanic_scenarios/test_a_body_keeps_one_card_per_creature.py`: real kernel, default flags, `run_with_control`, kinds `HERO` and `wolf`.
- **Setup:** the subject holds 16 cards: one family card with a weak feeling and 15 acquaintances, all last renewed more than 300 ticks ago. An attacker that is a stranger stands beside it.
- **Treatment:** the attacker strikes. **Control:** the same place, and the attacker is kept from acting.
- **Final result, treatment:** exactly 16 cards; the attacker has one, with a grudge above 0 and `renewed_tick` within the run; the family card is there; the weakest acquaintance is gone. **Control:** the 16 cards are unchanged.
- `check_setup` proves that 16 cards stand at the start and that a blow landed in the treatment only.
- Second case, the same decision: with two known creatures, the action chosen after the blow equals the one saved from the base commit.

## 5. Existing tests
**To restage** (steps 4 to 8): the 74 files that name the old records. Only setup and access change, never an expected number. The cases of `check_nemesis_promotion` stay as they are. Tests of `familiarity_delta` and `relationship_score` go with the dead code, and the ticket lists each one.

**Must stay green unchanged:** `tests/architecture/test_social_write_paths.py`; `tests/unit/domains/faction/test_faction_sentiment.py` in its expectations; the trust scale contract test; presenter and API tests; campaign file tests; grief tests; `tests/simulation_quality`.

**Hash:** a v7 fixture digest; "v6 is v7 with the old keys"; no stale canonical cache after a real run.

## 6. Runs on the host (queue slot needed)
1. **Equality, after step 9 and after step 10:** old and new code, same seeds, daily worlds with several kinds. Reuse the pattern of the clean-up's `equality_arm.py`: project both states to one form, without `renewed_tick` and `family`, and compare per tick. Any difference while every body knows at most 16 stops the work.
2. **Before arm, for the numbers not known today:** the largest number of creatures one body knows, and how often a grudge reaches 3.0. If no body passes 16, say so in the PR: the limit is then shown by the scene only.
3. **Speed:** tick time at 500 creatures, before and after.
4. **Behaviour kit** with the slow tests of the touched domains; collected equals ran.

5. **Who knows more than 16** (asked by the lead, 2026-12-29), before step 10 and on the code without the limit: a throwaway script runs two worlds of the daily batch for 7,200 ticks and counts the bodies whose old records name more than 16 others, by kind, with the largest number seen. The saved daily files do not hold it. The PR body gives the number: those are the bodies whose decisions may change.
