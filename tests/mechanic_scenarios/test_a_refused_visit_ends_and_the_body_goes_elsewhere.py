"""TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE, through the real kernel: a visit the place can do nothing with ends, what the place said is remembered on the known place, and the
body goes on to another one.

1. A shop whose holder is hostile refuses the sale: the body leaves, works at a hiring inn, is paid and eats. Control: the shop serves it, and it sells.
2. A shop with one coin cannot buy: the body sells at a farther one. Control: the near shop has enough.
3. A shop that hires and cannot buy: the body works there. Control: its shelves have room, and it sells.
4. A remembered refusal past the recheck time: the body walks back and sells. Control: inside the recheck time it does not come back.
5. The refusing shop is the only known place: the body searches elsewhere and is not at that door again. Control: the shop serves it.

The two kinds are a human and an orc, each with its own hostile holder: both keep coin, as every body that sells does. Every body knows its places as a sighting with no holder, from before
the holder was what it is now; no shop or inn is in sight at the start. Nothing is forced during a run."""
from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import Any

import pytest

from src.content.perception_settings import perception_settings
from src.content_semantics.faction import get_faction_semantics_service
from src.core.cognition import KnownPlace, PlaceRefusal, PlaceSign, RefusalPurpose
from src.core.enums import Faction
from src.core.state import (
    AuthoritativeState,
    BuildingState,
    EntityState,
    InventoryComponent,
    RegionState,
    TaskComponent,
)
from src.engine.known_places import with_known_places
from src.engine.perceived_neighbours import DEFAULT_RADIUS
from src.engine.serves import keeps_coin, serves
from src.engine.shop_sale import unit_price
from src.engine.work_shift import WAGE_GOLD
from tests.helpers.clock import DAWN_WORLD_TIME
from tests.helpers.entities import stack
from tests.helpers.scenario import ControlledRun, run_with_control
from tests.unit.engine.lodging_kernel import hero

pytestmark = [pytest.mark.domain("economy"), pytest.mark.level("mechanic_scenario")]

SHOP_ID, INN_ID, FAR_SHOP_ID = 10, 11, 12
START, SHOP_AT, INN_AT, FAR_SHOP_AT = (20.0, 10.0), (32.0, 10.0), (8.0, 10.0), (2.0, 10.0)
HUNGRY = 40.0  # past the line where a hungry body acts on it, far below starving
GOODS, UNITS = "iron_ore", 3
PURSE = 100
NOW = 1000  # the first tick of the scene about an old refusal, so that a refusal can be older than the recheck time
KINDS = {"human": ("town_council", Faction.MONSTER_HORDE), "orc": ("orc_clan", Faction.TOWN_COUNCIL)}  # species -> (its people, a holder hostile to them)

kinds = pytest.mark.parametrize("species", sorted(KINDS))

Row = dict[str, Any]
Trace = Sequence[Row]


def _body(species: str, knows: list[KnownPlace]) -> EntityState:
    people = KINDS[species][0]
    body = hero(1, START, debt=0.0, gold=0, action=None, project=False)
    identity = replace(body.identity, faction=get_faction_semantics_service().get_legacy_faction_bucket(people),
                       properties={**body.identity.properties, "species_id": species, "faction_id": people})
    body = replace(body, kind=species, identity=identity, task=TaskComponent(), biological=replace(body.biological, hunger=HUNGRY),
                   inventory=replace(body.inventory, items=[stack(GOODS, UNITS)]))
    return with_known_places(body, knows, 8)


def _shop_place(building_id: int = SHOP_ID, at: tuple[float, float] = SHOP_AT, *, work: bool = False, refused_at: int | None = None) -> KnownPlace:
    refusals = () if refused_at is None else (PlaceRefusal(RefusalPurpose.SELL, refused_at),)
    return KnownPlace(f"building:{building_id}", "shop", at, 1, PlaceSign(open=True, serves=("SELL",), work_offered=work), refusals=refusals)


def _inn_place() -> KnownPlace:
    return KnownPlace(f"building:{INN_ID}", "inn", INN_AT, 1, PlaceSign(open=True, serves=("EAT", "REST"), work_offered=True))


def _shop(building_id: int = SHOP_ID, at: tuple[float, float] = SHOP_AT, *, gold: int = PURSE) -> BuildingState:
    return BuildingState(id=building_id, kind="shop", position=at, functional=True, inventory=InventoryComponent(gold=gold))


