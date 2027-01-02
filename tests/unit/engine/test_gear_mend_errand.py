"""TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR: the gear goal's second way, mending: the bid, the task at the smith or with a kit, and the errand's ends.

The kept-back coin is pinned here (``engine.coin_reserve``), so the sums do not move with the settings. An iron sword at 30 costs 28 to mend: 29 coins above the
kept-back part would mend it whole, and 9 lift it just above the line of 50."""
from __future__ import annotations

from dataclasses import replace

import pytest

import src.core.registries  # noqa: F401  (seeds the item registry from content)
from src.ai.goals.gear_scorer import GearScorer
from src.ai.goals.land_price import price_land
from src.ai.goals.live_record_route import errand_record_closed
from src.content.repository import CatalogRepository
from src.core.action_record import ActionRecord, ActionTarget, TargetSort, names_target
from src.core.builder import V2EntityBuilder
from src.core.cognition import (
    CLASS_BUILDING,
    CLASS_NODE,
    PLACE_ID_PREFIX,
    KnownPlace,
    PlaceSign,
)
from src.core.state import (
    AuthoritativeState,
    BuildingState,
    EquipSlot,
    InventoryComponent,
    ItemStack,
    RegionState,
)
from src.core.strategic import (
    BODY_TARGET_PREFIX,
    ErrandAct,
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectState,
    ProjectStatus,
    body_target,
    end_record,
)
from src.engine import mending
from src.engine.behavior_consumers import (
    configure_behavior_consumers,
    reset_behavior_consumers,
)
from src.engine.errand_ways import way_of
from src.engine.known_places import with_known_places
from src.engine.land_cost import land_cost

pytestmark = [pytest.mark.domain("economy"), pytest.mark.level("unit")]

RESERVE = 20
SMITH_AT = (20.0, 20.0)
BY_IT = (20.0, 21.0)
FAR = (10.0, 10.0)
PLACE = "building:1"
HAND, TORSO = EquipSlot.MAIN_HAND, EquipSlot.TORSO


@pytest.fixture(scope="module", autouse=True)
def _consumers():
    repo = CatalogRepository("data/content")
    repo.load_all()
    configure_behavior_consumers(repo)
    yield
    reset_behavior_consumers()


@pytest.fixture(autouse=True)
def _reserve(monkeypatch):
    monkeypatch.setattr(mending, "coin_reserve", lambda: RESERVE)


def _body(at=FAR, *, worn=30.0, armour=None, gold: int = 100, kit: bool = False, knows: bool = True):
    body = V2EntityBuilder(1).kind("human").properties({"species_id": "human"}).location(*at).build()
    slots, durability = {HAND: "iron_sword"}, {HAND: worn}
    if armour is not None:
        slots[TORSO], durability[TORSO] = "leather_armor", armour
    body = replace(body, equipment=replace(body.equipment, slots=slots, durability=durability),
                   inventory=replace(body.inventory, gold=gold, items=[ItemStack("repair_kit", 1)] if kit else []))
    places = [KnownPlace(PLACE, "blacksmith", SMITH_AT, 0, PlaceSign(open=True, serves=("REPAIR",)))] if knows else []
    return with_known_places(body, places, 8)


def _state(body, *, functional: bool = True) -> AuthoritativeState:
    smith = BuildingState(id=1, kind="blacksmith", position=SMITH_AT, functional=functional, inventory=InventoryComponent(gold=0))
    return AuthoritativeState(tick=100, seed=1, entities={body.id: body}, buildings={1: smith}, building_tiles={(20, 20): "blacksmith"})


def _bid(body):
    return GearScorer().score(body, _state(body))


def _project(target: str = PLACE, position=SMITH_AT) -> ProjectState:
    objective = ObjectiveState(id=f"gear_{target}", kind=ObjectiveKind.REACH_LOCATION, target=target, target_position=position,
                               status=ObjectiveStatus.ACTIVE, errand_act=ErrandAct.MEND.value)
    return ProjectState(id="proj_gear_1", kind=GoalKind.GEAR, objectives=[objective], active_objective_id=objective.id)


def _with(body, project: ProjectState, *, current: bool = True):
    return replace(body, strategic=replace(body.strategic, projects={project.id: project}, current_project_id=project.id if current else None))


def _task(body, project):
    way = way_of(GoalKind.GEAR, ErrandAct.MEND.value)
    return way.door_task(_state(body), body, project, project.objectives[0])


def _end(body, project, **smith):
    closed = errand_record_closed(_state(body, **smith), body, project)
    return None if closed is None else closed.ended_by


@pytest.mark.parametrize("at,kit,target", [(BY_IT, False, ActionTarget(TargetSort.BUILDING, 1)), (FAR, True, ActionTarget(TargetSort.SELF, 1))], ids=["smith", "kit"])
def test_a_running_mend_costs_what_is_left_of_it(at, kit, target):
    place, position = (body_target(1), at) if kit else (PLACE, SMITH_AT)
    body = _with(_body(at, kit=kit), _project(place, position))
    body = replace(body, action=ActionRecord("repair", target, since_tick=81, until_tick=120))
    land = RegionState(id="bad", name="bad", bounds=(0, 0, 40, 40), hazard_level=2.0, hazard_kind="NATURAL_TERRAIN")
    state = replace(_state(body), regions={"bad": land})
    score = GearScorer().score(body, state)

    assert score.stay_ticks == 40, "the action row's length"
    left = land_cost(body, state, score.target_pos, 20)
    assert 0.0 < left < land_cost(body, state, score.target_pos, 40)
    assert price_land(body, state, [score])[0].land_price == pytest.approx(left)


