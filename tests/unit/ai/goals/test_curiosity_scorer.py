"""The curiosity goal: who bids, how much, and which known place it picks."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals.curiosity_scorer import CuriosityScorer
from src.content.curiosity_settings import curiosity_settings
from src.content.settings_schema import CuriosityOptionRow
from src.core.builder import V2EntityBuilder
from src.core.cognition import CLASS_NODE, DangerKind, DangerReport, DangerSense, KnownPlace
from src.core.navigation_purpose import objective_walk_purpose
from src.core.state import AuthoritativeState, BuildingState
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectState,
    ProjectStatus,
    end_record,
)
from src.engine import known_places
from src.engine.body_drives import drive_of
from tests.unit.strategic.experience_fixture import refuse

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("unit")]

TICK = 5000
HERE = (50.0, 50.0)
CURIOUS, INCURIOUS = "profit_seeker", "disciplined_protector"  # curiosity medium, and none


def _place(n, dx, dy=0.0, seen=0):
    return KnownPlace(f"building:{n}", "inn", (HERE[0] + dx, HERE[1] + dy), seen)


def _body(*places, profile=CURIOUS, projects=(), dangers=()):
    body = V2EntityBuilder(1).kind("human").location(*HERE).identity(properties={"drive_profile_id": profile}).build()
    if places:
        body = known_places.with_known_places(body, places, 8)
    memory = replace(body.cognition.memory, dangers=tuple(dangers))
    strategic = replace(body.strategic, projects={p.id: p for p in projects})
    return replace(body, cognition=replace(body.cognition, memory=memory), strategic=strategic)


def _score(body, tick=TICK, **world):
    return CuriosityScorer().score(body, AuthoritativeState(tick=tick, seed=1, entities={body.id: body}, **world))


def _errand(place, *, pid="proj_curiosity_1"):
    objective = ObjectiveState(id=f"curiosity_{place.place_id}", kind=ObjectiveKind.REACH_LOCATION, target=place.place_id, target_position=place.position,
                               status=ObjectiveStatus.ACTIVE, errand_act="look")
    return ProjectState(id=pid, kind=GoalKind.CURIOSITY, objectives=[objective], active_objective_id=objective.id)


def test_a_body_without_curiosity_bids_nothing():
    body = _body(_place(1, 20), profile=INCURIOUS)
    assert drive_of(body, "curiosity") == 0.0 and _score(body).utility == 0.0


def test_the_bid_names_the_place_and_the_act_and_grows_with_how_little_is_new_nearby():
    stale = _score(_body(_place(1, 20)))
    assert (stale.kind, stale.target_id, stale.target_pos, stale.errand_act) == (GoalKind.CURIOSITY, "building:1", (70.0, 50.0), "look")
    assert stale.utility == pytest.approx(20.0 + 25.0 * 0.6)
    half_fresh = _score(_body(_place(1, 20), _place(2, 5, seen=TICK - 1), _place(3, 6, seen=TICK - 4800)))
    assert half_fresh.utility == pytest.approx(20.0 + 25.0 * 0.6 * 0.5)
    assert 20.0 <= half_fresh.utility <= stale.utility <= 45.0


@pytest.mark.parametrize("place, tick, chosen", [
    (_place(1, 20, seen=TICK - 4800), TICK, True),        # unseen long enough
    (_place(1, 20, seen=TICK - 4799), TICK, False),
    (_place(1, 20), 100, True),                           # known from the start, beyond sight
    (_place(1, 8), 100, False),                           # known from the start, in sight
    (_place(1, 1), TICK, False),                          # the body is at it
    (_place(1, 45), TICK, False),                         # beyond reach (20 + 40 x 0.6 = 44)
])
def test_which_places_are_worth_the_walk(place, tick, chosen):
    assert (_score(_body(place), tick).utility > 0.0) is chosen


def test_the_nearer_place_wins_and_the_id_breaks_a_tie():
    assert _score(_body(_place(1, 30), _place(2, 20))).target_id == "building:2"
    assert _score(_body(_place(10, 20), _place(9, -20))).target_id == "building:9"


def test_a_place_with_a_dangerous_way_is_passed_over_while_another_is_open():
    danger = DangerReport(DangerKind.ATTACK, 99, (70.0, 50.0), TICK, TICK, DangerSense.HEARD)
    assert _score(_body(_place(1, 20), _place(2, -30), dangers=[danger])).target_id == "building:2"
    assert _score(_body(_place(1, 20), dangers=[danger])).target_id == "building:1"   # the only open place is still bid; its price is taken at the ranking
    old = DangerReport(DangerKind.ATTACK, 99, (70.0, 50.0), TICK - 300, TICK - 300, DangerSense.HEARD)
    assert _score(_body(_place(1, 20), _place(2, -30), dangers=[old])).target_id == "building:1"


def test_a_place_that_rests_is_not_chosen_again():
    place = _place(1, 20)
    ended = end_record(_errand(place), ProjectStatus.COMPLETED, ProjectEnd.ARRIVED, TICK - 1)
    assert _score(_body(place, projects=[ended])).utility == 0.0
    assert _score(_body(place, projects=[ended]), TICK + 2400).utility > 0.0


def test_a_place_whose_way_is_refused_is_not_bid_until_the_refusal_ends():
    body = refuse(_body(_place(1, 20), _place(2, 30)), (70, 50), purpose=objective_walk_purpose(GoalKind.CURIOSITY), until=TICK + 100)
    assert _score(body).target_id == "building:2"
    assert _score(body, TICK + 100).target_id == "building:1"


def test_after_a_closed_way_ends_an_errand_the_refusal_alone_holds_the_place_back():
    place = _place(1, 20)
    ended = end_record(_errand(place), ProjectStatus.ABANDONED, ProjectEnd.WAY_CLOSED, TICK)
    body = refuse(_body(place, projects=[ended]), (70, 50), purpose=objective_walk_purpose(GoalKind.CURIOSITY), until=TICK + 100)
    assert _score(body).utility == 0.0
    assert _score(body, TICK + 100).target_id == place.place_id


def test_the_errand_under_way_keeps_its_place():
    near, held = _place(1, 20), _place(2, 30)
    assert _score(_body(near, held, projects=[_errand(held)])).target_id == held.place_id


def test_a_node_errand_under_way_keeps_its_place(monkeypatch):
    record = curiosity_settings()
    row = record.options[0].model_dump() | {"id": "visit_node", "places": [CLASS_NODE]}
    extended = record.model_copy(update={"options": [*record.options, CuriosityOptionRow(**row)]})
    monkeypatch.setattr("src.ai.goals.curiosity_scorer.curiosity_settings", lambda catalog=None: extended)
    near, held = (KnownPlace(f"node:{n}", "herb_patch", (HERE[0] + dx, HERE[1]), 0) for n, dx in ((1, 20), (2, 30)))
    assert _score(_body(near, held)).target_id == near.place_id
    assert _score(_body(near, held, projects=[_errand(held)])).target_id == held.place_id


def test_only_memory_is_read():
    standing = BuildingState(id=1, kind="inn", position=(70, 50))
    assert _score(_body(), buildings={1: standing}).utility == 0.0