def _inn() -> BuildingState:
    return BuildingState(id=INN_ID, kind="inn", position=INN_AT, functional=True, hires_for_pay=True, inventory=InventoryComponent(gold=PURSE))


def _world(body: EntityState, buildings: list[BuildingState], *, holder: Faction | None = None, shop_land: str = "FOREST", tick: int = 1) -> AuthoritativeState:
    """Open land west of x=27 that nobody holds, and the land east of it, where the near shop stands, under `holder`."""
    regions = {"home": RegionState(id="home", name="Home", kind="FOREST", bounds=(0, 0, 26, 29), hazard_level=0.0),
               "east": RegionState(id="east", name="East", kind=shop_land, bounds=(27, 0, 44, 29), hazard_level=0.0,
                                   owner_faction_id=None if holder is None else int(holder))}
    return AuthoritativeState(tick=tick, seed=1, world_time=DAWN_WORLD_TIME, entities={1: body}, regions=regions, buildings={b.id: b for b in buildings},
                              next_entity_id=2, next_node_id=1000, terrain={(x, y): "plain" for x in range(45) for y in range(30)})


def _row(state: AuthoritativeState) -> Row:
    body = state.entities[1]
    strategic = body.strategic
    project = strategic.projects.get(strategic.current_project_id) if strategic.current_project_id else None
    target = next((o.target for o in project.objectives if o.id == project.active_objective_id), None) if project else None
    known = body.cognition.memory.spatial.known_places
    return {"tick": state.tick, "pos": body.navigation.position, "gold": body.inventory.gold, "goods": sum(s.quantity for s in body.inventory.items if s.item_id == GOODS),
            "hunger": body.biological.hunger, "alive": body.combat.alive, "action": None if body.action is None else body.action.action, "target": target,
            "refused": {(place_id, r.purpose): r.tick for place_id, place in known.items() for r in place.refusals}}


def _at(row: Row, position: tuple[float, float]) -> bool:
    return abs(row["pos"][0] - position[0]) + abs(row["pos"][1] - position[1]) <= 1.5


def _first(trace: Trace, test: Callable[[Row], bool], start: int = 0) -> int | None:
    return next((i for i in range(start, len(trace)) if test(trace[i])), None)


def _sale(trace: Trace) -> int | None:
    """The index of the first tick on which goods left the body for coin."""
    return next((i for i in range(1, len(trace)) if trace[i]["goods"] < trace[i - 1]["goods"] and trace[i]["gold"] > trace[i - 1]["gold"]), None)


def _meal(trace: Trace) -> int | None:
    return next((i for i in range(1, len(trace)) if trace[i - 1]["hunger"] - trace[i]["hunger"] > 5.0), None)


def _run(species: str, treatment: Callable[[], AuthoritativeState], control: Callable[[], AuthoritativeState],
         check: Callable[[AuthoritativeState, str], None], ticks: int) -> ControlledRun:
    """Both arms, after checking in each that the body is hungry, broke, holds its goods, has no other food and sees no place."""

    def check_setup(state: AuthoritativeState, arm: str) -> bool:
        body = state.entities[1]
        assert keeps_coin(body) and body.inventory.gold == 0 and body.biological.hunger == HUNGRY
        assert [(s.item_id, s.quantity) for s in body.inventory.items] == [(GOODS, UNITS)]
        assert body.identity.properties["species_id"] == species
        assert not (state.resource_nodes or state.corpses or state.ground_items), "no other food"
        assert all(abs(b.position[0] - START[0]) + abs(b.position[1] - START[1]) > DEFAULT_RADIUS for b in state.buildings.values()), "no place is in sight"
        check(state, arm)
        return True

    return run_with_control(treatment, ticks=ticks, observe=_row, trace=_row, stage_treatment=lambda state: state,
                            stage_control=lambda _: control(), check_setup=check_setup)


def _hostile_shop_world(species: str, held: bool) -> AuthoritativeState:
    body = _body(species, [_shop_place(), _inn_place()])
    return _world(body, [_shop(), _inn()], holder=KINDS[species][1] if held else None)


