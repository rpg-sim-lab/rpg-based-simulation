"""A body places the points of a level-up by its own life (Bible ch01, Level Up Rewards; TCK-20261227-A-BODY-CHOOSES-WHERE-ITS-LEVEL-UP-POINTS-GO).

Real kernel, default flags, seed 42, one tick: a body kills the one beside it and reaches level 2. The arms differ only in the fights the
body remembers. A human (medium wits) places its points by them; a wolf (small wits) does not read them. Two wolves differ by taste.
"""
from __future__ import annotations

import dataclasses
from typing import Any, Dict, List, Tuple

import pytest

import src.observability.event_shapers as shapers
from src.content.progression_settings import progression_settings
from src.core.state import AuthoritativeState, PersonalityComponent, TaskComponent
from src.domains.combat_engagement.schema import OpponentModel
from src.observability.config import ObservabilityMode
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import run_scenario, run_with_control

pytestmark = [pytest.mark.domain("progression"), pytest.mark.level("scenario")]

TARGET = 2
REMEMBERED = "entity.99"
WON, NEARLY_DIED = ("WON_EASY",) * 3, ("NEAR_DEATH",) * 3
SIDES = {"human": (("town_council", "frontier_guard"), ("bandit_company", "bandit_cutpurse")),
         "wolf": (("wild_beast_pack", "hungry_wolf"), ("town_council", "village_worker"))}
#: The wolf strikes for a reason of its own: it is hungry and the body beside it is food (decisions 44, 47).
HUNGER = {"human": 0.0, "wolf": 85.0}


def _scene(kind: str, outcomes: Tuple[str, ...], actor: int = 1) -> AuthoritativeState:
    (faction, archetype), (other_faction, other_archetype) = SIDES[kind]
    body = make_entity(actor, kind=kind, pos=(0.0, 0.0), hp=100, max_hp=100, atk=50, def_stat=0, readiness=100, attack_range=1,
                       hunger=HUNGER[kind], sleep_debt=0.0, properties={"faction_id": faction, "archetype_id": archetype})
    memory = body.cognition.memory
    stats = {REMEMBERED: OpponentModel(subject_key=REMEMBERED, estimated_power=1.0, uncertainty=0.5, confidence=0.5, outcomes=outcomes)} if outcomes else {}
    body = dataclasses.replace(
        body,
        identity=dataclasses.replace(body.identity, evolution_level=1, evolution_points=99, personality=PersonalityComponent(bravery=0.5)),
        cognition=dataclasses.replace(body.cognition, memory=dataclasses.replace(memory, combat=dataclasses.replace(memory.combat, opponent_stats=stats))),
        task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": TARGET}),
    )
    other = make_entity(TARGET, kind="human", pos=(1.0, 0.0), hp=1, max_hp=100, atk=1, def_stat=0, readiness=0, hunger=0.0, sleep_debt=0.0,
                        properties={"faction_id": other_faction, "archetype_id": other_archetype})
    return make_state(entities=[body, other], tick=20, seed=42, world_time=1200)


def _keep_events(patch: pytest.MonkeyPatch) -> List[Any]:
    built: List[Any] = []
    real = shapers.run_shadow_shapers

    def keep(*args: Any) -> List[Any]:
        events = real(*args[:3], ObservabilityMode.NORMAL)
        built.extend(events)
        return events

    patch.setattr(shapers, "run_shadow_shapers", keep)
    return built


def _gained(run, actor: int = 1) -> Tuple[int, int]:
    before, after = run.initial_state.entities[actor], run.final_state.entities[actor]
    assert after.identity.evolution_level == 2, f"the staged kill did not reach level 2: {after.identity.evolution_level}"
    return after.attributes.strength - before.attributes.strength, after.attributes.vitality - before.attributes.vitality


def _two_lives(kind: str) -> Tuple[Tuple[int, int], Tuple[int, int], List[Dict[str, Any]]]:
    """(strength, vitality) gained after easy wins and after near deaths, and the two level_up payloads in that order."""
    with pytest.MonkeyPatch.context() as patch:
        events = _keep_events(patch)
        runs = run_with_control(
            lambda: _scene(kind, ()), ticks=1, observe=lambda s: None, seed=42,
            stage_treatment=lambda s: _scene(kind, WON), stage_control=lambda s: _scene(kind, NEARLY_DIED),
            check_setup=lambda s, arm: s.entities[1].cognition.memory.combat.opponent_stats[REMEMBERED].outcomes == (WON if arm == "treatment" else NEARLY_DIED),
        )
    payloads = [e.payload for e in events if e.event_type == "level_up" and e.entity_id == 1]
    assert len(payloads) == 2, payloads
    return _gained(runs.treatment), _gained(runs.control), payloads


def test_a_human_grows_by_the_fights_it_remembers():
    won, hurt, payloads = _two_lives("human")
    print(f"human: won {won} {payloads[0]['reasons']}; nearly died {hurt} {payloads[1]['reasons']}")
    assert won[0] > hurt[0] and won[1] < hurt[1], (won, hurt, payloads)
    assert any(named["reason"] == "fights" for payload in payloads for named in payload["reasons"]), payloads


def test_a_wolf_grows_the_same_whatever_its_fights():
    won, hurt, payloads = _two_lives("wolf")
    assert won == hurt, (won, hurt, payloads)
    assert all(named["reason"] in ("kind", "taste") for payload in payloads for named in payload["reasons"]), payloads


def _wolves_by_id() -> Dict[int, Tuple[int, int]]:
    gained = {}
    for actor in (1, 3):
        run = run_scenario(_scene("wolf", (), actor), ticks=1, observe=lambda s: None, seed=42)
        gained[actor] = _gained(run, actor)
    return gained


def test_two_wolves_differ_by_taste(monkeypatch):
    gained = _wolves_by_id()
    # The control: the same two wolves in settings where no taste draw moves a point.
    settings = progression_settings()
    plain = dataclasses.replace(settings, level_up_choice=dataclasses.replace(settings.level_up_choice, taste=0.0))
    monkeypatch.setattr("src.engine.evolution.progression_settings", lambda: plain)
    control = _wolves_by_id()
    print(f"wolves by id: {gained}; with taste 0: {control}")
    assert gained[1] != gained[3], gained
    assert control[1] == control[3], control
