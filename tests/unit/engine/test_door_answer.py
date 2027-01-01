"""TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE: one answer at the door (``door_answer``): every service with every answer it can give, which answer wins when two hold, the end of a
visit for each answer, and what the body remembers of it. Two kinds of body where the kind matters: a human keeps coin, a wolf does not."""
from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest

from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.core.cognition import KnownPlace, PlaceRefusal, PlaceSign, RefusalPurpose
from src.core.state import (
    AuthoritativeState,
    BuildingState,
    InventoryComponent,
    ItemStack,
    RegionState,
)
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectState,
    ProjectStatus,
)
from src.engine.building_arrival import building_arrival_update
from src.engine.door_answer import DoorAnswer, door_answer, visit_answers
from src.engine.known_places import (
    arrival_refusals,
    known_sale_place,
    refused_for,
    with_known_places,
    with_refusals,
)
from src.engine.tactical_objective import arrived_meal
from tests.unit.engine.test_earn_shift import (  # noqa: F401  (_consumers: the module's autouse content fixture)
    _consumers,
    _state,
    _worker,
)

BID = 12
HERE = (11.0, 10.0)
MONSTER_LAND = RegionState(id="land", name="Land", bounds=(0, 0, 60, 60), owner_faction_id=1)  # hostile to a town body
SELL, WORK, MEAL, BED, MEMBERSHIP = RefusalPurpose.SELL, RefusalPurpose.WORK, RefusalPurpose.MEAL, RefusalPurpose.BED, RefusalPurpose.MEMBERSHIP
A = DoorAnswer


def _body(hunger: float = 60.0, gold: int = 0, goods: int = 0, item: str = "wood", **bio: float) -> Any:
    body = _worker(hunger=hunger, gold=gold, pos=(10.0, 10.0))
    items = [ItemStack(item, goods)] if goods else []
    return replace(body, inventory=replace(body.inventory, items=items), biological=replace(body.biological, **bio))


def _wolf() -> Any:
    wolf = V2EntityBuilder(1).kind("wolf").properties({"species_id": "wolf"}).location(10.0, 10.0).inventory(gold=0).build()
    return replace(wolf, biological=replace(wolf.biological, hunger=60.0), inventory=replace(wolf.inventory, items=[ItemStack("wood", 3)]))


def _building(kind: str = "shop", gold: int = 100, hires: bool = False, functional: bool = True, **kw: Any) -> BuildingState:
    return BuildingState(id=BID, kind=kind, position=HERE, functional=functional, hires_for_pay=hires, inventory=InventoryComponent(gold=gold), **kw)


def _world(body: Any, building: BuildingState, hostile: bool = False) -> AuthoritativeState:
    state = _state(body, building)
    return replace(state, regions={MONSTER_LAND.id: MONSTER_LAND}) if hostile else state


def _answer(body: Any, building: BuildingState, service: RefusalPurpose, hostile: bool = False) -> DoorAnswer:
    return door_answer(_world(body, building, hostile), body, building, service)


# ── every service with every answer it can give ──────────────────────────────

@pytest.mark.parametrize("body,building,hostile,expected", [
    (_body(goods=3), _building("inn"), False, A.NOT_OFFERED),
    (_wolf(), _building(), False, A.OWN_MATTER),
    (_body(goods=3), _building(), True, A.REFUSED),
    (_body(goods=3), _building(functional=False), False, A.CANNOT_NOW),
    (_body(), _building(), False, A.OWN_MATTER),
    (_body(goods=3), _building(gold=0), False, A.CANNOT_NOW),
    (_body(goods=3), _building(), False, A.YES),
])
def test_sell(body: Any, building: BuildingState, hostile: bool, expected: DoorAnswer) -> None:
    """A sale, tested from left to right."""
    assert _answer(body, building, SELL, hostile) is expected


