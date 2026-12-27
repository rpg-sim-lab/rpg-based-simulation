"""TCK-20261119-A-WORKER-BRAIN-THAT-WEIGHS-PAID-WORK-READS-THE-WORLD-INDEX-A-PACKET-DOES-NOT-CARRY: ``work_shift.shift_takeable`` is read from a tactical ENTITY_BRAIN worker
(``building_arrival._hunger_arrival``), where the state is a ``WorkerPacket``. It must find the inn the wage is spent at without the ``world_indexes`` a packet does not carry
(an undeclared state read stops the run: docs/engine/contracts/bounded_concurrency_contract.md section 4), and give the same answer it gives on the state."""
from dataclasses import replace

from src.core.state import BuildingState
from src.engine.work_shift import meal_position_after, shift_takeable
from tests.unit.kernel.test_executor_context_parity import _packet, _state


def _inn(bid, pos):
    return BuildingState(id=bid, kind="inn", position=pos, functional=True)


def _world(inns, known=False):
    state = _state()
    state = replace(state, buildings={b.id: b for b in inns})
    if known:
        # 2026-12-07, owner yes #1045 7488689032 (S2a ask #4, (a)): the subject (entity 1, a human) knows the scene's inns as "seen earlier": the scene's region is a FOREST, so S1 would not seed it as starting knowledge and the inns are
        # 5 to 30 tiles from it; the records are built by S1's own constructor (`_building_place`, building_sign); the packet carries the subject's own known places (designer Q10). Nothing else changes.
        from src.content.perception_settings import perception_settings
        from src.engine.known_places import _building_place, with_known_places
        subject = with_known_places(state.entities[1], [_building_place(state, b,int(state.tick), perception_settings()) for b in state.buildings.values() if b.kind == "inn"], 8)
        state = replace(state, entities={**state.entities, 1: subject})
    return state


def test_shift_takeable_on_a_real_worker_packet_does_not_read_the_world_index():
    """The regression: before the fix this raised PacketFieldMissingError (executor-side read of AuthoritativeState.world_indexes)."""
    state = _world([_inn(1, (20.0, 10.0))])
    packet = _packet(state)
    entity = packet.subject
    assert shift_takeable(entity, packet, (15.0, 10.0)) == shift_takeable(state.entities[1], state, (15.0, 10.0))


def test_meal_position_after_is_the_same_on_the_packet_and_on_the_state():
    state = _world([_inn(1, (40.0, 10.0)), _inn(2, (20.0, 10.0)), _inn(3, (30.0, 30.0))], known=True)
    packet = _packet(state)
    assert meal_position_after(packet, (18.0, 10.0), packet.subject) == meal_position_after(state, (18.0, 10.0), state.entities[1]) == (20.0, 10.0)


def test_two_equidistant_inns_resolve_to_the_first_in_state_order_on_both():
    """Manhattan tie: the first strictly smaller wins, in ``state.buildings`` order (the order the world index is built in), on the state and on the frozen packet copy."""
    state = _world([_inn(7, (10.0, 20.0)), _inn(3, (20.0, 10.0))], known=True)
    packet = _packet(state)
    assert meal_position_after(state, (15.0, 15.0), state.entities[1]) == meal_position_after(packet, (15.0, 15.0), packet.subject) == (10.0, 20.0)


def test_no_inn_gives_none_on_both():
    state = _world([BuildingState(id=1, kind="shop", position=(20.0, 10.0), functional=True)])
    packet = _packet(state)
    assert meal_position_after(state, (15.0, 10.0), state.entities[1]) is None and meal_position_after(packet, (15.0, 10.0), packet.subject) is None


def test_the_scan_agrees_with_the_world_index_it_replaces():
    """Same answer as `SpatialQueryService.nearest_building` on the state, which stays the reader for every strategic-phase caller."""
    from src.engine.spatial_query import SpatialQueryService
    state = _world([_inn(1, (40.0, 10.0)), _inn(2, (20.0, 10.0)), _inn(3, (20.0, 30.0))], known=True)
    for pos in ((0.0, 0.0), (18.0, 10.0), (30.0, 30.0), (20.0, 20.0)):
        near = SpatialQueryService.nearest_building(state, pos, "inn")
        assert meal_position_after(state, pos, state.entities[1]) == (near.position[0], near.position[1])   # every inn on the map is known, so the index cross-check still holds
