"""A wild creature that is near and has done nothing is no reason to fight (chapter 04, "Whom a body goes to fight"; divergence 2.341).

Real kernel, default flags, midday. A townsperson stands three tiles from a fed wolf that cannot act (no readiness, no step due) and that knows the townsperson struck its packmate, so a blow between
the two is permitted. The townsperson itself has no reason: it holds no fight goal on the wolf and lands no blow. Holding a report that the wolf struck a neighbour, it takes the fight.
The rule-off arm gives the goal the factions' old verdict, so the quiet arm can fail.

Prey is no reason either: hunger hunts it. A wolf that eats its kill stays there while an unhurt townsperson it would also hunt stands 8 tiles away, and a hungry wolf still finds, chases
and strikes its prey and does not stand still when the prey strikes back.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace

import pytest

from src.ai.goals import scorers
from src.content.actions import action_row
from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.core.state import AuthoritativeState, EntityState
from src.core.strategic import GoalKind
from src.engine.hostility import Relation, has_reason_to_fight_wild, relation
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state
from tests.helpers.held_still import neither_steps_nor_strikes
from tests.helpers.scenario import run_scenario

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("mechanic_scenario")]

TICKS = 60
PAUSE = 20  # the longest wait between two acts of a fighting body: one full recovery of its readiness and one brain turn
ATTACKER, VICTIM, HOLDER, PACKMATE = 1, 2, 3, 4
KINDS = ("human", "dwarf")


def _wolf(body_id: int, pos: tuple[float, float]) -> EntityState:
    wolf = make_entity(body_id, kind="wolf", pos=pos, hp=45, max_hp=45, atk=12, def_stat=2, readiness=0, attack_range=1,
                       properties={"faction_id": "wild_beast_pack", "archetype_id": "hungry_wolf"})
    return neither_steps_nor_strikes(wolf)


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


def _hunter(pos: tuple[float, float], hunger: float) -> EntityState:
    wolf = make_entity(ATTACKER, kind="wolf", pos=pos, hp=200, max_hp=200, atk=25, def_stat=8, readiness=100, attack_range=1,
                       properties={"faction_id": "wild_beast_pack", "archetype_id": "hungry_wolf"})
    return replace(wolf, biological=replace(wolf.biological, hunger=hunger))


def _person(body_id: int, kind: str, pos: tuple[float, float], hp: int, max_hp: int) -> EntityState:
    return make_entity(body_id, kind=kind, pos=pos, hp=hp, max_hp=max_hp, atk=8, def_stat=0, readiness=100, attack_range=1,
                       properties={"faction_id": "town_council", "archetype_id": "village_worker"})


def _hunt(state: AuthoritativeState) -> tuple:
    """(where the wolf stands, whether it has a fight goal on the holder, the tick the holder was last hit, the tick the wolf was last hit, whether the holder lives)."""
    wolf, holder = state.entities[ATTACKER], state.entities[HOLDER]
    goal = any(p.kind == GoalKind.COMBAT_ENGAGE and any(o.target_entity_id == HOLDER for o in p.objectives) for p in wolf.strategic.projects.values())
    return wolf.navigation.position, goal, holder.combat.last_hit_tick, wolf.combat.last_hit_tick, holder.combat.alive


@contextmanager
def _prey_is_a_reason():
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(scorers, "has_reason_to_fight_wild", lambda body, other, *, state: (
            has_reason_to_fight_wild(body, other, state=state) or relation(body, other, state=state) is Relation.PREDATION))
        yield


@pytest.mark.parametrize("kind", KINDS)
def test_a_wolf_at_its_meal_does_not_leave_it_for_the_next_body(kind):
    def world() -> AuthoritativeState:
        bodies = _hunter((19.0, 0.0), 85.0), _person(VICTIM, "human", (20.0, 0.0), 12, 100), _person(HOLDER, kind, (28.0, 0.0), 60, 60)
        return make_state(entities=bodies, tick=1, seed=42, world_time=DAY_WORLD_TIME)

    def meal_and_food(state: AuthoritativeState) -> tuple:
        meat = sum(s.quantity for c in state.corpses.values() if c.original_entity_id == VICTIM for s in c.items if s.item_id == "raw_meat")
        return (*_hunt(state), meat)

    def watched(ticks: int):
        return run_scenario(world(), ticks=ticks, observe=_hunt, trace=meal_and_food)

    units = max(row[-1] for row in watched(TICKS).trace)
    assert units, "the kill leaves meat to stay for"
    ticks = units * action_row("eat").ticks + TICKS
    fed = watched(ticks)
    assert not fed.final_state.entities[VICTIM].combat.alive, "it made its kill"
    last = max(i for i, row in enumerate(fed.trace) if row[-1])
    at_meal = fed.trace[:last + 1]  # until the last piece is eaten
    assert not any(row[1] for row in at_meal) and max(row[0][0] for row in at_meal) <= 21.0, at_meal[-1]
    assert not any(row[2] for row in at_meal), "the other body is never touched"
    with _prey_is_a_reason():
        rule_off = watched(ticks)
    assert max(row[0][0] for row in rule_off.trace) > 21.0, "counting prey as a reason draws it away, so the arm above can fail"


@pytest.mark.parametrize("kind", KINDS)
def test_a_hungry_wolf_hunts_and_does_not_stand_still_when_its_prey_strikes_back(kind):
    bodies = _hunter((19.0, 0.0), 85.0), _person(HOLDER, kind, (25.0, 0.0), 120, 120)
    run = run_scenario(make_state(entities=bodies, tick=1, seed=42, world_time=DAY_WORLD_TIME), ticks=120, observe=_hunt, trace=_hunt)
    assert any(hit for _, _, hit, *_ in run.trace), "it found, chased and struck its prey"
    struck_back = next((i for i, row in enumerate(run.trace) if row[3]), None)
    assert struck_back is not None, "the prey struck back"
    after = [row for row in run.trace[struck_back:] if row[4]]
    still = longest = 0
    for before, now in zip(after, after[1:]):
        still = still + 1 if (now[0], now[2]) == (before[0], before[2]) else 0  # neither a step nor a new blow
        longest = max(longest, still)
    assert longest <= PAUSE, (longest, after[-1])
