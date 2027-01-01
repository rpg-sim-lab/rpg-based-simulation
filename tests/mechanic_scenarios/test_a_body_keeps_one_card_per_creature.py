"""Real kernel, default flags, by day: a body that already holds 16 cards is struck by a stranger, gives it a card and drops its weakest acquaintance.

The 16 are a child it cares little about and 15 acquaintances, none changed for longer than the fresh time. The control lifts the limit only. Two kinds
are struck."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace
from typing import Iterable, Iterator
from unittest.mock import patch

import pytest

from src.content.creature_card_settings import creature_card_settings
from src.core.builder import V2EntityBuilder
from src.core.creature_cards import card_of, cards_of
from src.core.models.social import CreatureCard
from src.core.state import AuthoritativeState, EntityState, RegionState, TaskComponent
from src.systems.social_systems import relationships
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.scenario import Arm, run_with_control

SEED = 42
NOW = 1000
STRUCK, ATTACKER, CHILD = 1, 2, 100
ACQUAINTANCES = range(101, 116)
WEAKEST = 101
LAND = RegionState(id="land", name="Land", bounds=(0, 0, 60, 60))
KINDS = [("HERO", "wolf"), ("wolf", "HERO")]


def _held() -> list:
    """The child ranks low by strength; acquaintance 101 ranks lowest of the others."""
    child = CreatureCard(subject_id=CHILD, feeling=0.05, family=True, renewed_tick=1)
    return [child] + [CreatureCard(subject_id=other, trust=0.2 + (other - WEAKEST) * 0.01, renewed_tick=1) for other in ACQUAINTANCES]


def _body(entity_id: int, kind: str, x: float, *, hp: int, cards: Iterable[CreatureCard] = ()) -> EntityState:
    return (V2EntityBuilder(entity_id).kind(kind).location(x, 5.0).combat(hp=hp, max_hp=hp, readiness=100.0).lifecycle(active=True)
            .social(cards=cards).build())


def _state(struck_kind: str, attacker_kind: str) -> AuthoritativeState:
    entities = {
        STRUCK: _body(STRUCK, struck_kind, 5.0, hp=1000, cards=_held()),
        ATTACKER: _body(ATTACKER, attacker_kind, 6.0, hp=1000),
    }
    # A wild creature is on one side, so the blow is allowed as an answer to one just received; the struck body itself holds no card of the attacker.
    hit = replace(entities[ATTACKER].combat, last_attacker_id=STRUCK, last_hit_attackers=(STRUCK,), last_hit_tick=NOW)
    entities[ATTACKER] = replace(entities[ATTACKER], combat=hit)
    return AuthoritativeState(entities=entities, tick=NOW, seed=SEED, world_time=DAY_WORLD_TIME, regions={LAND.id: LAND})


def _attack(state: AuthoritativeState) -> AuthoritativeState:
    attacker = replace(state.entities[ATTACKER], task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": STRUCK}))
    return replace(state, entities={**state.entities, ATTACKER: attacker})


@contextmanager
def _limit_lifted() -> Iterator[None]:
    lifted = replace(creature_card_settings(), cards_max=1000)
    with patch.object(relationships, "creature_card_settings", lambda: lifted):
        yield


def _check_setup(state: AuthoritativeState, arm: Arm) -> bool:
    struck, attacker = state.entities[STRUCK], state.entities[ATTACKER]
    assert len(list(cards_of(struck.social))) == creature_card_settings().cards_max == 16, arm
    assert NOW - 1 > creature_card_settings().fresh_ticks, "every held card must be older than the fresh time"
    assert card_of(struck.social, ATTACKER) == CreatureCard(subject_id=ATTACKER), "the attacker must be a stranger"
    assert abs(struck.navigation.position[0] - attacker.navigation.position[0]) == 1.0, arm
    return True


def _struck_by_the_attacker(state: AuthoritativeState) -> bool:
    return card_of(state.entities[STRUCK].social, ATTACKER).grudge > 0


def _cards(state: AuthoritativeState) -> dict:
    return {card.subject_id: card for card in cards_of(state.entities[STRUCK].social)}


@pytest.mark.parametrize("struck_kind,attacker_kind", KINDS)
def test_a_blow_from_a_stranger_takes_the_place_of_the_weakest_acquaintance(struck_kind: str, attacker_kind: str) -> None:
    """With the limit the struck body keeps 16 cards, the child among them; with it lifted the same blow leaves 17."""
    # The order is carried out in the first ticks; the bound leaves room for one paced turn and the swing, whose end lands the blow, and is not a
    # wait for a chance event.
    runs = run_with_control(lambda: _state(struck_kind, attacker_kind), ticks=12,observe=_cards, until=_struck_by_the_attacker,
                            stage_treatment=_attack, control_rule_off=_limit_lifted, check_setup=_check_setup, seed=SEED)

    for arm in (runs.treatment, runs.control):
        assert arm.first_tick is not None, "no blow landed"
        attacker = arm.observed[ATTACKER]
        assert attacker.grudge > 0 and NOW <= attacker.renewed_tick <= arm.final_state.tick

    held = {card.subject_id for card in _held()}
    assert set(runs.treatment.observed) == held - {WEAKEST} | {ATTACKER}
    assert set(runs.control.observed) == held | {ATTACKER}
    assert runs.treatment.observed[CHILD] == runs.control.observed[CHILD]
    assert runs.treatment.observed[CHILD].family
