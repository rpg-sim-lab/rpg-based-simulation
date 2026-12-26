"""Real kernel, default flags, both executor routes: a node is gathered by one held work.

One act starts it and pays its readiness once; then one point a tick while the body holds it, stands within the act's reach and
the node has a charge. Nothing else advances a node, and a gathering that ends is left at zero."""
from dataclasses import replace

import pytest

from src.core.models.world_records import CorpseState, GroundItemState
from src.core.state import InteractionComponent, InventoryComponent, ItemStack
from src.core.updates import CombatUpdate, EntityUpdate, InteractionUpdate, StateUpdate
from src.engine.interaction import InteractionSystem
from src.engine.pipeline_phases.interactions import InteractionPhase
from tests.helpers import act_proposal_scenes as S

NODE_ID = 10000
REQUIRED = 15


def _scene(*, distance=0, charges=5, held=True, bodies=1, items=None, progress=None, payload=None):
    """``bodies`` townspeople with full readiness, ``distance`` tiles from node 10000 (15 ticks of work)."""
    world = S.world()
    node = replace(world.resource_nodes[NODE_ID], required_ticks=REQUIRED, remaining_charges=charges, max_charges=max(charges, 1))
    pos = (float(node.position[0]) + distance, float(node.position[1]))
    one = next(iter(S.staged(world, {}, pos).entities.values()))
    one = replace(one, combat=replace(one.combat, readiness=100.0))
    if items is not None:
        one = replace(one, inventory=InventoryComponent(max_slots=len(items), items=items))
    if progress is not None:
        one = replace(one, interaction=InteractionComponent(target_node_id=NODE_ID, progress=progress, kind="harvest"))
    task = payload if payload is not None else ({"action": "INTERACT", "target_id": NODE_ID} if held else None)
    if task is not None:
        one = S.with_task(one, task)
    crowd = {one.id + 1000 * i: replace(one, id=one.id + 1000 * i) for i in range(bodies)}
    return replace(world, entities=crowd, resource_nodes={NODE_ID: node}, ground_items={}, corpses={}), one.id


def _run(state, route, ticks):
    """Per tick: {body id: (progress, readiness, items gathered)}; also the last kernel state."""
    rows = []
    start = {i: sum(s.quantity for s in e.inventory.items) for i, e in state.entities.items()}
    for _ in range(ticks):
        state = S.tick(state, route)._state
        rows.append({i: (e.interaction.progress, e.combat.readiness, sum(s.quantity for s in e.inventory.items) - start[i])
                     for i, e in state.entities.items()})
    return rows, state


def _first_item_tick(rows, body, count=1):
    return next((n for n, row in enumerate(rows, 1) if row[body][2] >= count), None)


@pytest.mark.parametrize("route", S.ROUTES)
def test_one_act_and_fifteen_ticks_give_the_item_and_readiness_is_paid_once(route):
    state, body = _scene()

    rows, _ = _run(state, route, REQUIRED + 2)

    assert [row[body][0] for row in rows[:REQUIRED - 1]] == list(range(1, REQUIRED))  # one point a tick from the act's tick
    assert _first_item_tick(rows, body) == REQUIRED
    spent = [rows[n][body][1] < rows[n - 1][body][1] for n in range(1, REQUIRED - 1)]
    assert not any(spent), "readiness was paid again during the work"


@pytest.mark.parametrize("route", S.ROUTES)
def test_the_next_item_needs_a_new_act(route):
    state, body = _scene(charges=3)

    rows, _ = _run(state, route, 60)

    first, second = _first_item_tick(rows, body), _first_item_tick(rows, body, 2)
    assert first == REQUIRED
    assert REQUIRED <= second - first <= REQUIRED + 10, (first, second)


@pytest.mark.parametrize("route", S.ROUTES)
def test_standing_on_the_node_without_choosing_the_work_gathers_nothing(route):
    state, body = _scene(held=False)
    one = state.entities[body]
    state = replace(state, entities={body: replace(one, navigation=replace(one.navigation, target=state.resource_nodes[NODE_ID].position),
                                                    task=replace(one.task, work_kind="ENTITY_ACT", payload={"action": "HOLD"}))})

    rows, _ = _run(state, route, 5)

    assert [row[body][0] for row in rows] == [0] * 5


@pytest.mark.parametrize("distance", [2, 6])
@pytest.mark.parametrize("route", S.ROUTES)
def test_work_out_of_reach_is_not_started_and_costs_nothing(route, distance):
    state, body = _scene(distance=distance)

    rows, after = _run(state, route, 3)

    assert [row[body][0] for row in rows] == [0, 0, 0]
    assert rows[0][body][1] >= 100.0
    assert after.entities[body].task.payload.get("action") != "INTERACT"


@pytest.mark.parametrize("route", S.ROUTES)
def test_control_one_tile_away_is_within_reach(route):
    state, body = _scene(distance=1)

    rows, _ = _run(state, route, 3)

    assert [row[body][0] for row in rows] == [1, 2, 3]


