---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES
date: 2026-12-17
tags: []
---

# R2 test draft (not in tests/; nothing run)

## What stops it today (read at 3699fa408)
`engine/hostility.py:103-104`: same species returns `Relation.NONE`, before the same-faction check at `:106-107`. `wild_beast_pack` holds wolf, spider and troll, so the faction check is what stops a troll hunting wolves of its pack (inferred). `engine/known_places.py:550` is a second species rule (no scavenging own kind).

## Pinning case (passes today; fails if the faction check goes without a declared-relation replacement, inferred)
Compiled-world fixtures as in `tests/unit/engine/test_hungry_wolf_hunts_prey_it_out_bands.py`: a hungry troll adjacent to a wolf, both faction `wild_beast_pack`, no other prey, day.

```python
def test_a_hungry_troll_does_not_prey_on_a_wolf_of_its_own_pack(troll_and_wolf):
    troll, wolf = troll_and_wolf
    state = AuthoritativeState(world_time=DAY_WORLD_TIME, tick=5, seed=1, entities={troll.id: troll, wolf.id: wolf})
    assert relation(troll, wolf, night=False, tick=state.tick) is Relation.NONE
    assert not any(s.available and s.kind is OpeningStepKind.HUNT for s in opening_steps(troll, state))
    assert LegalityServiceV2.verify_attack_legality(troll, wolf, state) == (False, ReasonCode.FRIENDLY_FIRE_ILLEGAL)
```

Whether "no predation" is still the wanted outcome for this pair after R2 is the designer's ruling (a wild faction declares no self-alliance); if it is not, this case inverts.

## Regression (pins the species rule, not R2's change)
```python
def test_two_hungry_wolves_adjacent_with_no_other_prey_do_not_prey_on_each_other(two_wolves):
    a, b = two_wolves
    state = AuthoritativeState(world_time=DAY_WORLD_TIME, tick=5, seed=1, entities={a.id: a, b.id: b})
    for me, other in ((a, b), (b, a)):
        assert relation(me, other, night=False, tick=state.tick) is Relation.NONE
        assert not any(s.available and s.kind is OpeningStepKind.HUNT for s in opening_steps(me, state))
        assert LegalityServiceV2.verify_attack_legality(me, other, state) == (False, ReasonCode.FRIENDLY_FIRE_ILLEGAL)
```

Fixtures: two compiled entities of the species from `frontier_living_world` seed 42, placed one tile apart, hunger `HUNT_HUNGER + 40`, `leash_radius=0.0`, readiness 100. The troll may need a world that compiles one; check when writing it.
