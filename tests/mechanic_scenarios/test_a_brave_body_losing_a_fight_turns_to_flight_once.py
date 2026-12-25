"""A brave body in a near fight with a foe one band stronger makes no change of mind while nothing changed: it never goes between fighting and flight
without a blow, a death or an arrival since it took up the one it leaves. A body hit from behind after fleeing may so turn back once
(TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA).

Real kernel ticks, open ground, the two alone. The fight is already chosen and the body swings first; the foe then lands blow after blow."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.content_semantics.faction import get_faction_semantics_service
from src.core.builder import V2EntityBuilder
from src.core.held_intent import HeldAction
from src.core.state import AuthoritativeState, PersonalityComponent, RegionState
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.engine.decision.danger_reading import read_danger
from src.engine.decision.decide import decide
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.kernel_pinning import PinnedNormalGovernor

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]

START = 117
TICKS = 60
FOE, SUBJECT = 1, 2


def _body(eid, species, faction_id, x, *, atk, max_hp, readiness):
    bucket = get_faction_semantics_service().get_legacy_faction_bucket(faction_id)
    body = (V2EntityBuilder(eid).kind(species).location(x, 40.0)
            .identity(faction=bucket, properties={"species_id": species, "faction_id": faction_id}, personality=PersonalityComponent(bravery=1.0))
            .lifecycle(active=True).inventory(gold=0).combat(hp=max_hp, max_hp=max_hp, atk=atk, def_stat=0, attack_range=1, alive=True, readiness=readiness)
            .build())
    return replace(body, stamina=replace(body.stamina, current=body.stamina.max_stamina))


def _fighting(body):
    """``body`` with its fight against the foe already chosen."""
    step = ObjectiveState(id="fight", kind=ObjectiveKind.DEFEAT_ENEMY, target=str(FOE), target_entity_id=FOE, target_position=(41.0, 40.0),
                          status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p", kind=GoalKind.COMBAT_ENGAGE, status=ProjectStatus.ACTIVE, score=100.0, objectives=[step], active_objective_id="fight")
    return replace(body, strategic=replace(body.strategic, projects={"p": project}, current_project_id="p", current_objective_id="fight"))


def _scores(state):
    """What the strike and the flight bid for the subject on this state."""
    me = state.entities[SUBJECT]
    scored = decide(me, state, read_danger(me, state)).choice.scored
    return (max((s.total for s in scored if s.proposal.action is HeldAction.STRIKE), default=None),
            max((s.total for s in scored if s.proposal.action in (HeldAction.FLEE, HeldAction.KEEP_AWAY)), default=None))


def test_it_never_changes_between_fight_and_flight_while_nothing_changed():
    me = _fighting(_body(SUBJECT, "human", "town_council", 40.0, atk=10, max_hp=200, readiness=100.0))
    foe = _body(FOE, "orc", "orc_clan", 41.0, atk=12, max_hp=300, readiness=0.0)
    state = AuthoritativeState(tick=START, seed=42, entities={FOE: foe, SUBJECT: me}, world_time=DAY_WORLD_TIME,
                               regions={"field": RegionState(id="field", name="Field", bounds=(0, 0, 120, 120))})
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(42), flags={"no_frame_pacing": True, "no_replay": True},
                    executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    rows, unprovoked, changes = [], [], 0
    phase, happened, before = None, False, (200, 300, False)
    try:
        for _ in range(TICKS):
            kernel.tick_once()
            now = kernel._state
            body, other = now.entities[SUBJECT], now.entities[FOE]
            if not body.combat.alive:
                break
            after = (body.combat.hp, other.combat.hp, body.navigation.arrived_this_attempt)
            blow = after[0] < before[0] or after[1] < before[1]
            happened = happened or blow or not other.combat.alive or (after[2] and not before[2])
            before = after
            intent = body.task.held_intent
            action = None if intent is None else intent.action
            strike, flight = _scores(now)
            rows.append(f"t{now.tick} hp={body.combat.hp} held={action and action.name} strike={strike} flight={flight}")
            mind = "fight" if action is HeldAction.STRIKE else "flight" if action in (HeldAction.FLEE, HeldAction.KEEP_AWAY) else None
            if mind is not None and mind != phase:
                if phase is not None:
                    changes += 1
                    if not happened:
                        unprovoked.append(f"t{now.tick} {phase} -> {mind}")
                phase, happened = mind, False
    finally:
        kernel.shutdown()
    table = "\n".join(rows)
    assert not unprovoked, f"{unprovoked}\n{table}"
    assert changes, f"setup: it changed its mind at least once\n{table}"
    assert kernel._state.entities[SUBJECT].combat.hp < 200, f"setup: it lost health\n{table}"
