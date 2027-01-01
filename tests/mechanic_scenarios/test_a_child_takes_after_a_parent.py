"""A child's birth rank is the better of its own roll and what one parent hands on, through the real kernel's births check
(TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND). A human mother and a wolf mother, far apart, each with a litter of three due and a dead father.

The table is worked out by hand from the three draws of each child (seed 42, the child's number) and the rule of the plan, never by calling the rule:
the own roll falls on the odds 600, 250, 110, 35, 5 of 1,000; below 0.7 the parent draw takes the better parent; that parent hands on at most excellent;
below 0.5 the keeps draw keeps that rank, else it is one less.

| child    | own roll        | parent draw | keeps draw | result    | why                                                          |
|----------|-----------------|-------------|------------|-----------|--------------------------------------------------------------|
| 19 human | 0.287 common    | 0.490       | 0.441      | excellent | the better parent, legendary, hands on excellent at most; kept |
| 20 human | 0.574 common    | 0.900       | 0.794      | gifted    | the other parent, excellent, one less                        |
| 21 human | 0.178 common    | 0.181       | 0.795      | gifted    | the better parent, handed on as excellent, one less          |
| 22 wolf  | 0.099 common    | 0.926       | 0.218      | promising | the other parent, kept                                       |
| 23 wolf  | 0.923 gifted    | 0.358       | 0.176      | excellent | the better parent, kept, above its own roll                  |
| 24 wolf  | 0.998 legendary | 0.319       | 0.614      | legendary | lifted by its own roll                                       |
"""
import dataclasses

import pytest

from src.content.progression_settings import progression_settings
from src.core.birth_gift import BirthGift
from src.core.state import AuthoritativeState, PregnancyState
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import run_scenario

SEED = 42
FLAGS = {"no_frame_pacing": True, "no_replay": True}
FIRST_CHILD = 19
# (mother's id, father's id, species, faction, archetype, where the mother stands, mother's rank, father's rank)
FAMILIES = (
    (1, 3, "human", "town_council", "village_worker", (5.0, 5.0), "legendary", "excellent"),
    (2, 4, "wolf", "wild_beast_pack", "hungry_wolf", (40.0, 40.0), "legendary", "promising"),
)


def _children(*, gifted_parents: bool) -> dict[int, tuple[str, str]]:
    """{child's number: (species, rank)} of the two litters the births check of a running kernel bears."""
    bodies = []
    for mother_id, father_id, kind, faction, archetype, (x, y), mother_rank, father_rank in FAMILIES:
        properties = {"faction_id": faction, "archetype_id": archetype}
        mother = make_entity(mother_id, kind=kind, pos=(x, y), properties=dict(properties))
        pregnancy = PregnancyState(father_entity_id=father_id, conceived_tick=1, due_tick=2, litter_size=3,
                                   father_gift=BirthGift(father_rank) if gifted_parents else None)
        lifecycle = dataclasses.replace(mother.lifecycle, pregnancy=pregnancy, birth_gift=BirthGift(mother_rank) if gifted_parents else None)
        bodies.append(dataclasses.replace(mother, lifecycle=lifecycle))
        bodies.append(make_entity(father_id, kind=kind, pos=(x + 1.0, y), alive=False, properties=dict(properties)))

    def born(state: AuthoritativeState) -> dict[int, tuple[str, str]]:
        return {i: (e.kind, e.lifecycle.birth_gift.rank) for i, e in state.entities.items() if i >= FIRST_CHILD}

    run = run_scenario(make_state(entities=bodies, tick=29, seed=SEED, world_time=1200, next_entity_id=FIRST_CHILD),
                       ticks=3, observe=born, until=lambda state: bool(born(state)), seed=SEED, flags=FLAGS)
    return run.observed


def test_a_child_takes_after_a_parent_or_is_lifted_by_its_own_roll() -> None:
    """The table above."""
    assert _children(gifted_parents=True) == {
        19: ("human", "excellent"),
        20: ("human", "gifted"),
        21: ("human", "gifted"),
        22: ("wolf", "promising"),
        23: ("wolf", "excellent"),
        24: ("wolf", "legendary"),
    }


def test_control_without_gifts_on_the_parents_the_children_have_only_their_own_rolls() -> None:
    """The own roll column alone."""
    assert _children(gifted_parents=False) == {
        19: ("human", "common"),
        20: ("human", "common"),
        21: ("human", "common"),
        22: ("wolf", "common"),
        23: ("wolf", "gifted"),
        24: ("wolf", "legendary"),
    }


def test_control_with_one_possible_rank_every_child_is_common(monkeypatch: pytest.MonkeyPatch) -> None:
    """The rule switched off: only the lowest rank has odds and the parents have none to hand on."""
    settings = progression_settings()
    ranks = tuple(dataclasses.replace(row, odds=row.odds if place == 0 else 0) for place, row in enumerate(settings.birth_talent.ranks))
    one_rank = dataclasses.replace(settings, birth_talent=dataclasses.replace(settings.birth_talent, ranks=ranks))
    monkeypatch.setattr("src.content_semantics.birth_talent.progression_settings", lambda: one_rank)
    assert {rank for _, rank in _children(gifted_parents=False).values()} == {"common"}
