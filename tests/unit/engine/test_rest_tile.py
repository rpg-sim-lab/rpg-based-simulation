"""TCK-20261227-A-BODY-THAT-CANNOT-PAY-FOR-A-BED-DOES-NOT-SLEEP-ON-THE-INNS-DOOR: the tile a body with no usable bed rests on (`rest_tile`, divergence 2.319).

One inn at (20, 20) with one bed; the body cannot pay. Its north door is (20, 19) and the nearest tile two from every door is then (20, 17).
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.giveup_records import GiveUpRecord
from src.core.navigation_purpose import OBJECTIVE_WALK_MODE, purpose_of
from src.core.state import AuthoritativeState, BuildingState, RegionState
from src.core.strategic import (
    LEAVE_SPOT_TARGET_ID,
    REST_SPOT_TARGET_ID,
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.engine.building_services import no_bed_in_reach
from src.engine.known_places import _building_place, with_known_places
from src.engine.rest_tile import (
    harmless_tile_near,
    may_rest_at,
    on_a_door,
    rest_tile_for,
    tile_off_the_doors,
)
from src.engine.sleep_debt import SLEEP_DEBT

INN = 10
DOOR = (20, 19)
FIRST = (20.0, 17.0)


def _body(at=DOOR, kind="human", gold=0, eid=1):
    body = V2EntityBuilder(eid).kind(kind).location(float(at[0]), float(at[1])).combat(hp=100, max_hp=100, alive=True).lifecycle(active=True).build()
    return replace(body, inventory=replace(body.inventory, gold=gold))


def _state(body, *others, **extra):
    buildings = {INN: BuildingState(id=INN, kind="inn", position=(20.0, 20.0), beds=1)}
    return AuthoritativeState(tick=500, seed=1, entities={b.id: b for b in (body, *others)}, buildings=buildings, **extra)


def _knowing(body, state):
    return with_known_places(body, [_building_place(state, b, int(state.tick), perception_settings()) for b in state.buildings.values()], 8)


def _spot(body, *others, **extra):
    state = _state(body, *others, **extra)
    return rest_tile_for(state, _knowing(body, state), GoalKind.FATIGUE)


def _walking_to(body, tile):
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=REST_SPOT_TARGET_ID, target_position=(float(tile[0]), float(tile[1])), status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p1", kind=GoalKind.FATIGUE, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id="o1")
    return replace(body, strategic=replace(body.strategic, projects={"p1": project}, current_project_id="p1", current_objective_id="o1"))


def _way_off(body, **extra):
    state = _state(body, **extra)
    return harmless_tile_near(state, _knowing(body, state))


def test_the_way_off_harmful_land_is_the_nearest_harmless_tile():
    assert _way_off(_body(at=(5, 25)), regions=_regions(0.0, 0.5)) == (5.0, 18.0)
    assert _way_off(_body(at=(5, 25))) is None  # harmless land: nothing to leave


def test_with_no_harmless_tile_or_known_place_in_reach_there_is_no_way_off():
    assert _way_off(_body(at=(5, 25)), regions=_regions(0.5, 0.5)) is None


def test_the_way_off_never_ends_on_a_door_tile():
    body = _body(at=(5, 20))
    buildings = {INN: BuildingState(id=INN, kind="inn", position=(5.0, 17.0), beds=1)}
    state = AuthoritativeState(tick=500, seed=1, entities={body.id: body}, buildings=buildings, regions=_regions(0.0, 0.5))
    x, y = harmless_tile_near(state, _knowing(body, state))

    assert y <= 18.0 and abs(x - 5.0) + abs(y - 17.0) > SLEEP_DEBT.door_clearance


def test_the_way_off_it_walks_to_is_kept():
    body = _walking_to(_body(at=(5, 25)), (6, 17))
    project = body.strategic.projects["p1"]
    objective = replace(project.objectives[0], target=LEAVE_SPOT_TARGET_ID)
    leaving = replace(project, kind="leave_land", objectives=[objective])
    body = replace(body, strategic=replace(body.strategic, projects={"p1": leaving}))

    assert _way_off(body, regions=_regions(0.0, 0.5)) == (6.0, 17.0)


def test_with_no_harmless_tile_in_reach_the_way_off_is_a_known_place():
    body = _body(at=HARMED_AT)
    body = replace(body, navigation=replace(body.navigation, home_position=(5.0, 45.0)))
    regions = {"n": RegionState(id="n", name="n", bounds=(0, 0, 80, 39), hazard_level=0.5), "s": RegionState(id="s", name="s", bounds=(0, 40, 80, 80))}

    assert harmless_tile_near(AuthoritativeState(tick=500, seed=1, entities={body.id: body}, regions=regions), body) == (5.0, 45.0)


def test_the_own_tile_comes_first_when_it_is_allowed():
    assert _spot(_body(at=(20, 17))) == (20.0, 17.0)
    assert _spot(_body(at=(5, 5))) == (5.0, 5.0)


def test_on_the_door_it_takes_the_nearest_tile_two_from_every_door_by_row_then_column():
    assert _spot(_body()) == FIRST


def test_a_tile_with_a_perceived_body_on_it_is_passed_over_in_tie_order():
    assert _spot(_body(), _body(at=(20, 17), eid=2)) == (19.0, 18.0)


def test_it_keeps_the_tile_it_walks_to_while_that_is_allowed():
    assert _spot(_walking_to(_body(), (18, 19))) == (18.0, 19.0)
    assert _spot(_walking_to(_body(), (20, 18))) == FIRST  # one from a door: no longer good enough


def test_with_no_tile_of_full_clearance_in_the_search_one_is_enough(monkeypatch):
    monkeypatch.setattr(type(SLEEP_DEBT), "rest_search", property(lambda self: 1))
    assert _spot(_body()) == (20.0, 18.0)


def test_nothing_within_the_search_means_no_tile(monkeypatch):
    monkeypatch.setattr(type(SLEEP_DEBT), "rest_search", property(lambda self: 2))
    walls = {(20 + dx, 19 + dy) for dx in range(-2, 3) for dy in range(-2, 3) if (dx, dy) != (0, 0)}
    assert _spot(_body(), blocked_tiles=walls) is None


def test_the_search_stops_at_its_bound(monkeypatch):
    monkeypatch.setattr(type(SLEEP_DEBT), "rest_search", property(lambda self: 1))
    walls = {(19, 19), (21, 19), (20, 18)}
    assert _spot(_body(), blocked_tiles=walls) is None


def _regions(north, south):
    return {"n": RegionState(id="n", name="n", bounds=(0, 0, 40, 18), hazard_level=north), "s": RegionState(id="s", name="s", bounds=(0, 19, 40, 40), hazard_level=south)}


def _enduring(body):
    """The same body as a kind that is at home on ``NATURAL_TERRAIN``."""
    return replace(body, kind="goblin")


def test_it_does_not_walk_onto_land_that_harms_it():
    assert _spot(_body(), regions=_regions(0.5, 0.0)) == (18.0, 19.0)


def test_land_of_its_own_that_harms_it_sends_it_off():
    """No ground that takes health is rested on, however the body came to stand there (before: ground no worse than its own was taken)."""
    assert _spot(_body(), regions=_regions(0.0, 0.5)) == FIRST
    assert _spot(_body(at=(5, 17)), regions=_regions(0.5, 0.0)) == (5.0, 19.0)


def test_the_tile_it_walks_to_is_dropped_when_its_land_harms():
    assert _spot(_walking_to(_body(), (18, 19))) == (18.0, 19.0)
    assert _spot(_walking_to(_body(), (18, 19)), regions=_regions(0.0, 0.5)) == FIRST


def test_with_no_harmless_tile_in_reach_there_is_none():
    assert _spot(_body(), regions=_regions(0.5, 0.5)) is None
    assert _spot(_body(at=(5, 5)), regions=_regions(0.5, 0.5)) is None


def test_a_body_that_endures_the_land_rests_on_it():
    regions = {name: replace(r, hazard_kind="NATURAL_TERRAIN") for name, r in _regions(0.5, 0.5).items()}
    assert _spot(_body(at=(5, 5)), regions=regions) is None
    assert _spot(_enduring(_body(at=(5, 5))), regions=regions) == (5.0, 5.0)
    state = _state(_body(at=(5, 5)), regions=regions)
    assert not may_rest_at(state, _body(at=(5, 5)), (5, 5))
    assert may_rest_at(state, _enduring(_body(at=(5, 5))), (5, 5))


HARMED_AT = (5, 5)  # deep in the harmful north: no harmless tile within the search


def _known_from_harm(body, *places, home=None, **extra):
    """The tile named for ``body`` standing on harmful land, remembering ``places`` (building id to tile) and with ``home``."""
    buildings = {bid: BuildingState(id=bid, kind="inn", position=(float(x), float(y)), beds=1) for bid, (x, y) in places}
    regions = {"n": RegionState(id="n", name="n", bounds=(0, 0, 80, 39), hazard_level=0.5), "s": RegionState(id="s", name="s", bounds=(0, 40, 80, 80), **extra)}
    state = AuthoritativeState(tick=500, seed=1, entities={body.id: body}, buildings=buildings, regions=regions)
    if home is not None:
        body = replace(body, navigation=replace(body.navigation, home_position=(float(home[0]), float(home[1]))))
    return rest_tile_for(state, _knowing(body, state), GoalKind.FATIGUE)


def test_with_no_harmless_tile_in_reach_it_heads_for_the_nearest_known_harmless_place():
    body = _body(at=HARMED_AT)
    assert _known_from_harm(body, (10, (5, 45)), (11, (5, 60))) == (5.0, 45.0)
    assert _known_from_harm(body, (10, (30, 10))) is None  # a place on harmful land is no help


def test_its_home_is_a_known_place():
    assert _known_from_harm(_body(at=HARMED_AT), (11, (5, 60)), home=(5, 45)) == (5.0, 45.0)
    assert _known_from_harm(_body(at=HARMED_AT), home=(5, 10)) is None


def test_a_place_held_against_it_by_the_remembered_sign_is_skipped():
    raider = replace(_body(at=HARMED_AT), identity=replace(_body().identity, properties={"faction_id": "orc_clan"}))  # declared hostile to the council
    assert _known_from_harm(raider, (10, (5, 45)), owner_faction_id=Faction.TOWN_COUNCIL) is None
    assert _known_from_harm(raider, (10, (5, 45))) == (5.0, 45.0)


def test_on_harmless_land_no_known_place_stands_in_for_a_tile(monkeypatch):
    monkeypatch.setattr(type(SLEEP_DEBT), "rest_search", property(lambda self: 1))
    walls = {(19, 19), (21, 19), (20, 18)}
    assert _spot(_ranged(_body(), (20.0, 19.0), 0.0), blocked_tiles=walls) is None


@pytest.mark.parametrize("kind", [GoalKind.FATIGUE, GoalKind.RECOVER])
def test_once_on_harmless_land_the_walk_to_a_known_building_is_given_a_free_tile(kind):
    body = _walking_to(_body(at=(20, 10)), (20, 20))
    body = replace(body, strategic=replace(body.strategic, projects={"p1": replace(body.strategic.projects["p1"], kind=kind)}))
    state = _state(body, regions=_regions(0.5, 0.0))
    assert rest_tile_for(state, _knowing(body, state), kind) != (20.0, 20.0)
    over = replace(body, navigation=replace(body.navigation, position=(20.0, 19.0)))
    spot = rest_tile_for(state, _knowing(over, state), kind)
    assert spot == (18.0, 19.0) and may_rest_at(state, over, (18, 19))


def _ranged(body, home, radius):
    return replace(body, navigation=replace(body.navigation, home_position=home, leash_radius=radius))


def test_the_home_range_limits_the_choice_only_of_a_body_inside_it():
    assert _spot(_ranged(_body(), (20.0, 19.0), 1.0)) == (20.0, 18.0)
    assert _spot(_ranged(_body(), (0.0, 0.0), 5.0)) == FIRST  # already outside: it still gets a tile


def test_a_tile_its_own_walk_record_gave_up_is_not_taken_again():
    body = _body()
    body = replace(body, navigation=replace(body.navigation, giveup_records=(GiveUpRecord((20, 17), 90),)))
    assert _spot(body) == (18.0, 19.0)


def test_a_sleeping_or_lodged_body_keeps_its_place():
    body = _body()
    asleep = replace(body, task=replace(body.task, work_kind="ENTITY_ACT", payload={"action": "REST"}))
    lodged = replace(body, navigation=replace(body.navigation, lodged_in=INN))
    assert _spot(asleep) == (20.0, 19.0)
    assert _spot(lodged) == (20.0, 19.0)
    assert _spot(asleep, regions=_regions(0.5, 0.5)) == (20.0, 19.0)  # a sleep already held is not moved off harmful land
    assert _spot(lodged, regions=_regions(0.5, 0.5)) == (20.0, 19.0)


def test_a_wild_animal_is_not_refused_a_door_but_moves_for_the_clearance():
    wolf = _body(kind="wolf")
    assert no_bed_in_reach(_state(wolf), wolf) is None
    assert _spot(wolf) == FIRST


def test_a_body_that_finds_the_building_only_on_arrival_picks_again_and_the_new_tile_holds():
    body = _body(at=DOOR)
    state = _state(body)
    spot = rest_tile_for(state, body, GoalKind.FATIGUE)  # it remembers no building: the refusal beside the true one still counts
    assert spot != (20.0, 19.0)
    arrived = replace(body, navigation=replace(body.navigation, position=spot))
    again = rest_tile_for(state, _knowing(arrived, state), GoalKind.FATIGUE)  # met on arrival, it now keeps the clearance
    assert may_rest_at(state, arrived, (int(again[0]), int(again[1])), SLEEP_DEBT.door_clearance)
    there = replace(body, navigation=replace(body.navigation, position=again))
    assert rest_tile_for(state, _knowing(there, state), GoalKind.FATIGUE) == again


def test_two_tiles_occupied_only_seen_from_close_by_do_not_alternate():
    body = _walking_to(_body(), (20, 17))
    state = _state(body, _body(at=(20, 17), eid=2), _body(at=(19, 18), eid=3))
    first = rest_tile_for(state, _knowing(body, state), GoalKind.FATIGUE)
    assert first not in ((20.0, 17.0), (19.0, 18.0))
    onward = _walking_to(_body(), (int(first[0]), int(first[1])))
    assert rest_tile_for(state, _knowing(onward, state), GoalKind.FATIGUE) == first


@pytest.mark.parametrize("kind", ["inn", "guild"])
def test_a_door_tile_is_one_step_from_a_building_of_any_kind(kind):
    state = AuthoritativeState(tick=500, seed=1, buildings={INN: BuildingState(id=INN, kind=kind, position=(20.0, 20.0))})
    assert all(on_a_door(state, tile) for tile in ((20, 19), (20, 21), (19, 20), (21, 20)))
    assert not any(on_a_door(state, tile) for tile in ((19, 19), (21, 21), (20, 18), (22, 20), (5, 5)))


def _off(body, *others, buildings=(), **extra):
    """The tile ``body`` steps to, knowing every building of the world."""
    state = _state(body, *others, **extra)
    state = replace(state, buildings={**state.buildings, **{b.id: b for b in buildings}})
    knowing = _knowing(body, state)
    return tile_off_the_doors(state, knowing, purpose_of(knowing, None, OBJECTIVE_WALK_MODE))


def test_from_a_door_it_steps_to_the_nearest_tile_two_from_every_door():
    assert _off(_body()) == FIRST


def test_the_tile_is_clear_of_the_doors_of_a_second_building_too():
    spot = _off(_body(), buildings=(BuildingState(id=11, kind="guild", position=(20.0, 16.0)),))
    assert spot is not None and spot != FIRST
    assert all(abs(spot[0] - x) + abs(spot[1] - y) > SLEEP_DEBT.door_clearance for x, y in ((20, 20), (20, 16)))


def test_a_tile_with_a_body_on_it_or_harmful_land_is_passed_over():
    assert _off(_body(), _body(at=(20, 17), eid=2)) == (19.0, 18.0)
    assert _off(_body(), regions=_regions(0.5, 0.0)) == (18.0, 19.0)


def test_with_only_tiles_one_step_from_a_door_there_is_none(monkeypatch):
    monkeypatch.setattr(type(SLEEP_DEBT), "rest_search", property(lambda self: 1))
    assert _off(_body()) is None
    assert _spot(_body()) == (20.0, 18.0)  # resting still takes the one-step tile


def test_the_tile_of_its_stored_walk_is_kept_while_allowed():
    body = _body()
    purpose = purpose_of(body, None, OBJECTIVE_WALK_MODE)
    walking = replace(body, navigation=replace(body.navigation, target=(18.0, 19.0), target_purpose=purpose))
    assert _off(walking) == (18.0, 19.0)
    assert _off(walking, _body(at=(18, 19), eid=2)) == FIRST


AREA = [(x, y) for x in range(16, 25) for y in range(16, 25) if (x, y) != (20, 20)]


@pytest.mark.parametrize("tile", AREA)
def test_the_goal_never_names_a_tile_the_act_refuses(tile):
    body = _body(at=tile)
    state = _state(body)
    spot = rest_tile_for(state, _knowing(body, state), GoalKind.FATIGUE)
    at = (int(spot[0]), int(spot[1]))
    assert may_rest_at(state, body, at)
    assert no_bed_in_reach(state, body, at) is None
    assert (at == tile) is may_rest_at(state, body, tile, SLEEP_DEBT.door_clearance)
