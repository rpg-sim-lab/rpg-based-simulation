"""Real kernel, default flags, by day: of two equal helpers, a wounded body asks the one it trusts more.

The asker stands 13 tiles from two healthy helpers of its kind, with a walk of its own to a place. Its past is written before the first tick by the real trust
writer, and the control arm differs in that past only. With no past the lower id is asked. Two kinds that can ask are staged."""
from __future__ import annotations

from dataclasses import replace
from typing import Tuple

import pytest

from src.content_semantics.faction import are_entities_hostile
from src.content_semantics.relation import RelationContext
from src.core.state import AuthoritativeState, EntityState, ItemStack
from src.core.strategic import ContractKind, contract_is_live
from src.core.updates import SocialUpdate
from src.domains.cooperation.services import CooperationLearningService, CooperationOutcomeEvent
from src.engine.agreed_task_phase import can_be_told
from src.systems.social_systems.appraisal import SocialAppraisalSystem
from src.systems.social_systems.relationships import RelationshipService
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.scenario import ControlledRun, run_with_control
from tests.mechanic_scenarios.test_a_helper_walks_to_the_told_place import LAND, PLACE, _body, _errand, _with_walk

SEED = 42
ASKER, FIRST, SECOND = 1, 2, 3
ASKER_AT = (5.0, 5.0)
HELPERS_AT = {FIRST: (18.0, 5.0), SECOND: (5.0, 18.0)}
KINDS = ["HERO", "wolf"]


def _state(kind: str) -> AuthoritativeState:
    entities = {ASKER: _with_walk(_body(ASKER, kind, ASKER_AT, hp=20), _errand(PLACE))}
    for helper_id, at in HELPERS_AT.items():
        helper = _body(helper_id, kind, at)
        entities[helper_id] = replace(helper, inventory=replace(helper.inventory, items=[ItemStack("raw_meat", 3)]))
    return AuthoritativeState(entities=entities, tick=1, seed=SEED, world_time=DAY_WORLD_TIME, regions={LAND.id: LAND})


def _with_past(state: AuthoritativeState, update: SocialUpdate) -> AuthoritativeState:
    asker = state.entities[ASKER]
    asker = replace(asker, social=RelationshipService.process_update(asker.social, update))
    return replace(state, entities={**state.entities, ASKER: asker})


def _betrayed_by(other_id: int):
    def stage(state: AuthoritativeState) -> AuthoritativeState:
        update, _ = SocialAppraisalSystem.process_betrayal(state.entities[ASKER], other_id, salience=0.8, current_tick=0)
        return _with_past(state, update)

    return stage


def _rescued_by(other_id: int):
    def stage(state: AuthoritativeState) -> AuthoritativeState:
        outcome = CooperationOutcomeEvent(tick=0, partner_id=other_id, outcome_type="rescue", description="")
        gain = CooperationLearningService.learn(state.entities[ASKER], outcome, state).trust_delta
        return _with_past(state, SocialUpdate(tick_set=0, trust_delta={other_id: gain}))

    return stage


def _recruitments(asker: EntityState) -> list:
    return [c for _, c in sorted(asker.strategic.contracts.items()) if c.kind == ContractKind.RECRUITMENT]


def _asked(state: AuthoritativeState) -> Tuple[int, Tuple[int, ...]]:
    return state.tick, tuple(c.target_id for c in _recruitments(state.entities[ASKER]))


def _agreed(state: AuthoritativeState) -> bool:
    return any(contract_is_live(c, state.tick) for c in _recruitments(state.entities[ASKER]))


def _setup_holds(kind: str):
    def check(state: AuthoritativeState, _arm: str) -> bool:
        base = _state(kind)
        asker = state.entities[ASKER]
        assert replace(asker, social=base.entities[ASKER].social) == base.entities[ASKER], "the arms may differ in the asker's social only"
        for helper_id in HELPERS_AT:
            helper = state.entities[helper_id]
            assert helper == base.entities[helper_id]
            dx, dy = (abs(a - b) for a, b in zip(helper.navigation.position, asker.navigation.position))
            assert dx + dy == 13.0
            assert can_be_told(state, asker, helper)
            assert not are_entities_hostile(asker, helper, RelationContext(distance=dx + dy, combat_engaged=True))
        return True

    return check


def _runs(kind: str, stage) -> ControlledRun:
    runs = run_with_control(lambda: _state(kind), ticks=40, observe=_asked, trace=_asked, until=_agreed, stage_treatment=stage,
                            check_setup=_setup_holds(kind), seed=SEED)
    for arm in (runs.treatment, runs.control):
        assert arm.first_tick is not None, "no help was agreed"
    return runs


def _first_ask(trace: Tuple[Tuple[int, Tuple[int, ...]], ...]) -> Tuple[int, int]:
    return next((tick, targets[0]) for tick, targets in trace if targets)


def _ever_asked(trace: Tuple[Tuple[int, Tuple[int, ...]], ...]) -> set:
    return {target for _, targets in trace for target in targets}


@pytest.mark.parametrize("betrayer", [FIRST, SECOND])
@pytest.mark.parametrize("kind", KINDS)
def test_the_betrayed_body_asks_the_stranger(kind: str, betrayer: int) -> None:
    """The betrayer is never asked; without the betrayal the first helper is asked, whichever id is called the betrayer."""
    runs = _runs(kind, _betrayed_by(betrayer))
    stranger = SECOND if betrayer == FIRST else FIRST

    tick, target = _first_ask(runs.treatment.trace)
    control_tick, control_target = _first_ask(runs.control.trace)

    assert tick == control_tick
    assert target == stranger
    assert betrayer not in _ever_asked(runs.treatment.trace)
    assert control_target == FIRST


@pytest.mark.parametrize("kind", KINDS)
def test_the_rescued_body_asks_its_rescuer(kind: str) -> None:
    """A body that was rescued asks its rescuer, although a stranger of a lower id stands as near; without the rescue the lower id is asked."""
    runs = _runs(kind, _rescued_by(SECOND))

    tick, target = _first_ask(runs.treatment.trace)
    control_tick, control_target = _first_ask(runs.control.trace)

    assert tick == control_tick
    assert target == SECOND
    assert control_target == FIRST
