"""Someone the dead body was on bad terms with does not inherit (Bible ch05, Succession, divergence 2.359). Real kernel, default flags.

A starved body is ruled dead one tick after hunger takes its last health, so each scene runs two ticks. Each control differs in one thing: the dead body's feeling about the striker is above the limit.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import replace
from typing import Sequence

import pytest

from src.core.builder import V2EntityBuilder
from src.core.models.social import CreatureCard
from src.core.state import (
    AuthoritativeState,
    EntityState,
    InventoryComponent,
    ItemStack,
)
from src.core.treasury import total_coin
from tests.helpers.entities import stack, with_social
from tests.helpers.own_yield import without_own_yield
from tests.helpers.scenario import ControlledRun, run_with_control

pytestmark = [pytest.mark.domain("resource"), pytest.mark.level("mechanic_scenario")]

DEAD, STRIKER, FRIEND = 1, 2, 3
MEAT = "raw_meat"
ESTATE = (7, {"wood": 2, "iron_ore": 1})
NOTHING: "tuple[int, dict[str, int]]" = (0, {})


def _body(i: int, kind: str, *, starving: bool = False, goods: Sequence[ItemStack] = (), gold: int = 0) -> EntityState:
    body = (
        V2EntityBuilder(i).kind(kind).location(40.0 * i, 5.0)
        .biological(hunger=95.0 if starving else 0.0)
        .combat(hp=1 if starving else 6000, max_hp=6000)
        .lifecycle(active=True, age_ticks=0, max_age_ticks=100_000)
        .build()
    )
    return replace(body, inventory=InventoryComponent(gold=gold, items=list(goods), max_slots=16))


def _scene(kind: str, *, friend: bool) -> AuthoritativeState:
    """The dead body knows the striker well and has a low feeling about it, and knows the friend less and likes it."""
    cards = [CreatureCard(subject_id=STRIKER, familiarity=0.9, feeling=-0.1)]
    others = [_body(STRIKER, kind)]
    if friend:
        cards.append(CreatureCard(subject_id=FRIEND, familiarity=0.1, feeling=0.1))
        others.append(_body(FRIEND, kind))
    dead = with_social(_body(DEAD, kind, starving=True, goods=[stack("wood", 2), stack("iron_ore", 1)], gold=7), cards=cards)
    return AuthoritativeState(tick=0, seed=42, entities={b.id: b for b in (dead, *others)})


def _on_good_terms(state: AuthoritativeState) -> AuthoritativeState:
    dead = state.entities[DEAD]
    cards = [replace(c, feeling=0.1) if c.subject_id == STRIKER else c for c in dead.social.cards.values()]
    return replace(state, entities={**state.entities, DEAD: with_social(dead, cards=cards)})


def _run(kind: str, *, friend: bool) -> ControlledRun:
    runs = run_with_control(
        lambda: _scene(kind, friend=friend),
        ticks=2, observe=lambda _: None,
        stage_treatment=lambda state: state, stage_control=_on_good_terms,
        check_setup=lambda state, arm: (state.entities[DEAD].social.cards[STRIKER].feeling < 0) == (arm == "treatment"),
    )
    assert runs.treatment.final_state.entities[DEAD].lifecycle.death_reason == "STARVATION"
    return runs


def _goods(items: Sequence[ItemStack]) -> "dict[str, int]":
    return dict(sum((Counter({s.item_id: s.quantity}) for s in items if s.item_id != MEAT), Counter()))


def _bag(state: AuthoritativeState, body_id: int) -> "tuple[int, dict[str, int]]":
    inventory = state.entities[body_id].inventory
    return inventory.gold, _goods(inventory.items)


def _corpse(state: AuthoritativeState) -> "tuple[int, dict[str, int]]":
    corpse = state.corpses[1000000 + DEAD]
    held = without_own_yield(corpse.items, state.entities[DEAD])
    del held[MEAT]
    return corpse.gold, dict(held)


def _world(state: AuthoritativeState) -> "tuple[int, dict[str, int]]":
    """(coin, goods) over every bag, corpse and tile."""
    goods: "Counter[str]" = Counter()
    for entity in state.entities.values():
        goods.update(_goods(entity.inventory.items))
    for corpse in state.corpses.values():
        held = without_own_yield(corpse.items, state.entities[corpse.original_entity_id])
        del held[MEAT]
        goods.update(held)
    for tile in state.ground_items.values():
        goods.update(Counter(s.item_id for s in tile.stack()))
    return total_coin(state), dict(goods)


@pytest.mark.parametrize("kind", ("human", "wolf"))
def test_the_friend_inherits_before_a_better_known_striker(kind: str) -> None:
    """The striker's card scores higher; only its low feeling keeps it out."""
    runs = _run(kind, friend=True)
    barred, liked = runs.treatment.final_state, runs.control.final_state

    assert barred.entities[DEAD].lifecycle.heir_entity_id == FRIEND
    assert _bag(barred, FRIEND) == ESTATE and _bag(barred, STRIKER) == NOTHING and _bag(barred, DEAD) == NOTHING and _corpse(barred) == NOTHING
    assert liked.entities[DEAD].lifecycle.heir_entity_id == STRIKER
    assert _bag(liked, STRIKER) == ESTATE and _bag(liked, FRIEND) == NOTHING
    assert _world(barred) == _world(runs.treatment.initial_state)


@pytest.mark.parametrize("kind", ("human", "wolf"))
def test_with_only_the_striker_alive_the_goods_stay_with_the_body(kind: str) -> None:
    """No heir is set, and the coin and goods are on the corpse, each counted once."""
    runs = _run(kind, friend=False)
    barred, liked = runs.treatment.final_state, runs.control.final_state

    assert barred.entities[DEAD].lifecycle.heir_entity_id is None
    assert _corpse(barred) == ESTATE and _bag(barred, DEAD) == NOTHING and _bag(barred, STRIKER) == NOTHING
    assert _world(barred) == _world(runs.treatment.initial_state)
    assert liked.entities[DEAD].lifecycle.heir_entity_id == STRIKER
    assert _bag(liked, STRIKER) == ESTATE and _corpse(liked) == NOTHING
