"""A birth trait changes one stat by its share (TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR).

Real kernel, default flags, seed 42. Of a human and of a wolf, the same body with the same number is run twice, once born with a trait
and once without. Each kills the body beside it, gains a level and has its stats worked out again. The two differ in exactly that stat,
by the share of the sum before wounds: what a wound takes off comes off after the share, and a healed body is back at the full share.
The strong-armed twin does more damage in one blow. Control: with the trait's share read as 0 the twins are the same.
"""
from __future__ import annotations

import dataclasses
import math
from typing import Any, Tuple

import pytest

from src.content.progression_settings import progression_settings
from src.content_semantics.birth_talent import with_birth_gift
from src.core.birth_gift import BirthGift
from src.core.state import AuthoritativeState, EntityState, TaskComponent, WoundState
from tests.helpers.entities import make_entity, make_state
from tests.helpers.graze import with_graze_chance
from tests.helpers.scenario import run_scenario

pytestmark = [pytest.mark.domain("progression"), pytest.mark.level("scenario"), pytest.mark.usefixtures("blows_land_at_once")]

ME, TARGET = 1, 2
#: Kind: (the striker's side), (the struck body's kind and side), hunger (a wolf strikes because it is hungry and the body beside it is food).
SIDES = {"human": (("town_council", "village_worker"), ("orc", "orc_clan", "orc_brute"), 0.0),
         "wolf": (("wild_beast_pack", "hungry_wolf"), ("human", "town_council", "village_worker"), 85.0)}
#: Trait: the combat field it changes, its share.
TRAITS = {"strong_arms": ("atk", 0.10), "thick_hide": ("def_stat", 0.25), "thin_skin": ("def_stat", -0.25), "big_frame": ("max_hp", 0.15)}
#: What follows from the stat: a level-up fills the larger health, and the record of the open fight holds the larger damage dealt.
FOLLOWS = {"max_hp": {"hp"}, "atk": {"fight_record"}}
WOUND = WoundState(id="w", kind="cut", severity=0.5, tick_inflicted=1, atk_penalty=3.0, def_penalty=1.0, max_hp_penalty=10.0)
PENALTY = {"atk": 3.0, "def_stat": 1.0, "max_hp": 10}


def _scene(kind: str, traits: Tuple[str, ...], *, wounds: Tuple[WoundState, ...] = (), level_up: bool = True, target_hp: int = 1, idle: bool = False) -> AuthoritativeState:
    (faction, archetype), (other_kind, other_faction, other_archetype), hunger = SIDES[kind]
    body = make_entity(ME, kind=kind, pos=(0.0, 0.0), hp=100, max_hp=100, atk=50, def_stat=0, readiness=100, attack_range=1,
                       hunger=hunger, sleep_debt=0.0, properties={"faction_id": faction, "archetype_id": archetype})
    body = dataclasses.replace(
        body,
        identity=dataclasses.replace(body.identity, evolution_level=1, evolution_points=99 if level_up else 0),
        combat=dataclasses.replace(body.combat, wounds=wounds),
        task=TaskComponent() if idle else TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": TARGET}),
    )
    body = with_birth_gift(body, BirthGift("common", traits))
    other = make_entity(TARGET, kind=other_kind, pos=(1.0, 0.0), hp=target_hp, max_hp=1000, atk=1, def_stat=0, readiness=0, hunger=0.0, sleep_debt=0.0,
                        properties={"faction_id": other_faction, "archetype_id": other_archetype})
    return make_state(entities=[body, with_graze_chance(other)], tick=20, seed=42, world_time=1200)


def _levelled(kind: str, traits: Tuple[str, ...], wounds: Tuple[WoundState, ...] = ()) -> EntityState:
    run = run_scenario(_scene(kind, traits, wounds=wounds), ticks=1, observe=lambda s: None, seed=42)
    body = run.final_state.entities[ME]
    assert body.identity.evolution_level > 1, "the staged kill gave no level"
    return body


def _differing(one: EntityState, other: EntityState) -> set:
    return {f.name for f in dataclasses.fields(one.combat) if not f.name.startswith("_") and getattr(one.combat, f.name) != getattr(other.combat, f.name)}


def _with_share(plain: float, field: str, share: float) -> float:
    if field == "max_hp":
        return max(1, math.floor(round(plain * (1 + share), 6) + 0.5))
    return round(plain * (1 + share), 6)


@pytest.mark.parametrize("kind", sorted(SIDES))
@pytest.mark.parametrize("trait", sorted(TRAITS))
def test_the_twins_differ_in_one_stat_and_a_wound_is_not_multiplied(kind: str, trait: str) -> None:
    field, share = TRAITS[trait]
    plain, born = _levelled(kind, ()), _levelled(kind, (trait,))

    assert getattr(born.combat, field) == _with_share(getattr(plain.combat, field), field, share) != getattr(plain.combat, field)
    assert _differing(born, plain) == {field} | FOLLOWS.get(field, set())
    assert born.attributes == plain.attributes

    hurt_plain, hurt_born = _levelled(kind, (), (WOUND,)), _levelled(kind, (trait,), (WOUND,))
    assert hurt_plain.combat.wounds and hurt_born.combat.wounds, "setup: the wound is still there"
    assert getattr(hurt_plain.combat, field) == getattr(plain.combat, field) - PENALTY[field]
    assert getattr(hurt_born.combat, field) == getattr(born.combat, field) - PENALTY[field]


@pytest.mark.parametrize("kind", sorted(SIDES))
@pytest.mark.parametrize("trait", sorted(TRAITS))
def test_a_healed_body_is_back_at_the_full_share(kind: str, trait: str) -> None:
    field, _ = TRAITS[trait]
    almost = dataclasses.replace(WOUND, healed_ticks=10**6)

    def healed(traits: Tuple[str, ...]) -> EntityState:
        staged = _scene(kind, traits, wounds=(almost,), level_up=False, target_hp=1000, idle=True)
        run = run_scenario(staged, ticks=40, observe=lambda s: s.entities[ME], seed=42, until=lambda s: not s.entities[ME].combat.wounds)
        assert not run.observed.combat.wounds, "setup: the wound did not heal"
        return run.observed

    assert getattr(healed((trait,)).combat, field) == _with_share(getattr(healed(()).combat, field), field, TRAITS[trait][1])


@pytest.mark.parametrize("kind", sorted(SIDES))
def test_strong_arms_do_more_damage_in_one_blow(kind: str) -> None:
    def damage(traits: Tuple[str, ...]) -> int:
        run = run_scenario(_scene(kind, traits, level_up=False, target_hp=1000), ticks=1, observe=lambda s: None, seed=42)
        return 1000 - run.final_state.entities[TARGET].combat.hp

    plain = damage(())
    assert damage(("strong_arms",)) > plain > 0


@pytest.mark.parametrize("trait", sorted(TRAITS))
def test_control_with_a_share_of_0_the_twins_are_the_same(monkeypatch: pytest.MonkeyPatch, trait: str) -> None:
    def shareless(catalog: Any = None) -> Any:
        settings = progression_settings(catalog)
        return dataclasses.replace(settings, birth_traits=tuple(dataclasses.replace(row, share=0.0) for row in settings.birth_traits))

    monkeypatch.setattr("src.content_semantics.birth_talent.progression_settings", shareless)
    assert _differing(_levelled("human", (trait,)), _levelled("human", ())) == set()
