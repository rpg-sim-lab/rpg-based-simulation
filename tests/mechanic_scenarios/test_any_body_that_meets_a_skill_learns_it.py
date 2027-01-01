"""Through the real kernel, default flags: a body that meets what a skill requires learns it, whatever its role (Bible ch01, Level Up Rewards;
TCK-20261227-SKILLS-BY-NATURE-AND-NEED).

Two kinds reach level 2 by the same kill, both no hero and equally strong: a goblin (medium wits) and a troll (small wits). Power Strike requires medium wits."""
from __future__ import annotations

import dataclasses
from typing import Any, List, Tuple

import pytest

import src.observability.event_shapers as shapers
from src.content.progression_settings import progression_settings
from src.core.enums import EntityRole
from src.core.state import TaskComponent
from src.engine.power_judgement import judge_power
from src.observability.config import ObservabilityMode
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import run_scenario

pytestmark = [pytest.mark.domain("progression"), pytest.mark.level("scenario"), pytest.mark.usefixtures("blows_land_at_once")]

SEED = 42
ATTACKER, TARGET = 1, 2
ATTACKERS = {"goblin": "goblin_raider", "troll": "swamp_troll"}


def _body(i, x, kind, faction, archetype, hp, atk, def_stat, **more):
    return make_entity(i, kind=kind, pos=(float(x), 0.0), hp=hp, max_hp=hp, atk=atk, def_stat=def_stat, attack_range=1, role=EntityRole.CITIZEN,
                       properties={"faction_id": faction, "archetype_id": archetype}, **more)


def _level_up(kind: str) -> Tuple[Any, List[Any]]:
    """The attacker after the kill that brings it to level 2, and the skill_unlocked events of the tick."""
    body = _body(ATTACKER, 0, kind, "goblin_warband", ATTACKERS[kind], 100, 50, 0, readiness=100, strength=8, evolution_level=1, evolution_points=99)
    body = dataclasses.replace(body, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": TARGET}))
    other = _body(TARGET, 1, "human", "town_council", "village_worker", 1, 1, 0, readiness=0)
    built: List[Any] = []
    real = shapers.run_shadow_shapers

    def keep(*args: Any) -> List[Any]:
        events = real(*args[:3], ObservabilityMode.NORMAL)
        built.extend(events)
        return events

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(shapers, "run_shadow_shapers", keep)
        final = run_scenario(make_state(entities=[body, other], tick=20, seed=SEED, world_time=1200), ticks=1, seed=SEED, observe=lambda last: last.entities[ATTACKER]).observed
    assert final.identity.evolution_level == 2, f"the staged kill did not reach level 2: {final.identity.evolution_level}"
    return final, [e.payload for e in built if e.event_type == "skill_unlocked" and e.entity_id == ATTACKER]


def test_a_clever_body_that_is_no_hero_learns_power_strike_and_a_dull_one_does_not():
    goblin, goblin_events = _level_up("goblin")
    troll, troll_events = _level_up("troll")

    assert set(goblin.identity.learned_skills) == {"power_strike"}
    assert [(p["skill_id"], p["source"]) for p in goblin_events] == [("power_strike", "level")]
    assert set(troll.identity.learned_skills) == set() and troll_events == []


def test_the_same_goblin_learns_nothing_when_no_level_offers_a_skill(monkeypatch):
    offered_nothing = dataclasses.replace(progression_settings(), skill_unlocks={})
    monkeypatch.setattr("src.engine.evolution.progression_settings", lambda: offered_nothing)
    goblin, events = _level_up("goblin")

    assert set(goblin.identity.learned_skills) == set() and events == []


def _damage_dealt(skills, ticks: int = 120) -> List[int]:
    """The damage of each blow the goblin lands on a tough target, in order; its own decision picks the attack and the skill."""
    goblin = _body(ATTACKER, 0, "goblin", "goblin_warband", ATTACKERS["goblin"], 200, 18, 5, readiness=100)
    goblin = dataclasses.replace(goblin, identity=dataclasses.replace(goblin.identity, learned_skills=frozenset(skills)))
    state = make_state(entities=[goblin, _body(TARGET, 1, "human", "town_council", "village_worker", 400, 10, 0, readiness=100)], tick=1, seed=SEED, world_time=1200)
    assert judge_power(state.entities[ATTACKER], state.entities[TARGET], state).can_overcome, "the goblin must judge it can beat the target, or it never starts the fight"

    def last_hit(now):
        target = now.entities[TARGET].combat
        return target.last_hit_tick, target.last_hit_attackers, target.last_hit_damage

    run = run_scenario(state, ticks=ticks, seed=SEED, flags={"no_frame_pacing": True, "no_replay": True}, trace=last_hit, observe=lambda final: None)
    blows, seen = [], None
    for hit_tick, attackers, damage in run.trace:
        if hit_tick != seen and ATTACKER in attackers:
            seen = hit_tick
            blows.append(damage)
    return blows


def test_the_skill_it_learned_does_more_damage_in_as_many_blows():
    learned = _level_up("goblin")[0].identity.learned_skills
    with_skill, without = _damage_dealt(learned), _damage_dealt(())
    blows = min(len(with_skill), len(without))
    print(f"BLOWS learned={sorted(learned)} with={with_skill} without={without}")

    assert blows >= 6, (with_skill, without)
    assert sum(with_skill[:blows]) > sum(without[:blows])
