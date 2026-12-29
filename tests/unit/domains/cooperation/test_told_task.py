"""What an offer tells, who is a candidate for it, and the helper taking the task on in the tick it accepts."""
from __future__ import annotations

from dataclasses import replace
from typing import Dict, List, Optional, Sequence, Tuple

import pytest

from src.core.builder import V2EntityBuilder
from src.core.models.social import CreatureCard
from src.core.state import AuthoritativeState, EntityState
from src.core.strategic import (
    CONGESTION_BLOCKER_ID,
    REST_HERE_TARGET_ID,
    AgreedTask,
    ContractKind,
    ContractState,
    ContractStatus,
    ContractTask,
    ObjectiveKind,
    ObjectiveState,
    ProjectKind,
    ProjectState,
)
from src.core.updates import EntityUpdate, StateUpdate
from src.domains.cooperation.evaluators import HelpNeed, PartnerFitReport
from src.domains.cooperation.phase import CooperationPhase
from src.domains.cooperation.postures import CooperationPosture
from src.domains.cooperation.providers import (
    PartnerCandidate,
    PartnerCandidateProvider,
)
from src.domains.cooperation.services import (
    CooperationDecisionResult,
    CooperationDecisionService,
    CooperationIntentBridge,
)
from src.engine.agreed_task_phase import asking_view
from tests.helpers.entities import with_social

MIDDAY = 1200
ASKER, HELPER = 1, 2
PLACE = (20.0, 0.0)
TASK = ContractTask(ObjectiveKind.REACH_LOCATION.value, "errand", PLACE)
NEED = HelpNeed("combat_support_needed", 0.8, "Risky target")


def _body(entity_id: int, x: float = 0.0) -> EntityState:
    return V2EntityBuilder(entity_id).kind("HERO").location(float(x), 0.0).lifecycle(active=True).build()


def _holding(body: EntityState, contracts: Sequence[ContractState]) -> EntityState:
    return replace(body, strategic=replace(body.strategic, contracts={c.id: c for c in contracts}))


def _asker(*, target: str = "errand", position: Optional[Tuple[float, float]] = PLACE, contracts: Sequence[ContractState] = (),
           group_id: Optional[int] = None) -> EntityState:
    objective = ObjectiveState(id="o", kind=ObjectiveKind.REACH_LOCATION, target=target, target_position=position)
    project = ProjectState(id="p", kind=ProjectKind.COMBAT, objectives=[objective], active_objective_id="o")
    body = _holding(_body(ASKER), contracts)
    body = replace(body, strategic=replace(body.strategic, projects={"p": project}, current_project_id="p"))
    return replace(body, identity=replace(body.identity, group_id=group_id))


def _record(source: int = ASKER, target: int = HELPER, status: ContractStatus = ContractStatus.OFFERED,
            task: Optional[ContractTask] = TASK, expiry: int = 100) -> ContractState:
    return ContractState(id=f"cnt_recruit_{source}_{target}_0", kind=ContractKind.RECRUITMENT, source_id=source, target_id=target,
                         terms={"duration": 100}, status=status, expiry_tick=expiry, task=task)


def _asleep(body: EntityState) -> EntityState:
    return replace(body, task=replace(body.task, work_kind="ENTITY_ACT", payload={"action": "SLEEP"}))


def _state(*bodies: EntityState, tick: int = 10) -> AuthoritativeState:
    return AuthoritativeState(entities={b.id: b for b in bodies}, tick=tick, seed=123, world_time=MIDDAY)


def _decide(asker: EntityState, needs: Tuple[HelpNeed, ...] = (NEED,)) -> CooperationDecisionResult:
    candidate = PartnerCandidate(entity_id=HELPER, trust_score=0.8, role_fit_score=0.8, availability_score=0.9)
    fit = PartnerFitReport(candidate_id=HELPER, fit_score=0.8, trust_score=0.8, capability_match=0.8, objective_alignment=0.5, risk=0.1, reasons=())
    return CooperationDecisionService.select_for_own_needs(asker, needs, (candidate,), (fit,), asking_view(_state(asker, _body(HELPER))))


def test_the_offer_carries_the_place_that_was_decided() -> None:
    """The contract's task is the decision's task, not a second computation."""
    asker = _asker()
    decision = _decide(asker)
    offer = CooperationIntentBridge.map_decision(asker, decision, _state(asker, _body(HELPER))).strategic.contracts_add_or_update[0]
    assert decision.selected_posture == CooperationPosture.REQUEST_HELP
    assert decision.task == offer.task == TASK


