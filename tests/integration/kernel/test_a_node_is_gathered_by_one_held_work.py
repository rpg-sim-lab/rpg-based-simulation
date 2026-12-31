"""Real kernel, default flags, both executor routes: a node is gathered by one action.

A request starts the record; it lasts the node's ticks while the body stands within the act's reach and the node has a charge, costs no readiness, and nothing else advances a node
(TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING; its stop reasons are proven one by one in tests/unit/engine/test_body_actions.py)."""
from dataclasses import replace

import pytest

from src.core.models.world_records import CorpseState, GroundItemState
from src.core.state import InteractionComponent, InventoryComponent, ItemStack
from src.core.updates import StateUpdate
from src.engine.pipeline_phases.body_actions import BodyActionPhase
from tests.helpers import act_proposal_scenes as S

NODE_ID = 10000
REQUIRED = 15
BAR = 40.0


def _scene(*, distance=0, charges=5, held=True, bodies=1, items=None, payload=None):
    """``bodies`` townspeople, ``distance`` tiles from node 10000 (15 ticks of work at strength 5 and below)."""
    world = S.world()
    node = replace(world.resource_nodes[NODE_ID], required_ticks=REQUIRED, remaining_charges=charges, max_charges=max(charges, 1))
    pos = (float(node.position[0]) + distance, float(node.position[1]))
    one = next(iter(S.staged(world, {}, pos).entities.values()))
    one = replace(one, combat=replace(one.combat, readiness=BAR), attributes=replace(one.attributes, strength=5))
    if items is not None:
        one = replace(one, inventory=InventoryComponent(max_slots=len(items), items=items))
    task = payload if payload is not None else ({"action": "INTERACT", "target_id": NODE_ID} if held else None)
    if task is not None:
        one = S.with_task(one, task)
    crowd = {one.id + 1000 * i: replace(one, id=one.id + 1000 * i) for i in range(bodies)}
    return replace(world, entities=crowd, resource_nodes={NODE_ID: node}, ground_items={}, corpses={}), one.id


def _run(state, route, ticks):
    """Per tick: {body id: (at work, readiness, items gathered)}; also the last kernel state."""
    rows = []
    start = {i: sum(s.quantity for s in e.inventory.items) for i, e in state.entities.items()}
    for _ in range(ticks):
        state = S.tick(state, route)._state
        rows.append({i: (e.action is not None, e.combat.readiness, sum(s.quantity for s in e.inventory.items) - start[i])
                     for i, e in state.entities.items()})
    return rows, state


def _first_item_tick(rows, body, count=1):
    return next((n for n, row in enumerate(rows, 1) if row[body][2] >= count), None)


@pytest.mark.parametrize("route", S.ROUTES)
def test_one_request_and_fifteen_ticks_give_the_item_and_no_readiness_is_paid(route):
    state, body = _scene()

    rows, _ = _run(state, route, REQUIRED)

    assert [row[body][0] for row in rows] == [True] * (REQUIRED - 1) + [False]
    assert _first_item_tick(rows, body) == REQUIRED
    assert {row[body][1] for row in rows} == {BAR}


@pytest.mark.parametrize("route", S.ROUTES)
def test_the_next_item_needs_a_new_request(route):
    """The scene gives the first request by hand to a body with no plan, which steps off the door tile before it has one. From the second item on its own plan asks."""
    state, body = _scene(charges=3)

    rows, _ = _run(state, route, 80)

    first, second, third = (_first_item_tick(rows, body, n) for n in (1, 2, 3))
    assert first == REQUIRED
    assert second - first >= REQUIRED
    assert REQUIRED <= third - second <= REQUIRED + 10, (first, second, third)


@pytest.mark.parametrize("route", S.ROUTES)
def test_standing_on_the_node_without_choosing_the_work_gathers_nothing(route):
    state, body = _scene(held=False)
    one = state.entities[body]
    state = replace(state, entities={body: replace(one, navigation=replace(one.navigation, target=state.resource_nodes[NODE_ID].position),
                                                    task=replace(one.task, work_kind="ENTITY_ACT", payload={"action": "HOLD"}))})

    rows, _ = _run(state, route, 5)

    assert [row[body][0] for row in rows] == [False] * 5


