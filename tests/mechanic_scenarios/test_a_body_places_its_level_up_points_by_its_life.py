"""A body places the points of a level-up by its own life (Bible ch01, Level Up Rewards; TCK-20261227-A-BODY-CHOOSES-WHERE-ITS-LEVEL-UP-POINTS-GO).

Real kernel, default flags, seed 42, one tick: a body kills the one beside it and reaches level 2. The arms differ only in the fights the
body remembers. A human (medium wits) places its points by them; a wolf (small wits) does not read them. Two wolves differ by taste.

TCK-20261229-ENDURANCE-AND-AGILITY-TAKE-LEVEL-UP-POINTS: a remembered flight speaks for endurance and agility, and bravery moves all four.
The control closes the two in the settings: endurance then grows a fixed 2 and agility nothing, whatever the life.

The rounding is held still, so bodies differ by their lives and tastes alone (the stepped rounding has its own scene,
test_bodies_of_one_kind_round_their_points_apart.py).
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
from tests.helpers.level_up import hold_rounding_still, settings_with_two_closed
from tests.helpers.scenario import run_scenario, run_with_control

pytestmark = [pytest.mark.domain("progression"), pytest.mark.level("scenario"), pytest.mark.usefixtures("blows_land_at_once")]

TARGET = 2
REMEMBERED = "entity.99"
WON, NEARLY_DIED, FLED = ("WON_EASY",) * 3, ("NEAR_DEATH",) * 3, ("FLED",) * 3
OPEN = ("strength", "vitality", "endurance", "agility")
SIDES = {"human": (("town_council", "frontier_guard"), ("bandit_company", "bandit_cutpurse")),
         "wolf": (("wild_beast_pack", "hungry_wolf"), ("town_council", "village_worker"))}
#: The wolf strikes for a reason of its own: it is hungry and the body beside it is food (decisions 44, 47).
HUNGER = {"human": 0.0, "wolf": 85.0}


@pytest.fixture(autouse=True)
def still_rounding(monkeypatch):
    hold_rounding_still(monkeypatch)


def _scene(kind: str, outcomes: Tuple[str, ...], actor: int = 1, bravery: float = 0.5) -> AuthoritativeState:
    (faction, archetype), (other_faction, other_archetype) = SIDES[kind]
    body = make_entity(actor, kind=kind, pos=(0.0, 0.0), hp=100, max_hp=100, atk=50, def_stat=0, readiness=100, attack_range=1,
                       hunger=HUNGER[kind], sleep_debt=0.0, properties={"faction_id": faction, "archetype_id": archetype})
    memory = body.cognition.memory
    stats = {REMEMBERED: OpponentModel(subject_key=REMEMBERED, estimated_power=1.0, uncertainty=0.5, confidence=0.5, outcomes=outcomes)} if outcomes else {}
    body = dataclasses.replace(
        body,
        identity=dataclasses.replace(body.identity, evolution_level=1, evolution_points=99, personality=PersonalityComponent(bravery=bravery)),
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


def _placed(kind: str, outcomes: Tuple[str, ...], bravery: float = 0.5, actor: int = 1) -> Dict[str, int]:
    """What the staged level added to each of the four open attributes."""
    run = run_scenario(_scene(kind, outcomes, actor, bravery), ticks=1, observe=lambda s: None, seed=42)
    before, after = run.initial_state.entities[actor], run.final_state.entities[actor]
    assert after.identity.evolution_level == 2, f"the staged kill did not reach level 2: {after.identity.evolution_level}"
    return {name: getattr(after.attributes, name) - getattr(before.attributes, name) for name in OPEN}


def _close_the_two(patch: pytest.MonkeyPatch) -> None:
    closed = settings_with_two_closed()
    patch.setattr("src.engine.evolution.progression_settings", lambda: closed)


#: Whole points hide a push of one level in some bodies and show it in others, by their taste, so the claim is about several humans.
HUMANS = range(3, 15)


def test_humans_that_fled_their_fights_build_more_endurance_than_the_same_ones_that_won_them(monkeypatch):
    fled, won = ([_placed("human", life, actor=actor)["endurance"] for actor in HUMANS] for life in (FLED, WON))
    _close_the_two(monkeypatch)
    closed_fled, closed_won = _placed("human", FLED), _placed("human", WON)
    print(f"human: fled {fled}; won {won}; closed: fled {closed_fled}; won {closed_won}")
    assert sum(fled) > sum(won), (fled, won)
    assert sum(1 for f, w in zip(fled, won) if f > w) >= 3, (fled, won)
    assert all((arm["endurance"], arm["agility"]) == (2, 0) for arm in (closed_fled, closed_won)), (closed_fled, closed_won)


def test_a_wolf_that_fled_places_its_points_like_one_that_won():
    fled, won = _placed("wolf", FLED), _placed("wolf", WON)
    assert fled == won, (fled, won)


def test_a_bold_and_a_careful_human_with_the_same_history_place_their_points_differently(monkeypatch):
    bold, careful = _placed("human", WON, bravery=0.9), _placed("human", WON, bravery=0.1)
    _close_the_two(monkeypatch)
    closed_bold, closed_careful = _placed("human", WON, bravery=0.9), _placed("human", WON, bravery=0.1)
    print(f"human: bold {bold}; careful {careful}; closed: bold {closed_bold}; careful {closed_careful}")
    assert bold["strength"] > careful["strength"] and bold["agility"] < careful["agility"], (bold, careful)
    assert closed_bold["strength"] > closed_careful["strength"], (closed_bold, closed_careful)
    assert all((arm["endurance"], arm["agility"]) == (2, 0) for arm in (closed_bold, closed_careful))


def _wolves_by_id() -> Dict[int, Tuple[int, int]]:
    gained = {}
    for actor in (1, 3):
        run = run_scenario(_scene("wolf", (), actor), ticks=1, observe=lambda s: None, seed=42)
        gained[actor] = _gained(run, actor)
    return gained


def test_two_wolves_differ_by_taste(monkeypatch):
    # Chance is off in both arms: chance alone would decide the last of a wolf's points.
    settings = progression_settings()
    by_taste = dataclasses.replace(settings, level_up_choice=dataclasses.replace(settings.level_up_choice, chance=0.0))
    monkeypatch.setattr("src.engine.evolution.progression_settings", lambda: by_taste)
    gained = _wolves_by_id()
    # The control: the same two wolves in settings where no taste draw moves a point.
    plain = dataclasses.replace(by_taste, level_up_choice=dataclasses.replace(by_taste.level_up_choice, taste=0.0))
    monkeypatch.setattr("src.engine.evolution.progression_settings", lambda: plain)
    control = _wolves_by_id()
    print(f"wolves by id: {gained}; with taste 0: {control}")
    assert gained[1] != gained[3], gained
    assert control[1] == control[3], control
