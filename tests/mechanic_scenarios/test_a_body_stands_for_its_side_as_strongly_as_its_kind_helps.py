"""A body stands for its side as strongly as its kind helps: against a body whose only offence is that it attacked the body's side (one of the two a
wild creature), the wish to fight is turned down by the archetype's ``defend_weight`` (chapter 04, "Defending one's own side").

Real kernel, default flags, midday. The holder is out of reach and in sight, not hungry, stronger than the attacker, and holds one report naming it. The control
switches the rule off where the motive reads it.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, replace
from typing import Optional

import pytest

from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.core.state import AuthoritativeState, EntityState
from src.engine.decision import motive
from src.engine.hostility import side_is_only_reason
from src.engine.power_judgement import judge_power
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import Arm, run_with_control

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("mechanic_scenario")]

TICKS = 60
HUNTING_HUNGER = 40.0
ATTACKER, VICTIM, HOLDER = 1, 2, 3
WOLF_PACK, TOWN = "wild_beast_pack", "town_council"


def _body(body_id: int, x: float, kind: str, faction: str, archetype: str, *, hp: int, max_hp: int, atk: int, def_stat: int) -> EntityState:
    return make_entity(body_id, kind=kind, pos=(x, 0.0), hp=hp, max_hp=max_hp, atk=atk, def_stat=def_stat, readiness=100, attack_range=1,
                       properties={"faction_id": faction, "archetype_id": archetype})


def _wolf(body_id: int, x: float, hp: int = 45, max_hp: int = 45, atk: int = 12, def_stat: int = 2) -> EntityState:
    return _body(body_id, x, "wolf", WOLF_PACK, "hungry_wolf", hp=hp, max_hp=max_hp, atk=atk, def_stat=def_stat)


def _spider(body_id: int, x: float, hp: int = 45, max_hp: int = 45, atk: int = 12, def_stat: int = 2) -> EntityState:
    return _body(body_id, x, "spider", WOLF_PACK, "cave_spider", hp=hp, max_hp=max_hp, atk=atk, def_stat=def_stat)


def _townsman(body_id: int, x: float, archetype: str, hp: int, max_hp: int, atk: int, def_stat: int) -> EntityState:
    return _body(body_id, x, "human", TOWN, archetype, hp=hp, max_hp=max_hp, atk=atk, def_stat=def_stat)


NEIGHBOUR = _townsman(VICTIM, 20.0, "village_worker", 12, 100, 10, 0)

# (attacker, victim, holder, who the report says struck: the holder struck itself or only its side)
ROWS = {
    "a cave spider for a spider": (_wolf(ATTACKER, 19.0), _spider(VICTIM, 20.0, hp=15), _spider(HOLDER, 25.0, 300, 300, 60, 15), False),
    "a village worker for a neighbour": (_wolf(ATTACKER, 19.0), NEIGHBOUR, _townsman(HOLDER, 25.0, "village_worker", 300, 300, 60, 15), False),
    "a frontier guard for a neighbour": (_wolf(ATTACKER, 19.0), NEIGHBOUR, _townsman(HOLDER, 25.0, "frontier_guard", 300, 300, 60, 15), False),
    "a wolf for its packmate": (_townsman(ATTACKER, 19.0, "village_worker", 60, 100, 14, 2), _wolf(VICTIM, 20.0, hp=15), _wolf(HOLDER, 25.0, 300, 300, 60, 15), False),
    "a cave spider struck itself": (_wolf(ATTACKER, 19.0), _spider(VICTIM, 20.0, hp=15), _spider(HOLDER, 25.0, 300, 300, 60, 15), True),
}
# Whether the holder strikes with the rule on. The wolf's 0.5 leaves a motive of at least half the lowest fight wish (20), the floor, so it still strikes.
STRIKES_WITH_THE_RULE = {
    "a cave spider for a spider": False,
    "a village worker for a neighbour": False,
    "a frontier guard for a neighbour": True,
    "a wolf for its packmate": True,
    "a cave spider struck itself": True,
}


@dataclass(frozen=True)
class _Seen:
    attacker_hit_by: Optional[int]
    attacker_alive: bool
    holder_hunger: float
    holder_position: tuple


def _look(state: AuthoritativeState) -> _Seen:
    attacker, holder = state.entities[ATTACKER], state.entities[HOLDER]
    return _Seen(attacker.combat.last_attacker_id, attacker.combat.alive, holder.biological.hunger, holder.navigation.position)


def _staged(victim: EntityState, struck_itself: bool):
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        report = DangerReport(kind=DangerKind.ATTACK, affected_id=VICTIM, place=victim.navigation.position, first_tick=state.tick, last_tick=state.tick,
                              sense=DangerSense.SEEN, source_id=ATTACKER)
        holder = state.entities[HOLDER]
        holder = replace(holder, cognition=replace(holder.cognition, memory=replace(holder.cognition.memory, dangers=(report,))))
        if struck_itself:
            holder = replace(holder, combat=replace(holder.combat, last_hit_attackers=(ATTACKER,), last_hit_damages=(1,), last_hit_tick=state.tick,
                                                    last_attacker_id=ATTACKER))
        return replace(state, entities={**state.entities, HOLDER: holder})
    return apply


@contextmanager
def _rule_off():
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(motive, "side_is_only_reason", lambda *a: False)
        yield


@pytest.mark.parametrize("row", ROWS)
def test_a_body_stands_for_its_side_as_strongly_as_its_kind_helps(row):
    attacker, victim, holder, struck_itself = ROWS[row]

    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        body, other = state.entities[HOLDER], state.entities[ATTACKER]
        assert body.identity.properties["archetype_id"] == holder.identity.properties["archetype_id"]
        assert judge_power(body, other, state).can_overcome and other.combat.alive, "the holder judges it can win"
        assert abs(body.navigation.position[0] - other.navigation.position[0]) > 1, "out of reach"
        assert side_is_only_reason(body, other, state) is (not struck_itself)
        return True

    def world() -> AuthoritativeState:
        return make_state(entities=(attacker, victim, holder), tick=1, seed=42, world_time=DAY_WORLD_TIME)

    result = run_with_control(world, ticks=TICKS, observe=_look, trace=_look, stage_treatment=_staged(victim, struck_itself), control_rule_off=_rule_off,
                              check_setup=check_setup)

    def struck(run) -> bool:
        assert max(s.holder_hunger for s in run.trace) < HUNTING_HUNGER, "the holder never hunts for food"
        return any(s.attacker_hit_by == HOLDER for s in run.trace)

    assert struck(result.control), f"the holder never struck with the rule off: {result.control.trace[-1]}"
    assert struck(result.treatment) is STRIKES_WITH_THE_RULE[row], f"strikes={struck(result.treatment)}: {result.treatment.trace[-1]}"
