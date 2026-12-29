"""The levelling values live in data (TCK-20261203-THE-XP-CURVE-KILL-GRANTS-AND-LEVEL-UP-GAINS-LIVE-IN-DATA, levelling step 1; owner #1045 7367991071).

The XP curve, the kill XP grants and the level-up gains moved from src literals into data/content/progression/progression_settings.yaml with no value change.
These tests pin the data to the literals the code held on main 848448ed3, check that a catalog without the record raises naming the file, and move each reader with a changed record.
"""
from __future__ import annotations

import shutil
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
import yaml
from pydantic import ValidationError

import src.content.common_knowledge_seed as seed
from src.content.progression_settings import (
    PROGRESSION_SETTINGS_FILE,
    PROGRESSION_SETTINGS_ID,
    ProgressionSettingsError,
    progression_settings,
)
from src.content.repository import CatalogRepository
from src.content.schema import ProgressionSettingsDefinition
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.core.state import AuthoritativeState
from src.core.updates import EntityUpdate, IdentityUpdate, StateUpdate
from src.engine.combat import CombatResolutionSystem
from src.engine.evolution import EvolutionSystem
from src.progression.combat_xp import kill_xp
from src.progression.leveling import LevelingService

REAL = Path("data/content")
FILE = "progression/progression_settings.yaml"


@pytest.fixture(scope="module")
def catalog():
    repo = CatalogRepository(str(REAL))
    repo.load_all()
    return repo


def _record(catalog) -> ProgressionSettingsDefinition:
    return catalog.progression_settings[PROGRESSION_SETTINGS_ID]


class _Proxy:
    """The real catalog with only the progression settings record swapped."""

    def __init__(self, real, record):
        self._real = real
        self.progression_settings = {PROGRESSION_SETTINGS_ID: record}

    def __getattr__(self, name):
        return getattr(self._real, name)


@pytest.fixture
def changed(catalog, monkeypatch):
    """Install a warmed catalog whose record differs from data in every value, and return that record."""
    values = _record(catalog).model_dump()
    values.update(
        xp_curve_base=200, xp_curve_exponent=1.5, xp_required_at_level_zero=7,
        # levelling step 2 (owner #1045 7373111350 B): the retired kill keys give way to the combat XP keys
        fight_xp_base=6, fight_quiet_ticks=31, fight_xp_max_opponents=2, kill_xp_bonus=13, level_factor_min=0.5, level_factor_max=4.0,
        band_weight={"small": 1.0, "medium": 2.0, "large": 4.0}, band_factor_min=0.2, band_factor_max=4.0, level_up_bravery_weight=0.2,
        attribute_gain_per_level={"vitality": 6, "strength": 4, "endurance": 9},
        skill_unlocks={2: ["changed_skill"]},
    )
    record = ProgressionSettingsDefinition(**values)
    proxy = _Proxy(catalog, record)
    monkeypatch.setattr(seed, "_warm_catalog_provider", lambda: proxy)
    return record


def test_the_data_values_equal_todays_literals(catalog):
    # The literals on main 848448ed3: leveling.py:11-19 (curve), :50-54 (unlocks), :64 (AP); combat_rewards.py:37/44/53/61/94 (10/20/0/10);
    # combat.py:472/537 (x 10); evolution.py:96 (AP 5), :99-100 (+5 at every 5th level), :109-111 (5/5/2 x aptitude), :114 (HP +20).
    s = progression_settings(catalog)
    assert (s.xp_curve_base, s.xp_curve_exponent, s.xp_required_at_level_zero) == (100, 1.5, 100)
    # levelling step 2 (owner #1045 7373111350 B): the combat XP keys replace the retired kill keys; fight-XP shape values (owner #1045 7407486804; levelling step 3's were 25, 40, 3, 50)
    assert (s.fight_xp_base, s.fight_quiet_ticks, s.fight_xp_max_opponents, s.kill_xp_bonus) == (40, 40, 3, 8)
    assert dict(s.band_weight) == {"small": 1.0, "medium": 1.5, "large": 2.25}
    assert s.level_up_bravery_weight == 0.6
    assert dict(s.attribute_gain_per_level) == {"vitality": 5, "strength": 5, "endurance": 2}
    assert dict(s.skill_unlocks) == {2: ("power_strike",), 5: ("swift_reflexes",), 10: ("fireball",)}
    assert (s.largest_stamina_base, s.largest_stamina_per_endurance, s.largest_stamina_counted_from) == (100, 5, 5)


def test_a_catalog_without_the_record_raises_naming_the_file():
    with pytest.raises(ProgressionSettingsError, match="data/content/progression/progression_settings.yaml"):
        progression_settings(SimpleNamespace(progression_settings={}))
    with pytest.raises(ProgressionSettingsError, match="data/content/progression/progression_settings.yaml"):
        progression_settings(SimpleNamespace())
    assert PROGRESSION_SETTINGS_FILE == "data/content/progression/progression_settings.yaml"


def test_a_mock_catalog_raises_instead_of_reading_a_mock_value():
    with pytest.raises(ProgressionSettingsError, match="progression_settings.yaml"):
        progression_settings(MagicMock())


@pytest.mark.parametrize("bad", [
    {"xp_curve_base": None}, {"xp_curve_base": 0}, {"xp_curve_exponent": 0.0}, {"level_up_bravery_weight": -0.1}, {"level_up_bravery_weight": 1.1},
    {"band_weight": {"small": 1.0, "medium": 1.5}},
    {"band_weight": {"small": 1.0, "medium": -1.5, "large": 2.25}},
    {"level_factor_min": 3.5, "level_factor_max": 3.0},
    {"attribute_gain_per_level": {"vitality": 5, "strength": 5}},
    {"attribute_gain_per_level": {"vitality": 5, "strength": -5, "endurance": 2}},
    {"skill_unlocks": {0: ["power_strike"]}}, {"skill_unlocks": {2: [""]}},
])
def test_the_schema_refuses_a_missing_or_out_of_range_field(catalog, bad):
    values = _record(catalog).model_dump()
    for key, value in bad.items():
        if value is None:
            values.pop(key)
        else:
            values[key] = value
    with pytest.raises(ValidationError):
        ProgressionSettingsDefinition(**values)


