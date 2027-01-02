"""A birth trait's share on a stat (TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR): taken once, on the finished sum, before wounds."""
from __future__ import annotations

import ast
from pathlib import Path
from typing import Any, Dict, Tuple

import pytest

from src.content.attribute_uses import attribute_uses
from src.content.progression_settings import progression_settings
from src.content.repository import CatalogRepository
from src.content_semantics.birth_talent import trait_shares, with_birth_gift
from src.core.birth_gift import BirthGift, UnknownBirthTraitError
from src.core.builder import V2EntityBuilder
from src.core.derived_stats import whole_health, with_shares, without_float_noise
from src.core.models.inventory import EquipSlot
from src.core.state import AuthoritativeState, EntityState, EquipmentComponent
from src.core.updates import AttributeUpdate, EntityUpdate, StateUpdate
from src.domains.campaigns.survivor_rebuild import _recomputed_combat
from src.engine.apply import ApplyPath
from src.engine.rpg_depth import SkillScalingService

pytestmark = [pytest.mark.domain("progression"), pytest.mark.level("unit")]

TRAITS = ("strong_arms", "thick_hide", "thin_skin", "big_frame")
SWORD = EquipmentComponent(slots={EquipSlot.MAIN_HAND: "iron_sword"})


def _body(traits: Tuple[str, ...], profile: Any = None, uses: Any = None) -> EntityState:
    builder = V2EntityBuilder(1).kind("human").location(0.0, 0.0).attributes(strength=9, agility=7, vitality=11, endurance=8)
    numbers = {"max_hp": 87, "atk": 13, "def_stat": 7} if profile is None else {"max_hp": profile.max_hp, "atk": profile.atk, "def_stat": profile.def_stat}
    body = builder.combat(hp=numbers["max_hp"], **numbers).spawn_combat_stats_are_final(uses or attribute_uses()).build()
    return with_birth_gift(body, BirthGift("common", traits))


def _stats(body: EntityState) -> Tuple[int, float, float]:
    return body.combat.max_hp, body.combat.atk, body.combat.def_stat


def _derived(body: EntityState, equipment: Any = None, **kwargs: Any) -> Dict[str, Any]:
    combat = body.combat
    return SkillScalingService.get_effective_stats(
        body.attributes, equipment, base_hp=combat.base_hp, base_atk=combat.base_atk, base_def=combat.base_def, base_evasion=combat.base_evasion,
        shares=trait_shares(body.lifecycle.birth_gift), **kwargs)


def _recalculated(body: EntityState, times: int) -> EntityState:
    for _ in range(times):
        update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, attributes=AttributeUpdate(strength_delta=0))})
        body = ApplyPath.apply_generation(AuthoritativeState(tick=1, seed=1, entities={1: body}), update).entities[1]
    return body


def test_a_body_with_no_trait_has_no_share() -> None:
    assert trait_shares(None) == trait_shares(BirthGift("common")) == ()


def test_an_unknown_trait_is_refused() -> None:
    with pytest.raises(UnknownBirthTraitError, match="wings"):
        trait_shares(BirthGift("common", ("wings",)))


def test_the_shares_of_the_rows() -> None:
    assert trait_shares(BirthGift("common", ("strong_arms", "thick_hide", "big_frame"))) == (
        ("physical_attack", 0.10), ("physical_defence", 0.25), ("largest_health", 0.15))


def test_small_numbers() -> None:
    assert with_shares({"def_stat": 0.0}, [("physical_defence", 0.25)])["def_stat"] == 0.0
    assert with_shares({"def_stat": 0.0}, [("physical_defence", -0.25)])["def_stat"] == 0.0
    assert with_shares({"def_stat": 2.0}, [("physical_defence", -0.25)])["def_stat"] == 1.5
    low = with_shares({"atk": 1.0, "max_hp": 1}, [("physical_attack", -0.9), ("largest_health", -0.9)])
    assert (low["atk"], whole_health(low["max_hp"])) == (1.0, 1)
    assert (whole_health(10 * 1.15), whole_health(100 * 1.15), whole_health(3 * 1.15)) == (12, 115, 3)