def test_the_need_gives_the_place_when_the_objective_has_none() -> None:
    """The guide need's own place stands in for a placeless objective."""
    need = replace(NEED, place=(4.0, 4.0))
    assert _decide(_asker(position=None), needs=(need,)).task.place == (4.0, 4.0)


@pytest.mark.parametrize("asker", [
    _asker(position=None),
    _asker(target=REST_HERE_TARGET_ID),
    _asker(target=CONGESTION_BLOCKER_ID),
    _asker(target="agreed:cnt_recruit_9_1_0"),
    _asker(group_id=9),
])
def test_no_place_to_tell_means_no_offer(asker: EntityState) -> None:
    """No place, a rest, a crowd, a task agreed for another, or a band: nobody is asked."""
    decision = _decide(asker)
    assert (decision.selected_partner_id, decision.task) == (None, None)
    assert decision.trace["reason"] == "No place to tell of."


def _candidate_ids(asker: EntityState, helper: EntityState) -> List[int]:
    return [c.entity_id for c in PartnerCandidateProvider.get_candidates(asker, asking_view(_state(asker, helper)), (NEED,))]


@pytest.mark.parametrize("asker, helper, ids", [
    (_asker(), _body(HELPER), [HELPER]),
    (_asker(contracts=[_record()]), _body(HELPER), []),
    (_asker(), _holding(_body(HELPER), [_record(source=HELPER, target=ASKER, status=ContractStatus.ACTIVE)]), []),
    (_asker(contracts=[_record(expiry=5)]), _body(HELPER), [HELPER]),
    (_asker(), _asleep(_body(HELPER)), []),
    (_asleep(_asker()), _body(HELPER), []),
])
def test_the_candidates_are_bodies_with_no_open_record_that_can_be_told(asker: EntityState, helper: EntityState, ids: List[int]) -> None:
    """An open record in either direction, or a sleeper on either side, leaves the body out."""
    assert _candidate_ids(asker, helper) == ids


def test_a_trusted_body_out_of_sight_is_no_candidate() -> None:
    """Trust reaches past the radius but not past sight."""
    asker = with_social(_asker(), cards=[CreatureCard(subject_id=HELPER, trust=0.9)])
    assert _candidate_ids(asker, _body(HELPER, x=500)) == []


def test_an_agreed_task_counts_in_availability() -> None:
    """A body helping somebody is less available."""
    free = _body(HELPER)
    busy = replace(free, strategic=replace(free.strategic, agreed_tasks={"c": AgreedTask("c", 9, TASK, 1, 100)}))
    free_score, busy_score = (
        PartnerCandidateProvider.get_candidates(_asker(), asking_view(_state(_asker(), helper)), (NEED,))[0].availability_score
        for helper in (free, busy))
    assert busy_score < free_score


def _accept(helper: EntityState, record: ContractState) -> Dict[int, EntityUpdate]:
    state = _state(_asker(contracts=[record]), helper)
    return CooperationPhase.execute(state, StateUpdate(), asking_view(state)).entity_updates


def _taken_on(updates: Dict[int, EntityUpdate]) -> Dict[str, AgreedTask]:
    helper_up = updates.get(HELPER)
    return {} if helper_up is None or helper_up.strategic is None else helper_up.strategic.agreed_tasks_add


def test_the_promotion_and_the_helpers_entry_come_in_one_tick() -> None:
    """The entry is held until the promoted agreement's own expiry."""
    updates = _accept(_body(HELPER), _record())
    (promoted,) = updates[ASKER].strategic.contracts_add_or_update
    assert (promoted.status, promoted.expiry_tick) == (ContractStatus.ACTIVE, 110)
    assert _taken_on(updates) == {promoted.id: AgreedTask(promoted.id, ASKER, TASK, 10, 110)}


@pytest.mark.parametrize("task", [None, replace(TASK, place=None)])
def test_a_record_with_no_told_place_is_promoted_and_takes_on_nothing(task: Optional[ContractTask]) -> None:
    """An older save's offer still becomes an agreement."""
    updates = _accept(_body(HELPER), _record(task=task))
    assert updates[ASKER].strategic.contracts_add_or_update[0].status == ContractStatus.ACTIVE
    assert _taken_on(updates) == {}


@pytest.mark.parametrize("helper", [_asleep(_body(HELPER)), _body(HELPER, x=500)])
def test_a_body_that_cannot_be_told_leaves_the_offer_open(helper: EntityState) -> None:
    """Nothing is promoted and nothing is taken on."""
    updates = _accept(helper, _record())
    asker_up = updates.get(ASKER)
    assert asker_up is None or asker_up.strategic is None or not asker_up.strategic.contracts_add_or_update
    assert _taken_on(updates) == {}