@pytest.mark.parametrize("body,building,hostile,expected", [
    (_body(), _building(), False, A.NOT_OFFERED),
    (_wolf(), _building(hires=True), False, A.OWN_MATTER),
    (_body(hunger=5.0), _building(hires=True), False, A.OWN_MATTER),
    (_body(gold=5), _building(hires=True), False, A.OWN_MATTER),
    (_body(), _building(hires=True, functional=False), False, A.CANNOT_NOW),
    (_body(), _building(hires=True), True, A.REFUSED),
    (_body(sleep_debt=99.0), _building(hires=True), False, A.OWN_MATTER),
    (_body(), _building(hires=True, gold=0), False, A.CANNOT_NOW),
    (_body(), _building(hires=True), False, A.YES),
])
def test_work(body: Any, building: BuildingState, hostile: bool, expected: DoorAnswer) -> None:
    """A shift, tested from left to right."""
    assert _answer(body, building, WORK, hostile) is expected


@pytest.mark.parametrize("hostile,body,building", [
    (True, _body(), _building(hires=True)),
    (False, _body(sleep_debt=99.0), _building(hires=True)),
    (False, _body(), _building(hires=True, gold=0)),
])
def test_a_threat_makes_the_shift_wait_whatever_comes_after(monkeypatch: pytest.MonkeyPatch, hostile: bool, body: Any, building: BuildingState) -> None:
    """Under a present threat the visit waits, with a hostile holder, a shift the body would not survive or a wage that cannot be paid."""
    monkeypatch.setattr("src.engine.door_answer.held_work_is_threatened", lambda e, s: True)
    assert _answer(body, building, WORK, hostile) is A.WAIT


@pytest.mark.parametrize("body,building,hostile,expected", [
    (_body(gold=5), _building(), False, A.NOT_OFFERED),
    (_wolf(), _building("inn"), False, A.OWN_MATTER),
    (_body(hunger=5.0, gold=5), _building("inn"), False, A.OWN_MATTER),
    (_body(gold=0), _building("inn"), False, A.OWN_MATTER),
    (_body(gold=5), _building("inn", functional=False), False, A.CANNOT_NOW),
    (_body(gold=5), _building("inn"), False, A.YES),
    (_body(gold=5), _building("inn"), True, A.YES),   # the holder is not asked for a meal
])
def test_meal(body: Any, building: BuildingState, hostile: bool, expected: DoorAnswer) -> None:
    """A meal, tested from left to right."""
    assert _answer(body, building, MEAL, hostile) is expected


def _full_inn() -> tuple:
    """(a body with coin, an inn whose one bed another body lies in)."""
    lodger = _worker(gold=5, pos=HERE)
    lodger = replace(lodger, id=2, navigation=replace(lodger.navigation, lodged_in=BID))
    return lodger, _building("inn", beds=1)


def test_bed() -> None:
    """A bed: free, full, or no coin for it; the holder is not asked, and a building that lodges nobody or does not work answers as today."""
    rich, poor = _body(gold=50), _body(gold=0)
    assert _answer(rich, _building("inn", beds=1), BED, hostile=True) is A.YES
    assert _answer(poor, _building("inn", beds=1), BED) is A.OWN_MATTER
    assert _answer(poor, _building("inn"), BED) is A.YES                        # no declared beds
    assert _answer(poor, _building("inn", beds=1, functional=False), BED) is A.YES
    assert _answer(_wolf(), _building("inn", beds=1), BED) is A.YES             # keeps no coin: its rest runs as it did
    lodger, inn = _full_inn()
    state = _state(rich, inn)
    state = replace(state, entities={**state.entities, 2: lodger})
    assert door_answer(state, rich, inn, BED) is A.FULL
    assert door_answer(state, lodger, inn, BED) is A.YES                        # already lodged there


def test_membership() -> None:
    """A hall: it serves the body or it refuses it."""
    hall = _building("adventurers_guild")
    assert _answer(_body(), hall, MEMBERSHIP) is A.YES
    assert _answer(_body(), hall, MEMBERSHIP, hostile=True) is A.REFUSED


def test_the_joint_value_is_not_asked() -> None:
    """The old joint purpose is for reading a save only."""
    with pytest.raises(ValueError):
        _answer(_body(), _building(), RefusalPurpose.TRADE_OR_WORK)


