"""Attack and defence hold fractions from the derivation on (TCK-20261229-ATTACK-AND-DEFENCE-HOLD-FRACTIONS)."""
from __future__ import annotations

import pickle
from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from src.api.presenters.state_presenter import StatePresenter
from src.content.attribute_uses import attribute_uses
from src.core.builder import V2EntityBuilder
from src.core.derived_stats import attribute_stat_terms
from src.core.enums import Faction
from src.core.skills import SkillCategory
from src.core.state import AttributeComponent, AuthoritativeState, CombatComponent, WoundState
from src.engine.blow_numbers import attack_of
from src.engine.combat import CombatResolutionSystem
from src.engine.rpg_depth import SkillScalingService
from src.observability.hit_events import combat_entity_snapshot
from src.systems.world_systems.generator import EntityGenerator
from tests.helpers.no_born_traits import nobody_born_with_a_trait  # noqa: F401  (a fixture)

_PROFILES = Path(__file__).resolve().parents[3] / "data" / "content"


def _stat_profiles() -> list[tuple[float, float]]:
    """Every (atk, def) pair a stat profile in content declares."""
    found: set[tuple[float, float]] = set()

    def walk(node: object) -> None:
        if isinstance(node, dict):
            defence = node.get("def", node.get("def_stat"))
            if isinstance(node.get("atk"), (int, float)) and isinstance(defence, (int, float)):
                found.add((node["atk"], defence))
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    for path in sorted(_PROFILES.rglob("*.yaml")):
        walk(yaml.safe_load(path.read_text()))
    return sorted(found)


def _derived(combat: CombatComponent, attributes: AttributeComponent, **kwargs: object) -> dict:
    return SkillScalingService.get_effective_stats(
        attributes, base_hp=combat.base_hp, base_atk=combat.base_atk, base_def=combat.base_def, **kwargs
    )


def _spawned(atk: float, defence: float, strength: int = 5, vitality: int = 5):
    return (V2EntityBuilder(1)
            .attributes(strength=strength, vitality=vitality)
            .combat(atk=atk, def_stat=defence)
            .spawn_combat_stats_are_final(attribute_uses())
            .build())


def _fighter(eid: int, position: tuple[int, int], faction: Faction, *, atk: float, defence: float):
    return (V2EntityBuilder(eid).kind("ACTOR").location(*position).identity(faction=faction)
            .attributes(strength=0, vitality=0)
            .combat(hp=1000, max_hp=1000, atk=atk, def_stat=defence, readiness=100.0, attack_range=10)
            .build())


@pytest.mark.parametrize(("strength", "term"), [(5, 2.5), (6, 3.0), (7, 3.5)])
def test_a_point_of_strength_is_half_a_point_of_attack(strength: int, term: float) -> None:
    assert attribute_stat_terms(AttributeComponent(strength=strength), attribute_uses())[1] == term
    assert _derived(CombatComponent(), AttributeComponent(strength=strength))["atk"] == 10.0 + term


@pytest.mark.parametrize(("vitality", "defence"), [(5, 6.5), (6, 6.8), (7, 7.1), (8, 7.4), (9, 7.7)])
def test_a_point_of_vitality_is_three_tenths_of_defence(vitality: int, defence: float) -> None:
    assert _derived(CombatComponent(), AttributeComponent(vitality=vitality))["def_stat"] == defence


def test_every_profile_comes_back_exactly_after_a_derivation_at_every_height() -> None:
    profiles = _stat_profiles()
    assert profiles
    missed = []
    for atk, defence in profiles:
        for point in range(1, 100):
            body = _spawned(atk, defence, strength=point, vitality=point)
            out = _derived(body.combat, body.attributes)
            if repr((out["atk"], out["def_stat"])) != repr((body.combat.atk, body.combat.def_stat)) or (body.combat.atk, body.combat.def_stat) != (atk, defence):
                missed.append((atk, defence, point, out["atk"], out["def_stat"]))
    assert missed == []