@pytest.mark.parametrize("target_id,target,named", [
    ("building:7", ActionTarget(TargetSort.BUILDING, 7), True),
    ("building:7", ActionTarget(TargetSort.NODE, 7), False),
    ("node:7", ActionTarget(TargetSort.NODE, 7), True),
    (body_target(7), ActionTarget(TargetSort.SELF, 7), True),
    (body_target(7), ActionTarget(TargetSort.BUILDING, 7), False),
    ("building:8", ActionTarget(TargetSort.BUILDING, 7), False),
    ("7", ActionTarget(TargetSort.NODE, 7), True),
    (None, ActionTarget(TargetSort.NODE, 7), False),
])
def test_a_goals_target_names_a_running_target_by_sort_and_number(target_id, target, named):
    assert names_target(target_id, target) is named


def test_the_prefixes_the_target_helper_writes_out_are_the_ones_goals_use():
    assert names_target(f"{PLACE_ID_PREFIX[CLASS_BUILDING]}7", ActionTarget(TargetSort.BUILDING, 7))
    assert names_target(f"{PLACE_ID_PREFIX[CLASS_NODE]}7", ActionTarget(TargetSort.NODE, 7))
    assert body_target(7).startswith(BODY_TARGET_PREFIX) and BODY_TARGET_PREFIX == "body:"


def test_an_iron_sword_at_30_bids_27_for_the_known_smith():
    bid = _bid(_body())

    assert (bid.utility, bid.target_id, bid.errand_act) == (27.0, PLACE, ErrandAct.MEND.value)


@pytest.mark.parametrize("body,bids", [
    (_body(worn=50.0), True),
    (_body(worn=51.0), False),
    (_body(gold=RESERVE + 9), True),
    (_body(gold=RESERVE + 8), False),
    (_body(knows=False), False),
    (_body(gold=0, kit=True, knows=False), True),
    (_body(worn=51.0, kit=True), False),
], ids=["at_the_line", "above_it", "lifts_above_the_line", "lifts_only_to_it", "no_known_smith", "kit_without_coin", "kit_nothing_low"])
def test_who_sets_out(body, bids):
    assert (_bid(body).utility > 0.0) is bids


def test_little_coin_that_goes_to_the_weapon_above_the_line_offers_nothing():
    poor, rich = _body(worn=60.0, armour=30.0, gold=RESERVE + 10), _body(worn=60.0, armour=30.0, gold=500)

    assert _bid(poor).utility == 0.0
    armour_only = _bid(_body(worn=100.0, armour=30.0, gold=500)).utility
    assert _bid(rich).utility == armour_only > 0.0, "the gain counts only the piece it lifts, not the weapon at 60"


def test_with_a_kit_only_the_kit_is_offered_also_beside_the_smith():
    body = _body(BY_IT, kit=True)
    bid = _bid(body)

    assert (bid.target_id, bid.target_pos, bid.utility) == (body_target(body.id), BY_IT, 27.0)
    assert _task(body, _project(body_target(body.id), BY_IT)) == {"action": "REPAIR"}


def test_the_smith_is_asked_only_by_a_body_that_stands_at_it():
    assert _task(_body(FAR), _project()) is None
    assert _task(_body(BY_IT), _project()) == {"action": "REPAIR", "target_id": 1}


@pytest.mark.parametrize("kit", [False, True], ids=["smith", "kit"])
def test_the_held_errand_keeps_its_place_and_its_bid(kit):
    body = _body(kit=kit)
    project = _project(body_target(body.id), FAR) if kit else _project()
    bid = _bid(_with(body, project))

    assert (bid.target_id, bid.utility) == (project.objectives[0].target, 27.0)


def test_the_errand_arrives_once_nothing_is_at_the_line():
    assert _end(_body(BY_IT, worn=51.0), _project()) is ProjectEnd.ARRIVED
    assert _end(_body(BY_IT), _project()) is None, "worn, payable and at the smith: it goes on"
    assert _end(_body(FAR), _project()) is None, "on the way"


@pytest.mark.parametrize("body,smith", [(_body(BY_IT, gold=RESERVE), {}), (_body(BY_IT), {"functional": False})], ids=["no_coin", "smith_shut"])
def test_a_smith_where_nothing_can_be_done_refuses(body, smith):
    assert _end(body, _project(), **smith) is ProjectEnd.REFUSED


def test_a_kit_errand_is_present_while_the_kit_is_carried():
    kitted = _body(kit=True)
    own = _project(body_target(kitted.id), FAR)

    assert _end(kitted, own) is None
    assert _end(_body(), own) is ProjectEnd.PLACE_GONE


@pytest.mark.parametrize("kit", [False, True], ids=["smith", "kit"])
def test_a_refused_place_rests(kit):
    body = _body(kit=kit)
    project = _project(body_target(body.id), FAR) if kit else _project()
    refused = _with(body, end_record(project, ProjectStatus.ABANDONED, ProjectEnd.REFUSED, 90), current=False)

    assert _bid(refused).utility == 0.0