def test_the_answers_of_a_need_come_in_order() -> None:
    """One list per need: the arrival and the memory ask the same one."""
    body, building = _body(), _building()
    state = _world(body, building)
    assert [p for p, _ in visit_answers(state, body, building, "hunger")] == [SELL, MEAL, WORK]
    assert [p for p, _ in visit_answers(state, body, building, "fatigue")] == [p for p, _ in visit_answers(state, body, building, "recover")] == [BED]
    assert [p for p, _ in visit_answers(state, body, building, "guild_join")] == [MEMBERSHIP]
    assert visit_answers(state, body, building, "social") == ()


# ── the end of a visit, and what is remembered of it ─────────────────────────

def _project(kind: GoalKind = GoalKind.HUNGER) -> ProjectState:
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=str(BID), target_position=HERE, status=ObjectiveStatus.ACTIVE)
    return ProjectState(id="p1", kind=kind, status=ProjectStatus.ACTIVE, score=100.0, objectives=[objective], active_objective_id=objective.id)


def _visit(body: Any, building: BuildingState, hostile: bool = False, kind: GoalKind = GoalKind.HUNGER) -> tuple:
    """(the act asked, the project's end status, its reason, the refusals written) of one arrival."""
    project = _project(kind)
    body = replace(body, strategic=replace(body.strategic, projects={project.id: project}, current_project_id=project.id, current_objective_id="o1"))
    state = _world(body, building, hostile)
    update = building_arrival_update(state, body, project, BID)
    written = {purpose: tick for (_, purpose), tick in arrival_refusals(state, body).items()}
    act = None if update.task is None else update.task.payload_set["action"]
    ended = None if update.strategic is None else update.strategic.projects_add_or_update[0]
    return act, None if ended is None else ended.status, None if ended is None else ended.ended_by, written


DONE, DROPPED = ProjectStatus.COMPLETED, ProjectStatus.ABANDONED


@pytest.mark.parametrize("body,building,hostile,status,reason,written", [
    (_body(goods=3), _building(), True, DROPPED, ProjectEnd.REFUSED, {SELL: 500}),
    (_body(goods=3), _building(gold=0), False, DROPPED, ProjectEnd.WAY_CLOSED, {SELL: 500}),
    (_body(goods=3, item="iron_ore"), _building(gold=1), False, DROPPED, ProjectEnd.WAY_CLOSED, {SELL: 500}),   # coin below one unit's price
    (_body(), _building(hires=True, gold=0), False, DROPPED, ProjectEnd.WAY_CLOSED, {WORK: 500}),
    (_body(), _building(hires=True), True, DROPPED, ProjectEnd.REFUSED, {SELL: 500, WORK: 500}),
    (_body(gold=5), _building("inn", functional=False), False, DROPPED, ProjectEnd.WAY_CLOSED, {MEAL: 500}),
    (_body(), _building(), True, DROPPED, ProjectEnd.REFUSED, {SELL: 500}),                     # a hostile holder refuses before the goods are looked at
    (_body(), _building(), False, DONE, None, {}),                                              # nothing to sell: rule 3
    (_body(), _building("inn"), False, DONE, None, {}),                                         # no coin for a meal: rule 3
    (_body(gold=5, goods=3), _building(), True, DONE, None, {SELL: 500}),                       # it can pay a meal and none is sold here
    (_body(hunger=5.0), _building(gold=0), False, DONE, None, {}),                              # fed
    (_body(hunger=5.0), _building(), True, DONE, None, {SELL: 500}),
    (_body(hunger=5.0, gold=5), _building("inn", functional=False), False, DONE, None, {}),
    (_body(hunger=5.0, goods=3), _building(), True, DONE, None, {SELL: 500}),                   # fed, and the refusal is still remembered
])
def test_the_end_of_a_hunger_visit(body: Any, building: BuildingState, hostile: bool, status: ProjectStatus, reason: Any, written: dict) -> None:  # noqa: PLR0913  (one parameter per column of the row)
    """No act; the project ends by what the place answered, and only a refusal, a thing it cannot do now or a full bed is remembered."""
    act, got_status, got_reason, got_written = _visit(body, building, hostile)
    assert act is None
    assert (got_status, got_reason) == (status, reason)
    assert {p: t for p, t in got_written.items() if t is not None} == written


