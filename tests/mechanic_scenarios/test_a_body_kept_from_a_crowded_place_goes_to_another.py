"""TCK-20261124-A-WAITING-BODY-TRIES-ANOTHER-PLACE, through the real kernel: a body that other bodies keep from a shop goes to another shop it knows when the walk there is shorter than the wait, and
sells there. The crowd is four bodies that cannot move on the four tiles beside the shop.

1. A second shop near the first: it leaves and sells there. Control: the second shop is far off, the crowd breaks up in time, and it waits and sells at the first.
2. Control of scene 1: it knows no second shop, and it waits for as long as the crowd stands.
3. Both near shops are crowded: it tries each once and then stays, it does not walk to and fro.

The two kinds are a human and an orc. Each body knows its places as sightings from before; no shop is in sight at the start. The one thing done during a run: the crowd that breaks up is taken out of the
world on a set tick, and the run goes on from there."""
from collections.abc import Sequence
from dataclasses import replace
from typing import Any

import pytest

from src.content_semantics.faction import get_faction_semantics_service
from src.core.cognition import KnownPlace, PlaceSign, RefusalPurpose
from src.core.state import (
    AuthoritativeState,
    BuildingState,
    EntityState,
    InventoryComponent,
    RegionState,
    StatusEffectState,
    TaskComponent,
)
from src.core.strategic import ProjectEnd
from src.engine.known_places import with_known_places
from tests.helpers.clock import DAWN_WORLD_TIME
from tests.helpers.entities import stack
from tests.helpers.scenario import run_scenario
from tests.unit.engine.lodging_kernel import hero

pytestmark = [pytest.mark.domain("economy"), pytest.mark.level("mechanic_scenario")]

SHOP_ID, OTHER_ID = 10, 12
START, SHOP_AT, NEAR_AT, FAR_AT = (20.0, 10.0), (32.0, 10.0), (32.0, 20.0), (2.0, 28.0)
BESIDE = ((31.0, 10.0), (33.0, 10.0), (32.0, 9.0), (32.0, 11.0))
GOODS, UNITS = "iron_ore", 3
PEOPLES = {"human": "town_council", "orc": "orc_clan"}
BREAKS_UP = 70   # the tick the crowd of the far control is gone: past the first give-up, before the body has stood as long as the far walk takes
TICKS = 300

kinds = pytest.mark.parametrize("species", sorted(PEOPLES))

Row = dict[str, Any]
Trace = Sequence[Row]


def _of(species: str, body: EntityState) -> EntityState:
    people = PEOPLES[species]
    identity = replace(body.identity, faction=get_faction_semantics_service().get_legacy_faction_bucket(people),
                       properties={**body.identity.properties, "species_id": species, "faction_id": people})
    return replace(body, kind=species, identity=identity, task=TaskComponent())


def _stander(species: str, body_id: int, at: tuple[float, float]) -> EntityState:
    body = _of(species, hero(body_id, at, debt=0.0, gold=0, action=None, project=False))
    frozen = StatusEffectState(kind="frozen", source="test", expires_tick=100_000)
    return replace(body, biological=replace(body.biological, hunger=0.0), combat=replace(body.combat, status_effects=(frozen,)))


def _world(species: str, other_at: tuple[float, float] | None, *, both_crowded: bool = False) -> AuthoritativeState:
    body = _of(species, hero(1, START, debt=0.0, gold=0, action=None, project=False))
    body = replace(body, biological=replace(body.biological, hunger=40.0), inventory=replace(body.inventory, items=[stack(GOODS, UNITS)]))
    shops = [(SHOP_ID, SHOP_AT)] + ([] if other_at is None else [(OTHER_ID, other_at)])
    body = with_known_places(body, [KnownPlace(f"building:{bid}", "shop", at, 1, PlaceSign(open=True, serves=("SELL",))) for bid, at in shops], 8)
    crowd = list(BESIDE)
    if both_crowded and other_at is not None:
        crowd += [(x - SHOP_AT[0] + other_at[0], y - SHOP_AT[1] + other_at[1]) for x, y in BESIDE]
    entities = {1: body, **{i: _stander(species, i, at) for i, at in enumerate(crowd, start=2)}}
    return AuthoritativeState(tick=1, seed=1, world_time=DAWN_WORLD_TIME, entities=entities,
                              regions={"land": RegionState(id="land", name="Land", kind="FOREST", bounds=(0, 0, 44, 29), hazard_level=0.0)},
                              buildings={bid: BuildingState(id=bid, kind="shop", position=at, functional=True, inventory=InventoryComponent(gold=100)) for bid, at in shops},
                              next_entity_id=len(entities) + 1, next_node_id=1000, terrain={(x, y): "plain" for x in range(45) for y in range(30)})


