"""A body that sees a stronger one and has the coin walks to it, pays and gains one lesson; without the coin it stays, and at the ceiling it stays.
(TCK-20261226-A-BODY-TAKES-A-LESSON-FROM-A-STRONGER-ONE)

Two species (a human and an elf), each a compiled body with the drives of a protector, fed and rested on calm land nobody holds. The teacher is a copy of the student a few tiles off, levels up
and with no drive of its own. The kept-back coin comes from the coin settings (``engine.coin_reserve``); the scene sets its own, so the sums do not move with that value."""
from __future__ import annotations

from dataclasses import replace
from functools import lru_cache
from typing import Tuple

import pytest

from src.content.strength_settings import strength_settings
from src.core.strategic import GoalKind, ProjectEnd
from src.engine import lesson
from src.engine.legality import LegalityServiceV2
from src.engine.spatial_query import SpatialQueryService
from tests.helpers.clock import DAWN_WORLD_TIME
from tests.helpers.scenario import compile_world, empty_inventories, run_with_control
from tests.helpers.staging import at, at_time, pick_body, stage

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("scenario")]

WORLD, SEED = "frontier_extended", 42
SPECIES = ("human", "elf")
DRIVEN, IDLE = "disciplined_protector", "cautious_forager"
APART = 5
WALK = 600              # under a day and under the rest of an ended errand
RESERVE, COIN = 20, 100
TEACHER, SECOND = 950_002, 950_003


@pytest.fixture(autouse=True)
def _reserve(monkeypatch):
    monkeypatch.setattr(lesson, "coin_reserve", lambda: RESERVE)


@lru_cache(maxsize=1)
def _compiled():
    return compile_world(WORLD, SEED)


def _values():
    return strength_settings().acts.lesson


@lru_cache(maxsize=1)
def _sites() -> Tuple[Tuple[float, float], ...]:
    """A start tile, the tile ``APART`` east of it and the one south of the start, all open."""
    state = _compiled()

    def usable(point):
        return SpatialQueryService.get_region_at(state, point) is not None and LegalityServiceV2.is_statically_open(point, state)

    for body in state.entities.values():
        x, y = (int(v) for v in body.navigation.position)
        sites = ((float(x), float(y)), (float(x + APART), float(y)), (float(x), float(y + 1)))
        if all(usable(p) for p in sites):
            return sites
    raise LookupError("no open tiles in the world")


def _made(body, *, body_id: int, site: int, level: int, points: int, coin: int, profile: str):
    memory = body.cognition.memory
    memory = replace(memory, spatial=replace(memory.spatial, known_places={}))
    properties = {**body.identity.properties, "drive_profile_id": profile}
    return replace(body, id=body_id, navigation=replace(body.navigation, position=_sites()[site], target=None), cognition=replace(body.cognition, memory=memory),
                   identity=replace(body.identity, evolution_level=level, evolution_points=points, properties=properties),
                   biological=replace(body.biological, hunger=0.0, sleep_debt=0.0, well_rested_until=-1), inventory=replace(body.inventory, gold=coin))


def _scene(body_id: int, *, teacher_level: int = 3, level: int = 1, points: int = 0, coin: int = COIN, second: bool = False):
    def apply(state):
        body = state.entities[body_id]
        student = _made(body, body_id=body_id, site=0, level=level, points=points, coin=coin, profile=DRIVEN)
        bodies = {body_id: student, TEACHER: _made(body, body_id=TEACHER, site=1, level=teacher_level, points=0, coin=0, profile=IDLE)}
        if second:
            bodies[SECOND] = _made(body, body_id=SECOND, site=2, level=level, points=points, coin=coin, profile=DRIVEN)
        calm = {region_id: replace(region, hazard_level=0.0, owner_faction_id=None) for region_id, region in state.regions.items()}
        return replace(state, entities=bodies, buildings={}, building_tiles={}, resource_nodes={}, ground_items={}, corpses={}, regions=calm, town_center=None)

    return stage(empty_inventories, at_time(DAWN_WORLD_TIME), at(body_id, _sites()[0]), apply)


def _ends(body):
    return [p.ended_by for p in body.strategic.projects.values() if p.kind == GoalKind.STRENGTH]


def _lessons(state):
    return [t for t in state.processed_transaction_ids if t.startswith("lesson:")]


def _run(body_id: int, treatment, control, check=lambda state, arm: True):
    def observe(state):
        return {i: state.entities[i] for i in (body_id, TEACHER, SECOND) if i in state.entities}, _lessons(state)

    return run_with_control(_compiled, ticks=WALK, seed=SEED, check_setup=check, stage_treatment=treatment, stage_control=control, observe=observe)


@pytest.mark.parametrize("teacher_level", (2, 3))
@pytest.mark.parametrize("species", SPECIES)
def test_a_body_with_the_coin_takes_one_lesson_and_one_without_it_never_walks(species, teacher_level):
    body_id = pick_body(_compiled(), species=species)

    result = _run(body_id, _scene(body_id, teacher_level=teacher_level), _scene(body_id, teacher_level=teacher_level, coin=RESERVE + _values().price - 1))

    bodies, lessons = result.treatment.observed
    student, teacher = bodies[body_id], bodies[TEACHER]
    assert _ends(student) == [ProjectEnd.ARRIVED] and len(lessons) == 1
    assert (student.identity.evolution_level, student.identity.evolution_points) == (1, _values().xp)
    assert (student.inventory.gold, teacher.inventory.gold) == (COIN - _values().price, _values().price)
    without, none = result.control.observed
    assert _ends(without[body_id]) == [] and none == [] and without[body_id].inventory.gold == RESERVE + _values().price - 1


@pytest.mark.parametrize("species", SPECIES)
def test_at_the_ceiling_there_is_no_walk_and_no_coin_moves(species):
    body_id = pick_body(_compiled(), species=species)

    result = _run(body_id, _scene(body_id, level=2, points=281), _scene(body_id))

    bodies, lessons = result.treatment.observed
    assert _ends(bodies[body_id]) == [] and lessons == []
    assert (bodies[body_id].inventory.gold, bodies[TEACHER].inventory.gold) == (COIN, 0)
    assert len(result.control.observed[1]) == 1


@pytest.mark.parametrize("species", SPECIES)
def test_two_students_of_one_teacher_both_pay_and_no_coin_is_made_or_lost(species):
    body_id = pick_body(_compiled(), species=species)

    result = _run(body_id, _scene(body_id, second=True), _scene(body_id))

    bodies, lessons = result.treatment.observed
    assert len(lessons) == 2
    assert bodies[TEACHER].inventory.gold == 2 * _values().price
    assert sum(b.inventory.gold for b in bodies.values()) == 2 * COIN