@pytest.mark.parametrize("distance", [2, 6])
@pytest.mark.parametrize("route", S.ROUTES)
def test_work_out_of_reach_is_not_started(route, distance):
    state, body = _scene(distance=distance)

    rows, after = _run(state, route, 3)

    assert [row[body][0] for row in rows] == [False] * 3
    assert after.entities[body].task.payload.get("action") != "INTERACT"


@pytest.mark.parametrize("route", S.ROUTES)
def test_control_one_tile_away_is_within_reach(route):
    state, body = _scene(distance=1)

    rows, _ = _run(state, route, 3)

    assert [row[body][0] for row in rows] == [True] * 3


@pytest.mark.parametrize("route", S.ROUTES)
def test_a_full_bag_starts_nothing(route):
    state, body = _scene(items=[ItemStack("iron_sword", 1)])

    rows, _ = _run(state, route, 3)

    assert [row[body][0] for row in rows] == [False] * 3


@pytest.mark.parametrize("route", S.ROUTES)
def test_two_bodies_each_work_and_the_last_charge_goes_to_one(route):
    state, body = _scene(charges=1, bodies=2)

    rows, _ = _run(state, route, REQUIRED)

    assert [rows[5][i][0] for i in rows[5]] == [True, True]
    assert sorted(rows[-1][i][2] for i in rows[-1]) == [0, 1]
    assert [rows[-1][i][0] for i in rows[-1]] == [False, False]


def test_an_untouched_body_gets_no_update():
    state, _ = _scene(held=False)

    assert BodyActionPhase.run(state, StateUpdate()).entity_updates == {}


def _on_a_thing(*, lying, kind="human", asks=True, bodies=1):
    """``bodies`` of ``kind`` whose walk target is their own tile, where a ground item or a corpse lies; with ``asks``, each requests it."""
    state, body = _scene(held=False)
    one = state.entities[body]
    pos = one.navigation.position
    one = replace(one, kind=kind, navigation=replace(one.navigation, target=pos))
    one = S.with_task(one, {"action": "INTERACT", "target_id": 77001} if asks else {"action": "HOLD"})
    items = {77001: GroundItemState(id=77001, item_id="iron_ore", quantity=1, position=pos)} if lying == "item" else {}
    corpses = {77001: CorpseState(id=77001, original_entity_id=5, position=pos, items=[ItemStack("iron_ore", 1)], decay_tick=1000)} if lying == "corpse" else {}
    crowd = {body + 1000 * i: replace(one, id=body + 1000 * i) for i in range(bodies)}
    return replace(state, entities=crowd, ground_items=items, corpses=corpses, resource_nodes={}), body


@pytest.mark.parametrize("kind", ["human", "wolf"])
@pytest.mark.parametrize("route", S.ROUTES)
def test_a_body_that_asks_takes_from_a_corpse_after_ten_ticks(route, kind):
    state, body = _on_a_thing(lying="corpse", kind=kind)

    rows, _ = _run(state, route, 10)

    assert [row[body][0] for row in rows] == [True] * 9 + [False]
    assert _first_item_tick(rows, body) == 10


@pytest.mark.parametrize("lying", ["item", "corpse"])
@pytest.mark.parametrize("route", S.ROUTES)
def test_control_a_body_that_only_stands_on_a_thing_takes_nothing(route, lying):
    state, body = _on_a_thing(lying=lying, asks=False)

    rows, _ = _run(state, route, 3)

    assert [(row[body][0], row[body][2]) for row in rows] == [(False, 0)] * 3


@pytest.mark.parametrize("route", S.ROUTES)
def test_two_bodies_at_one_corpse_never_get_more_than_it_holds(route):
    state, body = _on_a_thing(lying="corpse", bodies=2)

    rows, _ = _run(state, route, 10)

    assert sorted(rows[-1][i][2] for i in rows[-1]) == [0, 1]


def test_a_shift_record_on_a_building_that_shares_the_node_id_is_left_alone():
    state, body = _scene(held=False)
    one = replace(state.entities[body], interaction=InteractionComponent(target_node_id=NODE_ID, progress=9, kind="work"))
    state = replace(state, entities={body: one})

    assert BodyActionPhase.run(state, StateUpdate()).entity_updates == {}
