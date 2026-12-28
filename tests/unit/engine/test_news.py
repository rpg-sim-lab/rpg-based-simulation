"""The one place a teller has for an asker, and what an asker hears."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.curiosity_settings import curiosity_settings
from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.core.cognition import CLASS_BUILDING, KnownPlace, RefusalPurpose, Told
from src.core.fight import FightRecord
from src.core.state import AuthoritativeState
from src.core.strategic import (
    ErrandSearch,
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectState,
    ProjectStatus,
    end_record,
)
from src.engine import news
from src.engine.known_places import with_known_places
from src.engine.news import (
    heard_place,
    nothing_to_tell,
    talk_tiles,
    tell_candidate,
    willing_tellers,
)
from src.strategy.errand import ErrandWorld, errand_end
from tests.helpers.clock import DAY_WORLD_TIME

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("unit")]


def _place(n, seen, kind="inn", told=None):
    return KnownPlace(f"building:{n}", kind, (float(n), 1.0), seen, told=told)


def _body(i, *places):
    body = V2EntityBuilder(i).kind("human").location(0.0, 0.0).build()
    return with_known_places(body, places, perception_settings().known_places_per_kind)


def _told(teller, asker):
    place = tell_candidate(teller, asker, (CLASS_BUILDING,))
    return None if place is None else place.place_id


def test_one_place_the_newest_seen_first_then_the_id():
    assert _told(_body(1, _place(1, 10), _place(2, 20), _place(3, 0)), _body(2)) == "building:2"
    assert _told(_body(1, _place(10, 5), _place(9, 5)), _body(2)) == "building:9"
    assert _told(_body(1, _place(3, 0)), _body(2)) == "building:3"


def test_a_place_only_heard_of_or_already_known_is_not_told():
    teller = _body(1, _place(1, 30, told=Told(9, 30)), _place(2, 20), _place(3, 10))
    assert _told(teller, _body(2, _place(2, 1))) == "building:3"
    assert _told(teller, _body(2, _place(2, 1), _place(3, 1))) is None


def test_a_place_the_asker_would_not_keep_is_passed_over():
    full = _body(2, *[_place(100 + n, 50) for n in range(perception_settings().known_places_per_kind)])
    assert _told(_body(1, _place(1, 10)), full) is None
    assert _told(_body(1, _place(1, 10), _place(2, 5, kind="shop")), full) == "building:2"


def test_the_tellers_refusals_stay_its_own():
    teller = _body(1, _place(1, 10).with_refusal(RefusalPurpose.TRADE_OR_WORK, 5))
    assert tell_candidate(teller, _body(2), (CLASS_BUILDING,)).refusals == ()


TICK = 1000


def _visit_record(place_id, ended_by):
    objective = ObjectiveState(id=f"curiosity_{place_id}", kind=ObjectiveKind.REACH_LOCATION, target=place_id, target_position=(1.0, 1.0), status=ObjectiveStatus.ACTIVE, errand_act="look")
    return end_record(ProjectState(id="proj_curiosity_0", kind=GoalKind.CURIOSITY, objectives=[objective], active_objective_id=objective.id), ProjectStatus.ABANDONED, ended_by, TICK)


def _with_project(body, project, current=False):
    strategic = replace(body.strategic, projects={**body.strategic.projects, project.id: project})
    if current:
        strategic = replace(strategic, current_project_id=project.id, current_objective_id=project.active_objective_id)
    return replace(body, strategic=strategic)


def test_a_place_this_body_found_gone_is_not_told_again_and_an_older_one_is():
    teller = _body(1, _place(7, 20), _place(3, 10))
    assert _told(teller, _with_project(_body(2), _visit_record("building:7", ProjectEnd.PLACE_GONE))) == "building:3"
    assert _told(teller, _with_project(_body(2), _visit_record("building:7", ProjectEnd.TIME_SPENT))) == "building:7"
    assert _told(teller, _body(2)) == "building:7"


def _asker(*places, known_before=(), until=TICK + 200, at=0.0):
    body = V2EntityBuilder(1).kind("human").location(at, 0.0).build()
    if places:
        body = with_known_places(body, places, 8)
    objective = ObjectiveState(id="curiosity_body:2", kind=ObjectiveKind.REACH_LOCATION, target="body:2", target_position=(2.0, 0.0), status=ObjectiveStatus.ACTIVE,
                               errand_act="ask", errand_search=ErrandSearch((CLASS_BUILDING,), known_before, until))
    return _with_project(body, ProjectState(id="proj_curiosity_1", kind=GoalKind.CURIOSITY, objectives=[objective], active_objective_id=objective.id), current=True)


def _teller(*places, x=2.0):
    body = _body(2, *places)
    return replace(body, navigation=replace(body.navigation, position=(x, 0.0)))


def _state(*bodies):
    return AuthoritativeState(tick=TICK, seed=1, world_time=DAY_WORLD_TIME, entities={b.id: b for b in bodies})


def _heard(asker, teller):
    place = heard_place(_state(asker, teller), asker)
    return None if place is None else (place.place_id, place.told)


def test_one_ask_yields_one_place():
    teller = _teller(_place(1, 20), _place(3, 10))
    assert _heard(_asker(), teller) == ("building:1", Told(2, TICK))
    assert _heard(_asker(_place(1, 20, told=Told(2, TICK))), teller) is None


def test_a_place_known_at_set_out_is_not_learning():
    assert _heard(_asker(_place(9, 5), known_before=("building:9",)), _teller(_place(1, 20))) == ("building:1", Told(2, TICK))


def test_a_place_known_at_set_out_and_since_forgotten_is_not_told():
    asker = _asker(known_before=("building:1",))
    assert _heard(asker, _teller(_place(1, 20), _place(3, 10))) == ("building:3", Told(2, TICK))
    brief = asker.strategic.projects["proj_curiosity_1"].objectives[0].errand_search
    assert nothing_to_tell(_state(asker, _teller(_place(1, 20))), asker, 2, brief)


def test_nothing_is_heard_from_the_until_tick_on():
    assert _heard(_asker(until=TICK), _teller(_place(1, 20))) is None
    assert _heard(_asker(until=TICK + 1), _teller(_place(1, 20))) is not None


@pytest.mark.parametrize("x, heard", [(2.0, True), (3.0, False)])
def test_hearing_reaches_talk_tiles_and_no_farther(x, heard):
    assert talk_tiles() == 2
    assert (_heard(_asker(), _teller(_place(1, 20), x=x)) is not None) is heard


@pytest.mark.parametrize("cannot", [
    lambda b: replace(b, task=replace(b.task, work_kind="ENTITY_ACT", payload={"action": "SLEEP"})),
    lambda b: replace(b, combat=replace(b.combat, fight_record=FightRecord((), TICK, TICK, 1, None))),
])
def test_an_asleep_or_fighting_asker_hears_nothing_and_is_not_refused(cannot):
    asker = cannot(_asker())
    assert _heard(asker, _teller(_place(1, 20))) is None
    brief = asker.strategic.projects["proj_curiosity_1"].objectives[0].errand_search
    assert not nothing_to_tell(_state(asker, _teller()), asker, 2, brief)


def _enmity(monkeypatch, holder, other):
    monkeypatch.setattr(news, "perceived_hostiles", lambda body, *a, **k: [other] if body.id == holder else [])


def test_an_enemy_the_asker_holds_is_not_asked(monkeypatch):
    asker, teller = _asker(), _teller()
    state = _state(asker, teller)
    assert [b.id for b in willing_tellers(state, asker)] == [2]
    _enmity(monkeypatch, asker.id, teller)
    assert willing_tellers(state, asker) == []


@pytest.mark.parametrize("grudge", [False, True])
def test_the_asker_still_picks_a_body_with_a_private_grudge(monkeypatch, grudge):
    asker, teller = _asker(), _teller(_place(1, 20))
    if grudge:
        _enmity(monkeypatch, teller.id, asker)
    assert [b.id for b in willing_tellers(_state(asker, teller), asker)] == [2]


@pytest.mark.parametrize("grudge, heard, end", [(False, ("building:1", Told(2, TICK)), None), (True, None, ProjectEnd.REFUSED)])
def test_a_body_that_holds_the_asker_as_enemy_tells_nothing_and_the_ask_ends_refused(monkeypatch, grudge, heard, end):
    asker, teller = _asker(), _teller(_place(1, 20))
    if grudge:
        _enmity(monkeypatch, teller.id, asker)
    world = ErrandWorld(ground_remains=lambda *a: False, can_ask=news.can_ask, nothing_to_tell=nothing_to_tell)
    assert _heard(asker, teller) == heard
    assert errand_end(_state(asker, teller), asker, asker.strategic.projects["proj_curiosity_1"], world) == end


@pytest.mark.parametrize("rows", [0, 2])
def test_talk_tiles_needs_exactly_one_ask_row(monkeypatch, rows):
    record = curiosity_settings()
    ask = next(o for o in record.options if o.act.value == "ask")
    others = [o for o in record.options if o is not ask]
    monkeypatch.setattr(news, "curiosity_settings", lambda: record.model_copy(update={"options": others + [ask] * rows}))
    with pytest.raises(ValueError, match="exactly one"):
        talk_tiles()