@pytest.mark.parametrize("final_stats", [True, False])
def test_a_built_body_holds_floats_and_hashes_the_same_after_a_derivation(final_stats: bool) -> None:
    builder = V2EntityBuilder(1).combat(atk=15, def_stat=4)
    if final_stats:
        builder = builder.spawn_combat_stats_are_final(attribute_uses())
    combat = builder.build().combat
    assert [type(v) for v in (combat.atk, combat.def_stat, combat.base_atk, combat.base_def)] == [float] * 4
    if final_stats:
        out = _derived(combat, AttributeComponent())
        again = replace(combat, atk=out["atk"], def_stat=out["def_stat"])
        assert repr(again.to_canonical_dict()) == repr(combat.to_canonical_dict())


def test_wounds_take_whole_points_from_a_fractional_number_and_leave_at_least_one() -> None:
    wound = WoundState(id="w1", kind="SLASH", severity=1.0, tick_inflicted=0, atk_penalty=3, def_penalty=2)
    out = SkillScalingService.get_effective_stats(AttributeComponent(strength=5, vitality=6), wounds=[wound])
    assert (out["atk"], out["def_stat"]) == (9.5, 4.8)
    floor = SkillScalingService.get_effective_stats(AttributeComponent(strength=1, vitality=1), wounds=[wound], base_atk=0.0, base_def=0.0)
    assert (floor["atk"], floor["def_stat"]) == (1.0, 1.0)
    assert [type(floor["atk"]), type(floor["def_stat"])] == [float, float]


@pytest.mark.usefixtures("nobody_born_with_a_trait")
def test_a_generated_body_keeps_the_fraction_of_its_tier() -> None:
    goblin = EntityGenerator(seed=42).spawn_goblin((0, 0), AuthoritativeState(tick=0, seed=42), difficulty_tier=2)
    assert (goblin.combat.atk, goblin.combat.def_stat) == (10.4, 2.4)


def test_a_splash_strikes_with_exactly_half_the_attack() -> None:
    caster = _fighter(1, (0, 0), Faction.HERO_GUILD, atk=15, defence=0)
    primary = _fighter(2, (1, 0), Faction.MONSTER_HORDE, atk=10, defence=0)
    other = _fighter(3, (2, 0), Faction.MONSTER_HORDE, atk=10, defence=5)
    state = AuthoritativeState(tick=1, seed=1, entities={1: caster, 2: primary, 3: other})
    hit = CombatResolutionSystem.resolve_aoe_attack(caster, (1, 0), 1, state, defender=primary)[3]
    assert hit.damage_taken == 3  # 7.5 against 5 is 3.04; a splash cut to 7 would deal 2


def test_a_magic_skill_keeps_its_fraction() -> None:
    body = V2EntityBuilder(1).kind("ACTOR").attributes(intelligence=3).build()
    assert attack_of(body, SkillCategory.MAGICAL) == 9.5  # 8 + 3 x 0.5, not cut to a whole number


@pytest.mark.parametrize(("atk", "defence", "damage"), [(4.9, 0.0, 4), (1.2, 40.0, 1)])
def test_the_damage_alone_is_cut_down_and_is_at_least_one(atk: float, defence: float, damage: int) -> None:
    out = CombatResolutionSystem.damage_from(atk, defence)
    assert (type(out), out) == (int, damage)  # 4.9 against 0 is 4.07


@pytest.mark.parametrize(("held", "shown"), [(12.5, 12.5), (12.25, 12.2), (13.0, 13.0)])
def test_the_page_and_the_hit_report_show_one_decimal_at_most(held: float, shown: float) -> None:
    body = _fighter(1, (0, 0), Faction.HERO_GUILD, atk=held, defence=held)
    page = StatePresenter.present_entity(body)["combat"]
    report = combat_entity_snapshot(body)
    assert (page["atk"], page["def"]) == (shown, shown)
    assert (report["atk"], report["def_stat"]) == (shown, shown)
    assert body.combat.atk == held  # the body keeps the full number


def test_a_save_with_whole_numbers_loads_and_derives_fractions() -> None:
    old = CombatComponent(atk=12, def_stat=4, base_atk=10, base_def=3)
    loaded = pickle.loads(pickle.dumps(old))
    assert (loaded.atk, loaded.def_stat) == (12, 4)
    body = replace(_fighter(1, (0, 0), Faction.HERO_GUILD, atk=1, defence=0), combat=loaded)
    assert CombatResolutionSystem.calculate_damage(body, body) == 6  # 12 against 4 is 6.86
    out = _derived(loaded, AttributeComponent(strength=5, vitality=5))
    assert (out["atk"], out["def_stat"]) == (12.5, 4.5)