@pytest.mark.parametrize("body,building,action,cleared", [
    (_body(goods=3), _building(), "SELL", SELL),
    (_body(), _building(hires=True), "WORK", WORK),
    (_body(gold=5), _building("inn"), "EAT", MEAL),
])
def test_a_served_visit_asks_its_act_and_clears_that_refusal(body: Any, building: BuildingState, action: str, cleared: RefusalPurpose) -> None:
    """The control of the rows above."""
    act, status, _, written = _visit(body, building)
    assert (act, status) == (action, None)
    assert written[cleared] is None


def test_under_a_threat_the_visit_waits(monkeypatch: pytest.MonkeyPatch) -> None:
    """No act, no end, nothing remembered."""
    monkeypatch.setattr("src.engine.door_answer.held_work_is_threatened", lambda e, s: True)
    assert _visit(_body(), _building(hires=True)) == (None, None, None, {})


def test_no_coin_for_a_bed_ends_way_closed_and_writes_nothing() -> None:
    """The body lacks coin; the inn is not at fault."""
    assert _visit(_body(gold=0), _building("inn", beds=1), kind=GoalKind.FATIGUE) == (None, DROPPED, ProjectEnd.WAY_CLOSED, {})


@pytest.mark.parametrize("gold,functional,meal", [(5, True, True), (5, False, False), (0, True, False)])
def test_the_tactical_reading_of_an_arrived_meal_takes_the_meal_only(gold: int, functional: bool, meal: bool) -> None:
    """``arrived_meal`` reads the EAT act of the arrival and nothing else: a visit that ends, completed or failed, is no meal."""
    project = _project()
    body = _body(gold=gold)
    body = replace(body, navigation=replace(body.navigation, position=HERE))
    body = replace(body, strategic=replace(body.strategic, projects={project.id: project}, current_project_id=project.id, current_objective_id="o1"))
    state = _world(body, _building("inn", functional=functional))
    found = arrived_meal(state, body, lambda s, o: (HERE, None, BID))
    assert (found is not None) is meal


def test_a_refusal_bars_neither_another_shop_nor_this_one_once_it_serves() -> None:
    """The refused shop is skipped for the farther one, and a served visit clears its refusal."""
    near = KnownPlace("building:12", "shop", HERE, 1, PlaceSign(serves=("SELL",)), refusals=(PlaceRefusal(SELL, 400),))
    far = KnownPlace("building:13", "shop", (20.0, 10.0), 1, PlaceSign(serves=("SELL",)))
    body = with_known_places(_body(goods=3), [near, far], 8)
    state = _state(body, _building())
    assert known_sale_place(state, body).place_id == far.place_id
    spatial = with_refusals(body.cognition.memory.spatial, {(near.place_id, SELL): None})
    body = replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=spatial)))
    assert known_sale_place(state, body).place_id == near.place_id


# ── the memory: one refusal per service ──────────────────────────────────────

def _place(*refusals: PlaceRefusal) -> KnownPlace:
    return KnownPlace(f"building:{BID}", "shop", HERE, 1, refusals=refusals)


@pytest.mark.parametrize("refused,open_purpose", [(SELL, WORK), (WORK, SELL)])
def test_a_refusal_of_one_service_leaves_the_other_open(refused: RefusalPurpose, open_purpose: RefusalPurpose) -> None:
    """A shop that will not buy may still hire, and the reverse."""
    place, settings = _place(PlaceRefusal(refused, 100)), perception_settings()
    assert refused_for(place, refused, 100, settings)
    assert not refused_for(place, open_purpose, 100, settings)


def test_the_joint_refusal_of_an_old_save_bars_selling_and_working_until_its_time_is_over() -> None:
    """A loaded ``TRADE_OR_WORK`` is still read for both, and for nothing else."""
    place, settings = _place(PlaceRefusal(RefusalPurpose.TRADE_OR_WORK, 100)), perception_settings()
    last = 100 + settings.place_recheck_ticks - 1
    assert refused_for(place, SELL, last, settings) and refused_for(place, WORK, last, settings)
    assert not refused_for(place, SELL, last + 1, settings) and not refused_for(place, WORK, last + 1, settings)
    assert not refused_for(place, MEAL, 100, settings) and not refused_for(place, BED, 100, settings)