def _row(state: AuthoritativeState) -> Row:
    body = state.entities[1]
    strategic = body.strategic
    project = strategic.projects.get(strategic.current_project_id) if strategic.current_project_id else None
    target = next((o.target for o in project.objectives if o.id == project.active_objective_id), None) if project else None
    known = body.cognition.memory.spatial.known_places
    return {"tick": state.tick, "pos": body.navigation.position, "goods": sum(s.quantity for s in body.inventory.items if s.item_id == GOODS), "target": target,
            "ends": tuple(p.ended_by for p in strategic.projects.values() if p.ended_by is not None),
            "failures": max((p.failure_count for p in strategic.projects.values()), default=0),
            "giveups": max((r.project_giveups for r in body.cognition.memory.navigation.records), default=0),
            "filed": len(body.cognition.memory.navigation.records),
            "refused": {(place_id, r.purpose) for place_id, place in known.items() for r in place.refusals}}


def _run(state: AuthoritativeState, ticks: int = TICKS) -> tuple[AuthoritativeState, Trace]:
    run = run_scenario(state, ticks=ticks, observe=_row, trace=_row, seed=1)
    return run.final_state, run.trace


def _sale(trace: Trace) -> Row | None:
    return next((trace[i] for i in range(1, len(trace)) if trace[i]["goods"] < trace[i - 1]["goods"]), None)


def _tiles(row: Row, at: tuple[float, float]) -> float:
    return abs(row["pos"][0] - at[0]) + abs(row["pos"][1] - at[1])


def _left(trace: Trace) -> int | None:
    return next((i for i, row in enumerate(trace) if ProjectEnd.CROWDED_OUT in row["ends"]), None)


@kinds
def test_a_body_leaves_a_crowded_shop_for_a_near_one_and_sells_there(species: str) -> None:
    _, trace = _run(_world(species, NEAR_AT))

    left = _left(trace)
    assert left is not None, f"it never left the crowded shop: {trace[-1]}"
    assert (f"building:{SHOP_ID}", RefusalPurpose.SELL) in trace[left]["refused"]
    assert not any(row["target"] == str(SHOP_ID) for row in trace[left:]), "it did not go back to the first shop"
    sale = _sale(trace)
    assert sale is not None and _tiles(sale, NEAR_AT) <= 1.5, f"it never sold at the other shop: {trace[-1]}"
    assert max(row["failures"] for row in trace) == 0 and max(row["giveups"] for row in trace) == 0, "waiting and leaving are no failure"


@kinds
def test_with_the_other_shop_far_off_it_waits_and_is_served(species: str) -> None:
    state, before = _run(_world(species, FAR_AT), BREAKS_UP)
    assert any(row["filed"] for row in before), "it did give up on the way in, so the question was put"
    _, after = _run(replace(state, entities={1: state.entities[1]}), TICKS - BREAKS_UP)
    trace = (*before, *after)

    assert _left(trace) is None, f"it left: {trace[_left(trace) or 0]}"
    sale = _sale(trace)
    assert sale is not None and _tiles(sale, SHOP_AT) <= 1.5, f"it never sold at the first shop: {trace[-1]}"


@kinds
def test_with_no_other_shop_known_it_waits_for_as_long_as_the_crowd_stands(species: str) -> None:
    _, trace = _run(_world(species, None))

    assert any(row["filed"] for row in trace), "it did give up on the way in"
    assert _left(trace) is None and not any(row["refused"] for row in trace), f"{trace[-1]}"
    assert _sale(trace) is None and trace[-1]["target"] == str(SHOP_ID) and _tiles(trace[-1], SHOP_AT) <= 3, f"it did not stay by the shop: {trace[-1]}"


@kinds
def test_with_both_shops_crowded_it_tries_each_once_and_then_stays(species: str) -> None:
    _, trace = _run(_world(species, NEAR_AT, both_crowded=True), 600)

    targets = [row["target"] for row in trace if row["target"] in (str(SHOP_ID), str(OTHER_ID))]
    visits = [t for i, t in enumerate(targets) if i == 0 or t != targets[i - 1]]
    assert visits == [str(SHOP_ID), str(OTHER_ID)], f"it walked to and fro: {visits}"
    assert _sale(trace) is None and _tiles(trace[-1], NEAR_AT) <= 3, f"it did not stay by the second shop: {trace[-1]}"
