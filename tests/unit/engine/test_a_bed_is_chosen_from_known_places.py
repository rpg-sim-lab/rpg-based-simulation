"""TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES: the bed selection over known places, the BED verdict at the door, and the gone-place end of a walk."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals.ways import known_bed
from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.core.cognition import KnownPlace, PlaceRefusal, PlaceSign, RefusalPurpose
from src.core.state import AuthoritativeState, BuildingState
from src.core.strategic import GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus
from src.engine.known_places import arrival_refusals, known_building_of_kind, with_known_places, with_refusals
from src.engine.tactical_objective import _place_is_gone

AT = (10.0, 10.0)
INN = 20003
PLACE_ID = f"building:{INN}"
NOW = 5000


def _place(bid=INN, at=(12.0, 10.0), kind="inn", **kw):
    return KnownPlace(f"building:{bid}", kind, at, 1, PlaceSign(serves=("EAT", "REST")), **kw)


def _body(*places, species="human", gold=100, eid=1, at=AT):
    body = V2EntityBuilder(eid).kind(species).location(*at).combat(hp=100, max_hp=100, alive=True).lifecycle(active=True).build()
    body = replace(body, inventory=replace(body.inventory, gold=gold))
    return with_known_places(body, list(places), 8)


def _state(*bodies, buildings=None, tick=NOW):
    return AuthoritativeState(tick=tick, seed=1, entities={b.id: b for b in bodies}, buildings=buildings or {})


def _walking_to(body, target=str(INN), kind=GoalKind.FATIGUE):
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=target, status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p1", kind=kind, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id="o1")
    return replace(body, strategic=replace(body.strategic, projects={"p1": project}, current_project_id="p1", current_objective_id="o1"))


def _inn(at=(11.0, 10.0), beds=1):
    return {INN: BuildingState(id=INN, kind="inn", position=at, functional=True, beds=beds)}


def test_the_nearest_known_inn_is_chosen_and_an_unknown_one_is_not():
    near, far = _place(1, (13.0, 10.0)), _place(2, (20.0, 10.0))
    body = _body(far, near)
    assert known_bed(body, _state(body)).place_id == "building:1"
    nobody = _body()
    assert known_bed(nobody, _state(nobody, buildings=_inn())) is None  # it stands, but the body was never told of it


def test_a_home_is_a_bed_by_its_sign_and_a_body_it_would_not_serve_has_none():
    home = _body(_place(kind="home"))
    assert known_bed(home, _state(home)).place_id == PLACE_ID
    shop = _body(KnownPlace(PLACE_ID, "inn", (12.0, 10.0), 1, PlaceSign(serves=("SELL",))))
    assert known_bed(shop, _state(shop)) is None  # the sign decides, never the building kind
    for body in (_body(_place(kind="home"), species="wolf"), _body(_place(kind="home"), gold=0)):
        assert known_bed(body, _state(body)) is None


def test_a_bed_refusal_locks_only_the_bed_and_only_inside_the_window():
    window = perception_settings().place_recheck_ticks
    refused = _place(refusals=(PlaceRefusal(RefusalPurpose.BED, NOW),))
    body = _body(refused)
    assert known_bed(body, _state(body, tick=NOW + window - 1)) is None
    assert known_building_of_kind(_state(body), body, "inn", RefusalPurpose.TRADE_OR_WORK).place_id == PLACE_ID
    assert known_bed(body, _state(body, tick=NOW + window)).place_id == PLACE_ID


@pytest.mark.parametrize("errand", [GoalKind.FATIGUE, GoalKind.RECOVER])
def test_arriving_on_a_bed_errand_at_a_full_inn_is_a_bed_refusal(errand):
    subject = _walking_to(_body(_place()), kind=errand)
    lodger = _body(eid=2, at=(11.0, 11.0))
    lodger = replace(lodger, navigation=replace(lodger.navigation, lodged_in=INN))
    full = _state(subject, lodger, buildings=_inn())
    assert arrival_refusals(full, subject) == {(PLACE_ID, RefusalPurpose.BED): NOW}
    assert arrival_refusals(_state(subject, buildings=_inn()), subject) == {(PLACE_ID, RefusalPurpose.BED): None}


def test_a_verdict_writes_its_own_purpose_and_keeps_the_other():
    trade = PlaceRefusal(RefusalPurpose.TRADE_OR_WORK, 10)
    spatial = _body(_place(refusals=(trade,))).cognition.memory.spatial
    refused = with_refusals(spatial, {(PLACE_ID, RefusalPurpose.BED): NOW}).known_places[PLACE_ID]
    assert (refused.refusal_tick(RefusalPurpose.BED), refused.refusal_tick(RefusalPurpose.TRADE_OR_WORK)) == (NOW, 10)
    cleared = with_refusals(with_refusals(spatial, {(PLACE_ID, RefusalPurpose.BED): NOW}), {(PLACE_ID, RefusalPurpose.BED): None}).known_places[PLACE_ID]
    assert cleared.refusals == (trade,)


def test_a_place_id_with_nothing_of_that_id_standing_is_gone():
    body = _walking_to(_body())
    objective = body.strategic.projects["p1"].objectives[0]
    assert _place_is_gone(_state(body), body, objective)
    assert not _place_is_gone(_state(body), body, replace(objective, target="rest_here"))
    assert not _place_is_gone(_state(body), body, replace(objective, target_entity_id=9))