def test_the_curve_matches_the_formula_for_levels_0_to_99():
    for level in range(1, 100):
        assert LevelingService.get_xp_required(level) == int(100 * (level ** 1.5))
    assert LevelingService.get_xp_required(0) == 100
    assert LevelingService.get_xp_required(-3) == 100


def test_changing_a_value_changes_the_catalog_fingerprint(tmp_path):
    def load(name, **values):
        root = tmp_path / name
        shutil.copytree(REAL, root, ignore=shutil.ignore_patterns("world_modules", "simulation_scenarios"))
        path = root / FILE
        records = yaml.safe_load(path.read_text())
        records[0].update(values)
        path.write_text(yaml.safe_dump(records))
        repo = CatalogRepository(str(root))
        repo.load_all()
        return repo

    a, a_again, b = load("a"), load("a_again"), load("b", xp_curve_base=150)
    assert a.fingerprint == a_again.fingerprint
    assert a.fingerprint != b.fingerprint
    assert progression_settings(b).xp_curve_base == 150


def _body(entity_id, *, role, faction, level=1, points=0, hp=100, x=0.0):
    return (V2EntityBuilder(entity_id).kind("goblin").location(x, 0.0)
            .identity(role=role, faction=faction, evolution_level=level, evolution_points=points)
            .aptitude(vit_apt=1.0, str_apt=1.0, end_apt=1.0)
            .combat(hp=hp, max_hp=100, atk=20, def_stat=5, attack_range=1, alive=True, readiness=100.0)
            .lifecycle(active=True).build())


def test_the_curve_and_the_skill_table_follow_the_record(changed):
    assert LevelingService.get_xp_required(4) == int(200 * (4 ** 1.5))
    assert LevelingService.get_xp_required(0) == 7
    assert LevelingService.get_unlocked_skills(2) == ["changed_skill"]
    assert LevelingService.get_unlocked_skills(5) == []


def _evaluate(entity, xp):
    state = AuthoritativeState(tick=0, seed=1, entities={entity.id: entity})
    update = StateUpdate(entity_updates={entity.id: EntityUpdate(entity_id=entity.id, identity=IdentityUpdate(evolution_points_delta=xp))})
    return EvolutionSystem.evaluate(state, update).entity_updates[entity.id]


def test_evolution_follows_the_record(changed):
    # Two levels (1 -> 3): the changed curve needs 200 then int(200 * 2 ** 1.5) = 565.
    xp = 200 + int(200 * (2 ** 1.5))
    hero = _evaluate(_body(1, role=EntityRole.HERO, faction=Faction.HERO_GUILD), xp)
    assert hero.identity.evolution_level_set == 3
    assert hero.identity.unspent_ap_delta == 0
    # the body is a goblin (medium wits) of bravery 0: strength = round half up(4 x (1 - 0.2)) = 3, vitality = 6 + 4 - 3 = 7
    assert (hero.attributes.vitality_delta, hero.attributes.strength_delta, hero.attributes.endurance_delta) == (2 * 7, 2 * 3, 2 * 9)
    assert list(hero.identity.learned_skills) == ["changed_skill"]
    assert hero.combat.hp_delta == 0   # a level writes no health of its own (divergence 2.323)
    monster = _evaluate(_body(2, role=EntityRole.MONSTER, faction=Faction.MONSTER_HORDE), xp)
    attrs = monster.attributes
    assert (attrs.vitality_delta, attrs.strength_delta, attrs.endurance_delta) == (2 * 7, 2 * 3, 2 * 9)
    assert monster.combat.hp_delta == 0


def test_the_kill_bonus_follows_the_record(changed):
    # levelling step 2 (owner #1045 7373111350 B; replaces "the reward classification follows the record", whose XP multiplier is gone):
    # kill_xp reads kill_xp_bonus, the level clamp and the band weights from the record.
    goblin = _body(1, role=EntityRole.HERO, faction=Faction.HERO_GUILD)
    assert kill_xp(goblin, _body(2, role=EntityRole.MONSTER, faction=Faction.MONSTER_HORDE, level=5)).amount == 13 * 4   # min(5/1, 4.0) x small/small
    orc = V2EntityBuilder(3).kind("orc").identity(evolution_level=1).location(1.0, 0.0).build()
    assert kill_xp(goblin, orc).amount == 13 * 4                                                                         # level 1 x large/small 4.0


def test_the_kill_transfer_follows_the_record(changed):
    # levelling step 2 (owner #1045 7373111350 B): 39 is now kill_xp_bonus 13 x min(3/1, 4.0) x goblin/goblin 1, in place of the retired per-victim-level key
    attacker = _body(1, role=EntityRole.HERO, faction=Faction.HERO_GUILD)
    defender = _body(2, role=EntityRole.MONSTER, faction=Faction.MONSTER_HORDE, level=3, hp=1, x=1.0)
    state = AuthoritativeState(tick=1, seed=1, entities={1: attacker, 2: defender})
    updates = CombatResolutionSystem.resolve_aoe_attack(attacker, (1.0, 0.0), 0, state, defender=defender)
    xp_transfers = [t for t in updates[1].resource_transfers if t.transfer_kind == "KILL_REWARD" and t.xp_reward]
    assert [t.xp_reward for t in xp_transfers] == [3 * 13]