@kinds
def test_a_body_a_shop_refuses_leaves_it_works_at_an_inn_and_eats(species: str) -> None:
    """Scene 1."""

    def check(state: AuthoritativeState, arm: str) -> None:
        assert serves(state, state.entities[1], state.buildings[SHOP_ID]) is (arm == "control")
        assert serves(state, state.entities[1], state.buildings[INN_ID])

    run = _run(species, lambda: _hostile_shop_world(species, True), lambda: _hostile_shop_world(species, False), check, ticks=420)

    trace = run.treatment.trace
    refusal = (f"building:{SHOP_ID}", RefusalPurpose.SELL)
    door = _first(trace, lambda r: refusal in r["refused"])
    assert door is not None and _at(trace[door], SHOP_AT), f"it was never refused at the shop's door: {trace[-1]}"
    inn = _first(trace, lambda r: _at(r, INN_AT), door)
    assert inn is not None, f"it never reached the inn: {trace[-1]}"
    assert inn - door < 60, f"it stood on at the shop: refused on tick {trace[door]['tick']}, at the inn on tick {trace[inn]['tick']}"
    meal = _meal(trace)
    assert meal is not None and _at(trace[meal], INN_AT), f"it never ate at the inn: {trace[-1]}"
    assert any(r["action"] == "paid_shift" for r in trace[:meal]) and max(r["gold"] for r in trace) == WAGE_GOLD, "the meal is paid out of a shift"
    assert _sale(trace) is None and trace[-1]["goods"] == UNITS, "nothing was sold to the shop that refuses it"

    control = run.control.trace
    sale = _sale(control)
    assert sale is not None and _at(control[sale], SHOP_AT), f"served, it sells at the near shop: {control[-1]}"
    assert control[sale]["goods"] == 0
    assert not any(r["refused"] for r in control[:sale + 1])


def _two_shops_world(species: str, near_gold: int) -> AuthoritativeState:
    body = _body(species, [_shop_place(), _shop_place(FAR_SHOP_ID, FAR_SHOP_AT)])
    return _world(body, [_shop(gold=near_gold), _shop(FAR_SHOP_ID, FAR_SHOP_AT)])


@kinds
def test_a_body_a_shop_cannot_pay_sells_at_a_farther_shop(species: str) -> None:
    """Scene 2."""

    def check(state: AuthoritativeState, arm: str) -> None:
        near = state.buildings[SHOP_ID]
        assert near.inventory.gold == (1 if arm == "treatment" else PURSE)
        assert unit_price(state, near, GOODS) > 1, "one coin buys no unit"
        assert abs(SHOP_AT[0] - START[0]) < abs(FAR_SHOP_AT[0] - START[0]), "the shop that cannot pay is the nearer one"

    run = _run(species, lambda: _two_shops_world(species, 1), lambda: _two_shops_world(species, PURSE), check, ticks=160)

    trace = run.treatment.trace
    door = _first(trace, lambda r: (f"building:{SHOP_ID}", RefusalPurpose.SELL) in r["refused"])
    assert door is not None and _at(trace[door], SHOP_AT), f"the near shop never turned it away: {trace[-1]}"
    sale = _sale(trace)
    assert sale is not None and sale > door and _at(trace[sale], FAR_SHOP_AT), f"it never sold at the farther shop: {trace[-1]}"

    control = run.control.trace
    sale = _sale(control)
    assert sale is not None and _at(control[sale], SHOP_AT), f"the near shop can pay, and it sells there: {control[-1]}"


def _hiring_shop_world(species: str, full: bool) -> AuthoritativeState:
    body = _body(species, [_shop_place(work=True)])
    shelves = InventoryComponent(gold=PURSE, items=[stack("leather_armor", 1)], max_slots=1) if full else InventoryComponent(gold=PURSE)
    return _world(body, [replace(_shop(), inventory=shelves, hires_for_pay=True)])


@kinds
def test_a_body_a_hiring_shop_cannot_buy_from_works_there(species: str) -> None:
    """Scene 3."""

    def check(state: AuthoritativeState, arm: str) -> None:
        shop = state.buildings[SHOP_ID]
        assert shop.hires_for_pay and shop.inventory.gold == PURSE
        assert (len(shop.inventory.items) == shop.inventory.max_slots) is (arm == "treatment")

    run = _run(species, lambda: _hiring_shop_world(species, True), lambda: _hiring_shop_world(species, False), check, ticks=300)

    trace = run.treatment.trace
    shift = _first(trace, lambda r: r["action"] == "paid_shift")
    assert shift is not None and _at(trace[shift], SHOP_AT), f"it never started a shift at the shop: {trace[-1]}"
    assert _first(trace, lambda r: r["gold"] == WAGE_GOLD, shift) is not None, f"the shift was not paid: {trace[-1]}"
    assert _sale(trace) is None and trace[-1]["goods"] == UNITS
    assert (f"building:{SHOP_ID}", RefusalPurpose.SELL) in trace[shift]["refused"], "the sale it could not make is remembered"

    control = run.control.trace
    sale = _sale(control)
    assert sale is not None and _at(control[sale], SHOP_AT), f"with room on the shelves it sells: {control[-1]}"
    assert not any(r["action"] == "paid_shift" for r in control[:sale + 1])