@pytest.mark.parametrize("route", S.ROUTES)
def test_a_full_bag_starts_nothing_and_pays_nothing(route):
    full = [ItemStack("iron_sword", 1)]
    state, body = _scene(items=full)

    rows, _ = _run(state, route, 3)

    assert [row[body][0] for row in rows] == [0, 0, 0]
    assert rows[0][body][1] >= 100.0


@pytest.mark.parametrize("payload", [{"action": "HOLD"}, {"action": "ATTACK", "target_id": 424242}])
@pytest.mark.parametrize("route", S.ROUTES)
def test_work_that_is_no_longer_held_is_left_at_zero(route, payload):
    state, body = _scene(progress=7, payload=payload)

    rows, _ = _run(state, route, 1)

    assert rows[0][body][0] == 0


@pytest.mark.parametrize("route", S.ROUTES)
def test_two_bodies_each_make_their_own_progress_and_the_last_charge_goes_to_one(route):
    state, body = _scene(charges=1, bodies=2)

    rows, _ = _run(state, route, REQUIRED + 2)

    assert [rows[5][i][0] for i in rows[5]] == [6, 6]
    assert sorted(rows[-1][i][2] for i in rows[-1]) == [0, 1]
    assert [rows[-1][i][0] for i in rows[-1]] == [0, 0]


def _held(progress, **entity_update):
    """One unit tick of the two interaction passes on a body holding started work; returns its progress update."""
    state, body = _scene(progress=progress)
    update = StateUpdate(entity_updates={body: EntityUpdate(entity_id=body, **entity_update)} if entity_update else {})
    refined = InteractionSystem.enforce(state, InteractionPhase.advance_held_gathering(state, update))
    return refined.entity_updates[body].interaction


def test_a_hit_by_the_standing_line_ends_the_work_and_a_small_one_does_not():
    assert _held(7, combat=CombatUpdate(damage_taken=10)).reset
    assert _held(7, combat=CombatUpdate(damage_taken=1)) == InteractionUpdate(target_node_id=NODE_ID, progress_delta=1)


def test_a_stunned_body_loses_the_work():
    state, body = _scene(progress=7)
    state = replace(state, entities={body: S.stunned(state.entities[body])})

    refined = InteractionPhase.advance_held_gathering(state, StateUpdate())

    assert refined.entity_updates[body].interaction.reset


def test_an_untouched_body_gets_no_update():
    state, _ = _scene(held=False)

    assert InteractionPhase.advance_held_gathering(state, StateUpdate()).entity_updates == {}


def _walker(*, lying, on_node=False, held=False):
    """A body whose walk target is its own tile, where a ground item or a corpse lies (and, with ``on_node``, the node)."""
    state, body = _scene(held=held)
    one = state.entities[body]
    pos = one.navigation.position
    one = replace(one, navigation=replace(one.navigation, target=pos))
    items = {77001: GroundItemState(id=77001, item_id="iron_ore", quantity=1, position=pos)} if lying == "item" else {}
    corpses = {77001: CorpseState(id=77001, original_entity_id=5, position=pos, items=[ItemStack("iron_ore", 1)], decay_tick=1000)} if lying == "corpse" else {}
    nodes = state.resource_nodes if on_node or held else {}
    return replace(state, entities={body: one}, ground_items=items, corpses=corpses, resource_nodes=nodes), body


def _walk_target_update(state, body):
    """What the walk-target path stages for the body."""
    update = InteractionPhase.route_interaction_intent(state, StateUpdate(force_full_scan=True)).entity_updates.get(body)
    return None if update is None or update.interaction is None else (update.interaction.target_node_id, update.interaction.progress_delta)


@pytest.mark.parametrize("lying", ["item", "corpse"])
def test_an_item_or_a_corpse_is_still_taken_by_the_walk_target(lying):
    state, body = _walker(lying=lying)

    assert _walk_target_update(state, body) == (77001, 1)


@pytest.mark.parametrize("lying", ["item", "corpse"])
def test_nothing_lying_on_a_node_is_started_by_the_walk_target(lying):
    state, body = _walker(lying=lying, on_node=True)

    assert _walk_target_update(state, body) is None


@pytest.mark.parametrize("lying", ["item", "corpse"])
def test_a_body_working_its_node_starts_nothing_else_on_its_tile(lying):
    state, body = _walker(lying=lying, held=True)

    assert _walk_target_update(state, body) is None


def test_a_shift_record_on_a_building_that_shares_the_node_id_is_left_alone():
    state, body = _scene(held=False)
    one = replace(state.entities[body], interaction=InteractionComponent(target_node_id=NODE_ID, progress=9, kind="work"))
    state = replace(state, entities={body: one})

    assert InteractionPhase.advance_held_gathering(state, StateUpdate()).entity_updates == {}
