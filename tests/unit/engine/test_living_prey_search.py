"""Living game is one more thing a meat eater's food search looks for (ch04 "Known places"; PERC-02, SURV-06): it may open a search and never closes one that is open without it."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, RegionState
from src.core.strategic import (
    SEARCH_TARGET_ID,
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.core.updates import StateUpdate
from src.engine import known_places as kp
from src.engine.known_places import (
    PROBE_NIGHT,
    PROBE_NONE_SEARCHABLE,
    PROBE_OK,
    PROBE_TOO_DARK,
    KnownPlacesPhase,
    is_night_mark,
    place_due,
    search_probe,
)
from tests.helpers.clock import DAY_WORLD_TIME

S = perception_settings()
HUNGRY = S.search_night_hunger_line
FED = HUNGRY - 1.0
NIGHT_WORLD_TIME = 0


def _body(kind: str, hunger: float, eid: int = 1):
    entity = V2EntityBuilder(eid).kind(kind).location(28.0, 28.0).build()
    objective = ObjectiveState(id="hunger_search", kind=ObjectiveKind.REACH_LOCATION, target=SEARCH_TARGET_ID, target_position=(50.0, 40.0), status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="proj_1", kind=GoalKind.HUNGER, status=ProjectStatus.ACTIVE, score=90.0, objectives=[objective], active_objective_id=objective.id)
    entity = replace(entity, strategic=replace(entity.strategic, projects={project.id: project}, current_project_id=project.id))
    return replace(entity, biological=replace(entity.biological, hunger=hunger))


def _state(world_time: int, entities=(), tick: int = 500) -> AuthoritativeState:
    region = RegionState(id="r", name="r", bounds=(0, 0, 100, 100), kind="WILDERNESS")
    return AuthoritativeState(tick=tick, seed=1, world_time=world_time, entities={e.id: e for e in entities}, regions={"r": region}, town_center=(25, 25))


class _Gate:
    """A stand-in gate that perceives what ``seen`` allows. Living game is the only thing asked about that makes a noise."""
    unprofiled_counts: dict = {}

    def __init__(self, seen):
        self.seen = seen

    def can_perceive(self, subject, signals, ctx):
        ok = self.seen("noise" in signals, ctx["night"], ctx["distance"])
        return type("R", (), {"perceived": ok})()


def _only_game(monkeypatch) -> None:
    monkeypatch.setattr(kp, "get_perception_gate", lambda: _Gate(lambda game, night, distance: game))


def _probes(kind: str, hunger: float, world_time: int):
    state, body = _state(world_time), _body(kind, hunger)
    return search_probe(state, body, S), search_probe(state, body, S, living_prey=True)


def test_game_opens_a_search_by_day_for_a_meat_eater_that_can_search_for_nothing_else(monkeypatch):
    _only_game(monkeypatch)

    assert _probes("wolf", FED, DAY_WORLD_TIME) == (PROBE_NONE_SEARCHABLE, PROBE_OK)


def test_a_body_that_can_search_only_for_game_is_in_the_dark_at_night_below_the_line(monkeypatch):
    _only_game(monkeypatch)

    assert _probes("wolf", FED, NIGHT_WORLD_TIME) == (PROBE_NONE_SEARCHABLE, PROBE_TOO_DARK)


def test_game_is_nothing_to_a_plant_eater(monkeypatch):
    _only_game(monkeypatch)

    assert _probes("small_plant_eater", HUNGRY, DAY_WORLD_TIME) == (PROBE_NONE_SEARCHABLE, PROBE_NONE_SEARCHABLE)


def test_below_the_night_line_the_dark_is_as_it_was_without_game(monkeypatch):
    monkeypatch.setattr(kp, "get_perception_gate", lambda: _Gate(lambda game, night, distance: game or not night))

    assert _probes("human", FED, NIGHT_WORLD_TIME) == (PROBE_TOO_DARK, PROBE_TOO_DARK)


def test_at_the_night_line_one_perceivable_food_is_enough_and_its_mark_is_short(monkeypatch):
    monkeypatch.setattr(kp, "get_perception_gate", lambda: _Gate(lambda game, night, distance: game or not night))

    assert _probes("human", HUNGRY, NIGHT_WORLD_TIME) == (PROBE_TOO_DARK, PROBE_NIGHT)
    tick = next(t for t in range(500, 520) if place_due(1, t, S.place_perception_every_ticks))
    state = _state(NIGHT_WORLD_TIME, [_body("human", HUNGRY)], tick=tick)
    written = KnownPlacesPhase.apply(state, StateUpdate()).entity_updates[1].cognition_bundle_set
    marked = replace(_body("human", HUNGRY), cognition=written)
    assert written.memory.spatial.swept_cells and all(is_night_mark(marked, cell, tick, S) for cell in written.memory.spatial.swept_cells)


def test_a_search_open_without_game_is_never_closed_by_it(monkeypatch):
    monkeypatch.setattr(kp, "get_perception_gate", lambda: _Gate(lambda game, night, distance: not game))

    assert _probes("wolf", HUNGRY, DAY_WORLD_TIME) == (PROBE_OK, PROBE_OK)
    assert _probes("wolf", FED, NIGHT_WORLD_TIME) == (PROBE_OK, PROBE_OK)
    assert _probes("wolf", HUNGRY, NIGHT_WORLD_TIME) == (PROBE_OK, PROBE_OK)


@pytest.mark.parametrize("kind", ["wolf", "spider"])
@pytest.mark.parametrize("hunger", [FED, HUNGRY])
def test_a_beast_that_smells_its_food_searches_at_night_as_it_did(kind, hunger):
    without, with_game = _probes(kind, hunger, NIGHT_WORLD_TIME)

    assert with_game == without


def test_a_human_searches_at_night_only_from_the_night_line():
    assert _probes("human", FED, NIGHT_WORLD_TIME)[1] == PROBE_TOO_DARK
    assert _probes("human", HUNGRY, NIGHT_WORLD_TIME)[1] == PROBE_NIGHT
