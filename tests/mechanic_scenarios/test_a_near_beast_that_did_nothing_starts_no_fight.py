"""A wild creature that is near and has done nothing is no reason to fight (chapter 04, "Whom a body goes to fight"; divergence 2.341).

Real kernel, default flags, midday. A townsperson stands three tiles from a fed wolf that cannot act (no readiness) and that knows the townsperson struck its packmate, so a blow between
the two is permitted. The townsperson itself has no reason: it holds no fight goal on the wolf and lands no blow. Holding a report that the wolf struck a neighbour, it takes the fight.
The rule-off arm gives the goal the factions' old verdict, so the quiet arm can fail.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace

import pytest

from src.ai.goals import scorers
from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.core.state import AuthoritativeState, EntityState
from src.core.strategic import GoalKind
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import run_scenario

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("mechanic_scenario")]

TICKS = 60
ATTACKER, VICTIM, HOLDER, PACKMATE = 1, 2, 3, 4
KINDS = ("human", "dwarf")


def _wolf(body_id: int, pos: tuple[float, float]) -> EntityState:
    wolf = make_entity(body_id, kind="wolf", pos=pos, hp=45, max_hp=45, atk=12, def_stat=2, readiness=0, attack_range=1,
                       properties={"faction_id": "wild_beast_pack", "archetype_id": "hungry_wolf"})
    return replace(wolf, combat=replace(wolf.combat, readiness_speed=0.0))


def _knows(body: EntityState, report: DangerReport) -> EntityState:
    return replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, dangers=(report,))))


def _world(kind: str, *, reported: bool) -> AuthoritativeState:
    wolf, packmate = _wolf(ATTACKER, (22.0, 0.0)), _wolf(PACKMATE, (22.0, 3.0))
    wolf = _knows(wolf, DangerReport(kind=DangerKind.ATTACK, affected_id=PACKMATE, place=(22.0, 3.0), first_tick=1, last_tick=1, sense=DangerSense.SEEN, source_id=HOLDER))
    neighbour = make_entity(VICTIM, kind="human", pos=(40.0, 0.0), hp=12, max_hp=100, atk=10, def_stat=0, readiness=0, attack_range=1,
                            properties={"faction_id": "town_council", "archetype_id": "village_worker"})
    holder = make_entity(HOLDER, kind=kind, pos=(25.0, 0.0), hp=300, max_hp=300, atk=60, def_stat=15, readiness=100, attack_range=1,
                         properties={"faction_id": "town_council", "archetype_id": "frontier_guard"})
    if reported:
        report = DangerReport(kind=DangerKind.ATTACK, affected_id=VICTIM, place=(22.0, 0.0), first_tick=1, last_tick=1, sense=DangerSense.SEEN, source_id=ATTACKER)
        holder = _knows(holder, report)
    return make_state(entities=(wolf, neighbour, holder, packmate), tick=1, seed=42, world_time=DAY_WORLD_TIME)


def _fights(state: AuthoritativeState) -> tuple[bool, bool]:
    """(the holder has a fight goal on the wolf, the holder has landed a blow on it)."""
    holder: EntityState = state.entities[HOLDER]
    goal = any(p.kind == GoalKind.COMBAT_ENGAGE and any(o.target_entity_id == ATTACKER for o in p.objectives) for p in holder.strategic.projects.values())
    return goal, HOLDER in state.entities[ATTACKER].combat.last_hit_attackers


def _run(kind: str, *, reported: bool):
    return run_scenario(_world(kind, reported=reported), ticks=TICKS, observe=_fights, trace=_fights)


@contextmanager
def _the_factions_verdict_is_a_reason():
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(scorers, "is_wild_creature", lambda body: False)
        yield


@pytest.mark.parametrize("kind", KINDS)
def test_a_beast_the_body_has_no_reason_against_gets_no_fight_goal_and_no_blow(kind):
    quiet = _run(kind, reported=False)
    assert not any(goal or blow for goal, blow in quiet.trace), quiet.trace
    with _the_factions_verdict_is_a_reason():
        rule_off = _run(kind, reported=False)
    assert any(goal for goal, _ in rule_off.trace), "with the old verdict the holder takes the wolf, so the quiet arm can fail"


@pytest.mark.parametrize("kind", KINDS)
def test_a_report_of_its_blow_on_a_neighbour_starts_the_fight(kind):
    told = _run(kind, reported=True)
    assert any(goal for goal, _ in told.trace), told.trace
