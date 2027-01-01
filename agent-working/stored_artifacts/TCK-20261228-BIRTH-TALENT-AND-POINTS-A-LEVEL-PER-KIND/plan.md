---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND
artifact_type: plan
date: 2026-12-29
tags: []
---

# Plan

A body is born with a rank that gives it more points a level, and it takes after a parent. After `TCK-20261229-EACH-KIND-GROWS-AT-ITS-OWN-PACE`. One pull request. The planner cut the work into five worker runs: (1) step 2, the rule alone; (2) steps 3 and 4 without the clean-up; (3) the clean-up (`GeneticsSystem`, the corpus test) and the family scene of step 1; (4) step 5; (5) steps 6 to 8.

## The rule

- **Own roll:** one draw against the ranks' odds.
- **The family:** the child takes after one parent, the better one in 7 of 10 births. That parent hands on its rank, but never more than "excellent". Half the time the child gets that, otherwise one rank less, never below the lowest.
- **The rank is the better of the two.** A body without parents has only its own roll.

## Shape

- **The record:** `BirthGift(rank)` in `src/core/birth_gift.py`, frozen. It takes the place of the six multipliers: `LifecycleComponent.birth_gift` for `genetic_profile`, `PregnancyState.father_gift` for `father_genetic_profile`. None reads as the lowest rank.
- **The rule's one home:** new `src/content_semantics/birth_talent.py` (planned in `src/progression`; moved in run 4, because the world compiler may not import that layer):
  - `own_gift(world_seed, body_id)`;
  - `child_gift(mother, father, world_seed, child_id)`, where the parents' gifts go in and not the bodies: the father may be dead;
  - `extra_points(gift)`;
  - `potential(species, gift)`, for people who watch. `level_points` moved from the engine to `src/content_semantics/level_points.py`, so the rule and the records may both read it (run 5; run 1 had passed numbers in instead).
- **One step at the end of every maker:** `with_birth_gift(body, gift)`, like `with_home_given`. The birth traits will add their effect on the stats in this one function, so no maker changes again. It lives beside the rule. Calling it on a body that has a gift returns the body as it is, so calling it twice changes nothing.
- **The use:** `choose_level_up_growth` adds `extra_points` to the points the body places. Nothing else reads the gift.
- **The draws:** `Domain.PROGRESSION`, tick 0, the body's own number, sub ids 256 apart and above those of the level-up choice: 4,096 the own roll, 4,352 which parent, 4,608 whether the rank is kept (three draws are enough; run 1). A child's draws use the child's number, so brothers of one litter differ.

## The data

A block `birth_talent` in the progression settings:

| Rank | Odds of 1,000 | Extra points a level |
|---|---|---|
| common | 600 | 0 |
| promising | 250 | 1 |
| gifted | 110 | 2 |
| excellent | 35 | 3 |
| legendary | 5 | 5 |

with `takes_after_better: 0.7`, `keeps_rank: 0.5`, `highest_handed_on: excellent`. The order of the rows is the order of the ranks. The odds are weights, so a new rank is one new row. Same odds for every kind: the kind's own difference is its points a level.

**Refused at load:** two ranks of one name; extra points that do not rise; an unknown `highest_handed_on`; no rank with odds above 0; a first rank with extra points.

**Refused at restore:** a saved gift whose rank has no row any more, on a body or on a pregnancy, naming the body and the rank. It never falls back to the lowest rank in silence. A campaign survivor's record is held to the same.

## What a watcher sees

- The birth event names the rank (`talent`).
- The body row of the review record has `talent` and `potential`, for everybody, founders too. The potential is worked out when the row is written: round(100 x the kind's points / the general points) + round(100 x the extra points / the general points). A common human is 100, a gifted one 117, a common troll 125.
- The review page shows both for the chosen body, and leaves the line out for an old file.
- Counting ranks and growth by kind in the daily report reads that row. The report belongs to testing-planner: tell it the two keys, do not edit its tool here.

## Steps

Run A1, the record, the rule, the births, the saves:
1. The family scenes, red.
2. `BirthGift`, the settings block with its refusals, `birth_talent.py`.
3. The two fields change place, with `FieldRule`s: an old profile, or none, becomes no gift. `GeneticProfile` stays in its module, a bare class with its six fields in their order, for reading old files; one comment. `GeneticsSystem`, `_combined_genetics`, `genetic_profile_set` and their tests go; `birth_record` takes the ready gift.
4. The births: `birth_record` and `build_newborn` take the child's gift; the pregnancy carries the father's.

Run A2, the other makers:
5. The compiler's founders, the spawners and the old guard, the campaign's heroes and survivors.

Run B, the effect and the watching:
6. The extra points in the level-up.
7. Event, body row, page.
8. Docs: chapter 01 (the section on genetic inheritance becomes "Birth talent"), chapter 05 (births), the lifecycle contract's genetics part, `docs/core/entities.md`, the review record's row; the mechanism row `genetics_aptitude`.

## Not in this change

Birth traits. What an elder or a teacher sees in a child. Choosing a mate by talent. The unused skill calculation in the genetics file.

## Hazards

- **Nobody may decide by it.** Neither the rank nor the potential may be read by cognition, combat or trade code. A guard test lists the readers.
- The own roll must not use the birth's tick: a body's rank follows from the world's seed and its number alone, so a founder's can be worked out again.
- `NewbornBirth`, `PregnancyState` and the profile stand in many test bodies; a helper for the tests saves most of the edits.
- `test_genetics.py` demands a real caller of `_combined_genetics` and the public facade test imports `GeneticsSystem`: both move to the new rule.
- Other tests that break, and what becomes of each:
  - `test_reproduction_cohort_seeding_corpus.py` is **extra slow, so a kit does not show it red**. It asserts today that a real birth in frontier has six blended numbers within 0.8 to 1.3. Afterwards: the born body has a gift with a rank of the data, not below one step under the lower parent's capped rank, and not legendary unless its own roll says so. Rewrite it in run A1 and run it once by hand. If it cannot be run before the merge, it gets a row in `slow_known_reds.yaml` with this ticket and a date.
  - `test_birth_record_world_seed.py`: its subject, the seed of the mixing, is gone. The seed's effect moves to the tests of the rule; the row that a body without parents keeps its birth tick stays.
  - `state_digest_probe.py`: its list of modules gets the new record's module.
  - `test_component_patch_apply_parity.py`: the birth row checks that the gift arrives unchanged through the authoritative apply.
  - `test_newborn_role_through_the_real_compile.py`: the birth it builds takes gifts instead of profiles; what it asserts stays.
- The class of an old pickle must stay importable under its old path.
- `species_builder` is used by survivors too: give the gift in the runner and in the rebuild, not inside it, or a survivor is rolled anew.

## What moves

Every hash, once. Four bodies in ten grow faster: a gifted human has 18 points more than a common one at level 10, a legendary one 45. In long worlds the share of common bodies falls from 60 to about 17 in 100 over about ten generations, for every kind alike. Listed, not tuned.

## Shared mechanism

The birth gift of a body and its one place at the end of making a body. Users to come: birth traits, and what elders see. Design-fit review of this plan before code (2026-12-29): fits, with notes, all taken in; of the finished code (2026-12-29): fits, with notes for the birth traits.

## Revert

Revert the pull request. A checkpoint written in between is then refused, as with every removed field.
