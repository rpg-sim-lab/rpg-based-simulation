"""A kind says how many points a level is worth (Bible ch01, Level Up Rewards; TCK-20261229-EACH-KIND-GROWS-AT-ITS-OWN-PACE).

Real kernel, default flags, seed 42, one tick: a wolf and an orc each kill the body beside them and reach level 2. The wolf places 11
points, the orc 13, both 2 of them on endurance. Control: the same two kinds without the number on their rows place 12 each.
"""
from __future__ import annotations

import dataclasses
from typing import Any, Dict, List, Tuple

import pytest

from src.core.state import AuthoritativeState, TaskComponent
from src.engine.behavior_consumers import get_kind_properties
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import run_scenario

pytestmark = [pytest.mark.domain("progression"), pytest.mark.level("scenario")]

TARGET = 2
SIDES = {"orc": (("orc_clan", "orc_brute"), ("town_council", "village_worker")),
         "wolf": (("wild_beast_pack", "hungry_wolf"), ("town_council", "village_worker"))}
#: The wolf strikes for a reason of its own: it is hungry and the body beside it is food (decisions 44, 47).
HUNGER = {"orc": 0.0, "wolf": 85.0}


def _scene(kind: str) -> AuthoritativeState:
    (faction, archetype), (other_faction, other_archetype) = SIDES[kind]
    body = make_entity(1, kind=kind, pos=(0.0, 0.0), hp=100, max_hp=100, atk=50, def_stat=0, readiness=100, attack_range=1,
                       hunger=HUNGER[kind], sleep_debt=0.0, properties={"faction_id": faction, "archetype_id": archetype})
    body = dataclasses.replace(
        body,
        identity=dataclasses.replace(body.identity, evolution_level=1, evolution_points=99),
        aptitude=dataclasses.replace(body.aptitude, str_apt=1.0, vit_apt=1.0, end_apt=1.0),
        task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": TARGET}),
    )
    other = make_entity(TARGET, kind="human", pos=(1.0, 0.0), hp=1, max_hp=100, atk=1, def_stat=0, readiness=0, hunger=0.0, sleep_debt=0.0,
                        properties={"faction_id": other_faction, "archetype_id": other_archetype})
    return make_state(entities=[body, other], tick=20, seed=42, world_time=1200)


def _gained(kind: str) -> Tuple[int, int]:
    """(attribute points in all, endurance points) of the level-up in the final state."""
    run = run_scenario(_scene(kind), ticks=1, observe=lambda s: None, seed=42)
    before, after = run.initial_state.entities[1], run.final_state.entities[1]
    assert after.identity.evolution_level == 2, f"the staged kill did not reach level 2: {after.identity.evolution_level}"
    grown: Dict[str, int] = {a: getattr(after.attributes, a) - getattr(before.attributes, a) for a in ("strength", "vitality", "endurance")}
    return sum(grown.values()), grown["endurance"]


def test_a_wolf_places_eleven_points_and_an_orc_thirteen() -> None:
    """Eleven and thirteen points, two of each on endurance."""
    assert (_gained("wolf"), _gained("orc")) == ((11, 2), (13, 2))


def test_control_without_the_numbers_both_place_twelve(monkeypatch: pytest.MonkeyPatch) -> None:
    """The same scene with the number taken off both rows."""
    stripped: List[str] = []

    def without_the_number(species_id: str) -> Tuple[Any, Any]:
        species, body = get_kind_properties(species_id)
        stripped.append(species_id)
        return species.model_copy(update={"points_a_level": None}), body

    monkeypatch.setattr("src.engine.level_up_choice.get_kind_properties", without_the_number)
    assert (_gained("wolf"), _gained("orc")) == ((12, 2), (12, 2))
    assert {"wolf", "orc"} <= set(stripped), stripped
