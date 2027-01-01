"""TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE: "can this building pay a shift" reads the holding treasury (``state.global_resources``) when the
building has open maintenance, a holder and a purse below the wage. In a worker the state is a ``WorkerPacket``, which did not carry the treasuries, so the read
stopped the run (``PacketFieldMissingError``). The packet carries the state's own values, and the door answers the same under both executors."""
from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest

from src.ai.goals.opening_steps import opening_steps
from src.core.state import (
    AuthoritativeState,
    BuildingState,
    InventoryComponent,
    RegionState,
)
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.core.treasury import treasury_key
from src.core.work import WorkClass, WorkItem
from src.engine.executor import ConcurrentExecutionAdapter, LocalSequentialExecutor
from src.engine.work_shift import shift_payable
from src.engine.worker_manager import WorkerManager
from src.platform.rng import DeterministicRNG
from tests.unit.engine.test_earn_shift import (  # noqa: F401  (_consumers: the module's autouse content fixture)
    _consumers,
    _knows_work,
    _state,
    _worker,
)
from tests.unit.kernel.test_executor_context_parity import _packet
from tests.unit.kernel.test_executor_parity import make_profile

HALL_ID = 10
HOLDER = 2  # the town council: the body's own side, so the hall serves it
HELD = RegionState(id="field", name="Field", bounds=(0, 0, 60, 60), owner_faction_id=HOLDER)


def _world(treasury: float = 100.0) -> AuthoritativeState:
    """A hungry body without coin beside a hall that still needs maintenance, has an empty purse and stands on held ground."""
    hall = BuildingState(id=HALL_ID, kind="blacksmith", position=(11.0, 10.0), functional=True, maintenance_shifts_needed=2, inventory=InventoryComponent(gold=0))
    objective = ObjectiveState(id="hunger_1", kind=ObjectiveKind.REACH_LOCATION, target=str(HALL_ID), target_position=(11.0, 10.0), status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="proj_hunger_1", kind=GoalKind.HUNGER, status=ProjectStatus.ACTIVE, score=100.0, objectives=[objective], active_objective_id=objective.id)
    body = _worker(hunger=60.0, gold=0, pos=(10.0, 10.0))
    body = replace(body, strategic=replace(body.strategic, projects={project.id: project}, current_project_id=project.id, current_objective_id=objective.id))
    state = replace(_state(body, hall), regions={HELD.id: HELD}, global_resources={treasury_key(HOLDER): treasury})
    return replace(state, entities={body.id: _knows_work(body, state)})


def _brain(executor: Any, state: AuthoritativeState) -> list:
    item = WorkItem(work_id=f"{state.tick}:1", owner_id=1, work_kind="ENTITY_BRAIN", work_class=WorkClass.CRITICAL, payload={}, priority=1)
    results = executor.execute([item], state.readonly_view(), DeterministicRNG(state.seed), make_profile())
    return [(r.entity_id, None if r.update.task is None else r.update.task.payload_set, None if r.update.strategic is None else r.update.strategic.current_project_id_set) for r in results]


@pytest.mark.parametrize("treasury,pays", [(100.0, True), (0.0, False)])
def test_the_wage_question_answers_the_same_on_the_packet_and_on_the_state(treasury: float, pays: bool) -> None:
    """A treasury that holds the wage pays it and an empty one does not, on both."""
    state = _world(treasury)
    packet = _packet(state)
    assert shift_payable(state, state.buildings[HALL_ID]) is pays
    assert shift_payable(packet, packet.buildings[HALL_ID]) is pays


def test_the_arrival_gives_the_same_act_under_both_executors() -> None:
    """The real case: the brain arrives at the hall and asks for the shift, sequentially and in a worker."""
    local = _brain(LocalSequentialExecutor(), _world())
    workers = WorkerManager(max_workers=1)
    try:
        concurrent = _brain(ConcurrentExecutionAdapter(workers), _world())
    finally:
        workers.shutdown()
    assert local == concurrent
    assert local == [(1, {"action": "WORK", "target_id": HALL_ID}, None)]


def test_the_packet_holds_the_treasuries_of_the_state_and_cannot_be_written_to() -> None:
    """No copy per packet, and no write through it."""
    state = _world()
    packet = _packet(state)
    assert packet.global_resources is state.readonly_view().global_resources
    with pytest.raises(TypeError):
        packet.global_resources[treasury_key(HOLDER)] = 0.0


def test_the_choice_of_a_place_does_not_change_with_a_distant_treasury() -> None:
    """A treasury is read only at the door: the search's and the earn step's choice see the sign, never the purse or the treasury behind it."""
    rich, poor = _world(100.0), _world(0.0)
    assert opening_steps(rich.entities[1], rich) == opening_steps(poor.entities[1], poor)