def _refused_before_world(species: str, age: int) -> AuthoritativeState:
    body = _body(species, [_shop_place(refused_at=NOW - age), _inn_place()])
    return _world(body, [_shop(), _inn()], tick=NOW)


@kinds
def test_a_body_goes_back_to_a_shop_once_its_refusal_is_past_the_recheck_time(species: str) -> None:
    """Scene 4, staged at the later visit (the refusal itself is scene 1's): the arms differ in the age of the remembered refusal."""
    recheck = perception_settings().place_recheck_ticks
    ticks = 160

    def check(state: AuthoritativeState, arm: str) -> None:
        body = state.entities[1]
        age = state.tick - body.cognition.memory.spatial.known_places[f"building:{SHOP_ID}"].refusal_tick(RefusalPurpose.SELL)
        assert age == (recheck + 1 if arm == "treatment" else 100)
        assert arm == "treatment" or age + ticks < recheck, "the control's whole run is inside the recheck time"
        assert serves(state, body, state.buildings[SHOP_ID]), "the shop serves it now"

    run = _run(species, lambda: _refused_before_world(species, recheck + 1), lambda: _refused_before_world(species, 100), check, ticks=ticks)

    trace = run.treatment.trace
    sale = _sale(trace)
    assert sale is not None and _at(trace[sale], SHOP_AT), f"it never went back to sell: {trace[-1]}"
    assert (f"building:{SHOP_ID}", RefusalPurpose.SELL) not in trace[sale]["refused"], "served at the door, the old refusal is cleared"

    control = run.control.trace
    assert not any(_at(r, SHOP_AT) or r["target"] == str(SHOP_ID) for r in control), f"it came back inside the recheck time: {control[-1]}"
    assert any(_at(r, INN_AT) for r in control), f"it went to the inn instead: {control[-1]}"


def _only_shop_world(species: str, held: bool) -> AuthoritativeState:
    body = _body(species, [_shop_place()])
    return _world(body, [_shop()], holder=KINDS[species][1] if held else None, shop_land="TOWN")


@kinds
def test_a_body_that_knows_only_the_refusing_shop_searches_elsewhere_and_stays_away(species: str) -> None:
    """Scene 5: the shop stands in a settlement, where the search would walk first to a known place."""

    def check(state: AuthoritativeState, arm: str) -> None:
        assert state.regions["east"].kind == "TOWN", "a settlement"
        assert list(state.entities[1].cognition.memory.spatial.known_places) == [f"building:{SHOP_ID}"]
        assert serves(state, state.entities[1], state.buildings[SHOP_ID]) is (arm == "control")

    run = _run(species, lambda: _only_shop_world(species, True), lambda: _only_shop_world(species, False), check, ticks=400)

    trace = run.treatment.trace
    door = _first(trace, lambda r: (f"building:{SHOP_ID}", RefusalPurpose.SELL) in r["refused"])
    assert door is not None and _at(trace[door], SHOP_AT), f"it was never refused at the door: {trace[-1]}"
    assert len(trace) - door < perception_settings().place_recheck_ticks, "the rest of the run is inside the recheck time"
    left = _first(trace, lambda r: not _at(r, SHOP_AT), door)
    assert left is not None and left - door < 60, f"it stood on at the shop from tick {trace[door]['tick']}"
    back = _first(trace, lambda r: _at(r, SHOP_AT) or r["target"] == str(SHOP_ID), left)
    assert back is None, f"it was at that door again on tick {trace[back]['tick']}: {trace[back]}"
    assert max(abs(r["pos"][0] - SHOP_AT[0]) + abs(r["pos"][1] - SHOP_AT[1]) for r in trace[left:]) > DEFAULT_RADIUS, "it searched elsewhere"
    assert trace[-1]["alive"] and trace[-1]["goods"] == UNITS

    control = run.control.trace
    sale = _sale(control)
    assert sale is not None and _at(control[sale], SHOP_AT), f"served, it sells there: {control[-1]}"
