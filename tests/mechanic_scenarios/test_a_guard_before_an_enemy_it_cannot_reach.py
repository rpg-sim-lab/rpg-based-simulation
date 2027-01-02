"""A guard before a walled-in enemy stands no longer than it did while the enemy itself counted as somebody waiting at its place (divergence 2.220).

The control puts that reading back: the walk's give-up takes the chased body as an occupant again.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace
from typing import Iterator, Tuple

import pytest

from src.core.state import AuthoritativeState, EntityState
from src.engine import movement
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import run_scenario

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("mechanic_scenario"), pytest.mark.usefixtures("blows_land_at_once")]

GUARD, ENEMY = 1, 2
AT, ENEMY_AT = (40.0, 40.0), (44.0, 40.0)
TICKS = 600


def _body(body_id: int, pos: Tuple[float, float], kind: str, faction: str, archetype: str, *, atk: int) -> EntityState:
    return make_entity(body_id, kind=kind, pos=pos, hp=300, max_hp=300, atk=atk, def_stat=5, readiness=100, attack_range=1,
                       properties={"faction_id": faction, "archetype_id": archetype})


def _world() -> AuthoritativeState:
    guard = _body(GUARD, AT, "human", "town_council", "frontier_guard", atk=30)
    enemy = _body(ENEMY, ENEMY_AT, "orc", "orc_clan", "orc_brute", atk=10)
    x, y = int(ENEMY_AT[0]), int(ENEMY_AT[1])
    ring = {(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - {(x, y)}
    return replace(make_state(entities=[guard, enemy], tick=1, seed=42, world_time=DAY_WORLD_TIME, town_center=(200.0, 40.0)), blocked_tiles=ring)


def _row(state: AuthoritativeState):
    guard = state.entities[GUARD]
    project = guard.strategic.projects.get(guard.strategic.current_project_id or "")
    return None if project is None else str(getattr(project.kind, "value", project.kind)), guard.navigation.position


def _ticks_standing_in_the_fight(trace) -> int:
    """The ticks spent on an unchanged tile while the fight was the current project (a stand under another goal, a rest, is that goal's)."""
    return sum(1 for before, row in zip(trace, trace[1:]) if row[0] == "combat_engage" and row[1] == before[1])


def _ticks_in_the_fight(trace) -> int:
    return sum(1 for kind, _ in trace if kind == "combat_engage")


@contextmanager
def _chased_body_waits_too() -> Iterator[None]:
    current = movement._place_occupied
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(movement, "_place_occupied", lambda tile, entity, context, quarry_id=None: current(tile, entity, context))
        yield


def _run():
    return run_scenario(_world(), ticks=TICKS, observe=_row, trace=_row)


def test_a_guard_before_a_walled_in_enemy_stands_no_longer_than_before():
    now = _run()
    with _chased_body_waits_too():
        before = _run()

    assert _ticks_in_the_fight(now.trace) >= 1, "setup: the guard took up the fight"
    assert _ticks_standing_in_the_fight(now.trace) <= _ticks_standing_in_the_fight(before.trace), (_ticks_standing_in_the_fight(now.trace), _ticks_standing_in_the_fight(before.trace))
    assert _ticks_in_the_fight(now.trace) < _ticks_in_the_fight(before.trace), (_ticks_in_the_fight(now.trace), _ticks_in_the_fight(before.trace))