def test_two_shares_on_one_stat_are_refused_and_the_given_stats_stay() -> None:
    stats = {"def_stat": 4.0}
    with pytest.raises(ValueError, match="two shares"):
        with_shares(stats, [("physical_defence", 0.25), ("physical_defence", -0.25)])
    with_shares(stats, [("physical_defence", 0.25)])
    assert stats == {"def_stat": 4.0}


@pytest.mark.parametrize("trait", TRAITS)
def test_at_birth_every_stat_profile_equals_a_recalculation(trait: str) -> None:
    repo = CatalogRepository(str(Path("data/content")))
    repo.load_all(strict=True)
    assert repo.stats_profiles
    for profile in repo.stats_profiles.values():
        born = _body((trait,), profile, attribute_uses(repo))
        derived = _derived(born)
        assert (derived["max_hp"], derived["atk"], derived["def_stat"]) == _stats(born), profile.id


def test_a_share_on_health_starts_full_and_any_other_keeps_the_health() -> None:
    assert (_body(("big_frame",)).combat.hp, _body(("big_frame",)).combat.max_hp) == (100, 100)
    assert _body(("strong_arms",)).combat.hp == 87
    plain, born = _body(()), _body(("big_frame", "strong_arms"))
    assert (born.combat.base_hp, born.combat.base_atk, born.combat.base_def) == (plain.combat.base_hp, plain.combat.base_atk, plain.combat.base_def)


@pytest.mark.parametrize("trait", TRAITS)
def test_ten_recalculations_change_nothing(trait: str) -> None:
    born = _body((trait,))
    assert _stats(_recalculated(born, 10)) == _stats(born)


def test_the_share_acts_on_the_weapon_too_and_gear_off_gives_the_stat_back() -> None:
    plain, born = _body(()), _body(("strong_arms",))
    armed = _derived(plain, SWORD)["atk"]
    assert armed > plain.combat.atk
    assert _derived(born, SWORD)["atk"] == round(armed * 1.1, 6)
    assert _derived(born)["atk"] == born.combat.atk


def test_with_a_class_breakthrough_the_share_acts_once_on_the_larger_sum() -> None:
    plain, born = _body(()), _body(("strong_arms",))
    gifted = _derived(plain, active_breakthroughs={"titan_grip"})["atk"]
    assert gifted > plain.combat.atk
    assert _derived(born, active_breakthroughs={"titan_grip"})["atk"] == round(gifted * 1.1, 6)


@pytest.mark.parametrize("trait", TRAITS)
def test_a_rebuilt_survivor_carries_the_share_once(trait: str) -> None:
    plain, born = _body(()), _body((trait,))
    # The rebuild starts from the default bases, so the twin's rebuild is the sum the share is taken on.
    base = _recomputed_combat(plain, plain.equipment)
    want = with_shares(
        {"max_hp": base.max_hp, "atk": base.atk, "def_stat": base.def_stat},
        trait_shares(born.lifecycle.birth_gift),
    )
    combat = _recomputed_combat(born, born.equipment)
    assert (combat.max_hp, combat.atk, combat.def_stat) == (
        whole_health(want["max_hp"]),
        without_float_noise(want["atk"]),
        without_float_noise(want["def_stat"]),
    )


@pytest.mark.parametrize(("trait", "score"), [("strong_arms", 123), ("thin_skin", 108)])
def test_the_potential_adds_the_score_of_each_trait(trait: str, score: int) -> None:
    from src.content_semantics.birth_talent import potential

    species = _catalog_species("human")
    assert potential(species, BirthGift("gifted", (trait,)), progression_settings()) == score


def _catalog_species(kind: str) -> Any:
    from src.content.common_knowledge_seed import warmed_catalog

    return warmed_catalog().get_species(kind)


def test_every_derivation_in_the_game_says_which_shares_it_takes():
    """``shares`` has a default for the tests of other rules; in ``src`` a call that leaves it out would drop a body's traits without a word."""
    calls, silent = 0, []
    for path in sorted(Path("src").rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "get_effective_stats":
                calls += 1
                silent += [] if any(word.arg == "shares" for word in node.keywords) else [f"{path}:{node.lineno}"]
    assert calls and not silent, silent
