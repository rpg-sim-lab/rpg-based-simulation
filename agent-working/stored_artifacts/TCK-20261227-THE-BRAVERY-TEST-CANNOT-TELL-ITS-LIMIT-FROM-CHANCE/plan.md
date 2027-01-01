---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261227-THE-BRAVERY-TEST-CANNOT-TELL-ITS-LIMIT-FROM-CHANCE
artifact_type: plan
date: 2027-01-01
tags: [testing]
---

# Plan: a scene shows that the braver body starts the fight

Step 1, this run. New file `tests/mechanic_scenarios/test_the_braver_of_two_equal_bodies_starts_the_fight.py`; nothing else in `tests/` changes, nothing in `src/`, `data/` or `config/`.

1. **Stage.** One observer of a people and one foe of a people it may attack, in sight, about five tiles apart, by day, in a region with room to walk away, no companions, nobody hurt, full stamina, an ordinary fixed caution. The foe is inert (`tests/helpers/held_still.py`). Observers of three kinds: human, goblin, orc. Only the bravery of the observer differs between the arms. Use `tests/helpers/scenario.py`; take the child scene as the pattern for an unprovoked start.
2. **The gap.** The foe's strength is set so that the observer's own judgement (`judge_power`, called on the staged state) gives the wanted band gap; the test asserts that gap before it runs.
   - winning: the foe is weaker;
   - hopeless: the widest gap to a stronger foe;
   - in between: not a fixed gap. A helper in the file asks the game's own pure comparison (the functions `decide` uses, on the staged state) for bravery 0 and 1 at each gap and takes the gap where the answers differ. If a retune leaves none, the test fails with the answers per gap.
3. **The choice** is the first one the observer makes about the foe, read from its project and held intent. Not starting means: no fight project and no blow in the whole run of the scene (about 30 ticks).
4. **Rows**, for each kind: winning odds, bravery 0 and 1 both start; hopeless odds, neither starts; in between, bravery 1 starts and 0 does not; in between, over bravery 0, 0.25, 0.5, 0.75, 1 the choice switches once and never back.
5. **Control 1:** two runs with equal bravery and everything else equal make the equal choice (bravery 1 both, bravery 0 both).
6. **Control 2:** with the two bravery weights of the decision data at 0 (resolve and motive), the in-between row shows no difference between bravery 0 and 1. Put the changed settings where every reader sees them, in the cache of `src/content/decision_settings.py`, with `monkeypatch`, and assert through `decision_settings()` that they are in force.
7. No `slow` marker unless the whole file takes longer than 20 seconds.

Step 2, later and not in this run: the world-wide ratio. Its limit changes only on the owner's decision. Its test, its limit and its row in `slow_known_reds.yaml` stay untouched.

If a kind cannot start on any foe for a reason other than bravery, take another people and say why. If a row fails because the game does otherwise, stop and report it with the numbers; do not soften the row.
