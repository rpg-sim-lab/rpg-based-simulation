"""Attack and defence hold fractions from the derivation on (TCK-20261229-ATTACK-AND-DEFENCE-HOLD-FRACTIONS)."""
from __future__ import annotations

import pickle
from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from src.core.builder import V2EntityBuilder
from src.core.derived_stats import attribute_stat_terms
from src.core.state import AttributeComponent, CombatComponent, WoundState
from src.engine.rpg_depth import SkillScalingService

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
            .spawn_combat_stats_are_final()
            .build())


@pytest.mark.parametrize(("strength", "term"), [(5, 2.5), (6, 3.0), (7, 3.5)])
def test_a_point_of_strength_is_half_a_point_of_attack(strength: int, term: float) -> None:
    assert attribute_stat_terms(AttributeComponent(strength=strength))[1] == term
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
            if (out["atk"], out["def_stat"]) != (body.combat.atk, body.combat.def_stat) or (body.combat.atk, body.combat.def_stat) != (atk, defence):
                missed.append((atk, defence, point, out["atk"], out["def_stat"]))
    assert missed == []


@pytest.mark.parametrize("final_stats", [True, False])
def test_a_built_body_holds_floats_and_hashes_the_same_after_a_derivation(final_stats: bool) -> None:
    builder = V2EntityBuilder(1).combat(atk=15, def_stat=4)
    if final_stats:
        builder = builder.spawn_combat_stats_are_final()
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


def test_a_save_with_whole_numbers_loads_and_derives_fractions() -> None:
    old = CombatComponent(atk=12, def_stat=4, base_atk=10, base_def=3)
    loaded = pickle.loads(pickle.dumps(old))
    assert (loaded.atk, loaded.def_stat) == (12, 4)
    out = _derived(loaded, AttributeComponent(strength=5, vitality=5))
    assert (out["atk"], out["def_stat"]) == (12.5, 4.5)
