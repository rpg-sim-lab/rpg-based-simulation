---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261227-THE-BIRTH-TEST-WAITS-FOR-A-BIRTH-BY-CHANCE
artifact_type: plan
date: 2027-01-01
tags: [testing]
---

# Plan: a staged pair conceives and bears young

Why it is built this way is in the ticket's Approach. Only test files and the list of known reds change.

## Steps

1. New file `tests/mechanic_scenarios/test_a_staged_pair_conceives_and_bears_young.py`.
   - A helper finds the start: from a fixed tick on, the first check of the births at which the draw of this seed, tick and mother is under her kind's chance. The draw number comes from the births code, the chance and the times from the catalog.
   - The scene: mother and mate of one kind, grown, fed, healthy, each with a birth gift, a few tiles apart, no other body. For the person kind also the bond its mate gate asks for.
   - Run it with the shared scenario helper until the young are born, at most the kind's carrying time and a few checks more.
   - Two kinds: one person kind, one that is not a person.
2. Assertions, per kind: the pregnancy names the mate and ends after the kind's own time; the young name both parents; each young's gift passes the same checks as in the old test.
3. Control: the same start and pair, the mate a child. No pregnancy and no young in the same time.
4. Remove `test_a_real_birth_produces_a_correctly_blended_genetic_profile_within_range` with its imports, constant and docstring part from `tests/simulation_quality/test_reproduction_cohort_seeding_corpus.py`. The migration threshold test stays.
5. Remove the row of that test from `tools/test_architecture/slow_known_reds.yaml`.
6. Queued check from the rulings; ticket sections.

## Scope guards

- Nothing in `src/`, `data/` or `config/`. No chance, rate or time is patched.
- If a correctly staged pair bears nothing, stop and report it.

## Acceptance criteria

| criterion | shown by |
|---|---|
| no birth by chance, no host speed | steps 1 and 3, pinned governor and sequential executor of the scenario helper |
| the checks of the inherited gift are unchanged | step 2 |
