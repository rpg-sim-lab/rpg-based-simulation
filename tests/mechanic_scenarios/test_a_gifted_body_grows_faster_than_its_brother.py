"""A birth rank adds points to every level (TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND).

Real kernel, default flags, seed 42, one tick. Of a human and of a wolf, two bodies that differ only in number and gift, common and
gifted, each kill the body beside them and gain the same levels. The gifted one places 2 points more per level. Control: with the
gift's points read as 0 by the level-up, the brothers place the same number.
"""
from __future__ import annotations

import dataclasses
from typing import Any, List, Optional, Tuple

import pytest

from src.core.birth_gift import BirthGift
from src.core.state import AuthoritativeState, TaskComponent
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import run_scenario

pytestmark = [pytest.mark.domain("progression"), pytest.mark.level("scenario"), pytest.mark.usefixtures("blows_land_at_once")]

TARGET = 2
#: Kind: (the striker's side), (the struck body's kind and side).
SIDES = {"human": (("town_council", "village_worker"), ("orc", "orc_clan", "orc_brute")),
         "wolf": (("wild_beast_pack", "hungry_wolf"), ("human", "town_council", "village_worker"))}
#: The wolf strikes for a reason of its own: it is hungry and the body beside it is food (decisions 44, 47).
HUNGER = {"human": 0.0, "wolf": 85.0}
#: Kind: the numbers of the common brother and of the gifted one.
BROTHERS = {"human": (1, 3), "wolf": (4, 5)}


def _scene(kind: str, body_id: int, rank: str) -> AuthoritativeState:
    (faction, archetype), (other_kind, other_faction, other_archetype) = SIDES[kind]
    body = make_entity(body_id, kind=kind, pos=(0.0, 0.0), hp=100, max_hp=100, atk=50, def_stat=0, readiness=100, attack_range=1,
                       hunger=HUNGER[kind], sleep_debt=0.0, properties={"faction_id": faction, "archetype_id": archetype})
    body = dataclasses.replace(
        body,
        identity=dataclasses.replace(body.identity, evolution_level=1, evolution_points=99),
        aptitude=dataclasses.replace(body.aptitude, str_apt=1.0, vit_apt=1.0, end_apt=1.0, agi_apt=1.0, per_apt=1.0, spi_apt=1.0),
        lifecycle=dataclasses.replace(body.lifecycle, birth_gift=BirthGift(rank)),
        task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": TARGET}),
    )
    other = make_entity(TARGET, kind=other_kind, pos=(1.0, 0.0), hp=1, max_hp=100, atk=1, def_stat=0, readiness=0, hunger=0.0, sleep_debt=0.0,
                        properties={"faction_id": other_faction, "archetype_id": other_archetype})
    return make_state(entities=[body, other], tick=20, seed=42, world_time=1200)


def _gained(kind: str, body_id: int, rank: str) -> Tuple[int, int]:
    """(levels gained, attribute points placed) in the final state."""
    run = run_scenario(_scene(kind, body_id, rank), ticks=1, observe=lambda s: None, seed=42)
    before, after = run.initial_state.entities[body_id], run.final_state.entities[body_id]
    levels = after.identity.evolution_level - before.identity.evolution_level
    assert levels > 0, f"the staged kill gave no level: {after.identity.evolution_level}"
    return levels, sum(getattr(after.attributes, a) - getattr(before.attributes, a) for a in ("strength", "vitality", "endurance", "agility", "perception", "spirit"))


def _brothers(kind: str) -> Tuple[int, int, int]:
    """(levels each gained, the common one's points, the gifted one's points)."""
    common, gifted = BROTHERS[kind]
    levels, plain = _gained(kind, common, "common")
    gifted_levels, more = _gained(kind, gifted, "gifted")
    assert gifted_levels == levels
    return levels, plain, more


@pytest.mark.parametrize(("kind", "a_level"), [("human", 12), ("wolf", 11)])
def test_a_gifted_body_places_two_points_more_a_level_than_its_common_brother(kind: str, a_level: int) -> None:
    """A common human places 12 a level and a common wolf 11; gifted adds 2."""
    levels, plain, more = _brothers(kind)
    assert (plain, more) == (a_level * levels, (a_level + 2) * levels)


@pytest.mark.parametrize(("kind", "a_level"), [("human", 12), ("wolf", 11)])
def test_control_without_the_gifts_points_the_brothers_place_the_same(monkeypatch: pytest.MonkeyPatch, kind: str, a_level: int) -> None:
    """The same scene with the level-up reading 0 for every gift."""
    asked: List[Optional[BirthGift]] = []

    def nothing(gift: Optional[BirthGift], settings: Any = None) -> int:
        asked.append(gift)
        return 0

    monkeypatch.setattr("src.engine.level_up_choice.extra_points", nothing)
    levels, plain, more = _brothers(kind)
    assert plain == more == a_level * levels
    assert BirthGift("gifted") in asked, asked
