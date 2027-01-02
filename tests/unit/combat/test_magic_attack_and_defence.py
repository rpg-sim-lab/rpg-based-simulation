"""Magic has its own attack and defence (TCK-20261229-MAGIC-HAS-ITS-OWN-ATTACK-AND-DEFENCE): a magic blow starts from intelligence and meets spirit; strength, weapons, vitality and armour
do not enter it. Magic attack 8 + 0.5 a point of intelligence, magic defence 2 + 0.3 a point of spirit."""
import dataclasses
import shutil
from pathlib import Path

import pytest
import yaml

import src.content.attribute_uses as uses_reader
import src.content.blow_settings as settings_reader
from src.content.repository import CatalogRepository
from src.content.settings_schema import BlowSettingsError, SkillElementError
from src.content.skills import skill_row
from src.core.skills import SkillCategory
from src.core.state import EquipSlot
from src.engine.blow_choice import Blow, choose_blow, hardest_blow
from src.engine.blow_numbers import attack_of, defence_against
from src.engine.combat import CombatResolutionSystem
from src.engine.domain.skill_actions import SkillActions
from src.engine.rpg_depth import SkillScalingService
from tests.helpers.entities import make_entity, make_state
from tests.helpers.swing import landed

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

MAGIC, PHYSICAL = SkillCategory.MAGICAL, SkillCategory.PHYSICAL
ME, FOE = 1, 2
REAL = Path("data/content")


def _me(*learned, atk=12, strength=5, intelligence=5, class_id=None, breakthroughs=(), weapon=None):
    body = make_entity(ME, kind="human", pos=(0.0, 0.0), atk=atk, attack_range=1, readiness=100.0, hp=100, max_hp=100, strength=strength, intelligence=intelligence,
                       class_id=class_id, properties={"faction_id": "town_council", "archetype_id": "adventurer_hero"})
    identity = dataclasses.replace(body.identity, learned_skills=frozenset(learned), active_breakthroughs=frozenset(breakthroughs))
    equipment = body.equipment if weapon is None else dataclasses.replace(body.equipment, slots={EquipSlot.MAIN_HAND: weapon})
    return dataclasses.replace(body, identity=identity, equipment=equipment)


def _foe(defence=0, spirit=5, vitality=5, class_id=None, armour=None, breakthroughs=()):
    body = make_entity(FOE, kind="goblin", pos=(1.0, 0.0), atk=5, def_stat=defence, attack_range=1, hp=1000, max_hp=1000, spirit=spirit, vitality=vitality, class_id=class_id,
                       properties={"faction_id": "goblin_warband", "archetype_id": "goblin_raider"})
    identity = dataclasses.replace(body.identity, active_breakthroughs=frozenset(breakthroughs))
    equipment = body.equipment if armour is None else dataclasses.replace(body.equipment, slots={EquipSlot.TORSO: armour})
    return dataclasses.replace(body, identity=identity, equipment=equipment)


def _state(me, foe):
    return make_state(entities=[me, foe], tick=100, seed=1, world_time=1200)


def _strike(me, foe, skill_id):
    """The SKILL action of ``me`` at ``foe``: (the victim's update, the attacker's update)."""
    state = _state(me, foe)
    updates = landed(SkillActions.execute_skill(me, {"skill_id": skill_id, "target_id": FOE}, 100, context=state), state)
    return updates[FOE], updates[ME]


def _fireball_damage(me, foe):
    return _strike(me, foe, "fireball")[0].combat.damage_taken


def test_a_physical_blow_takes_the_stored_numbers_and_a_magic_one_works_out_its_own() -> None:
    me, foe = _me(atk=12), _foe(defence=7)
    assert (attack_of(me, PHYSICAL), defence_against(foe, PHYSICAL)) == (12, 7)
    assert (attack_of(me, MAGIC), defence_against(foe, MAGIC)) == (10.5, 3.5)  # 8 + 5 x 0.5, 2 + 5 x 0.3


def test_a_beginners_fireball_does_15_to_an_ordinary_body() -> None:
    assert _fireball_damage(_me("fireball"), _foe()) == 15  # 10.5 x 2 = 21 against 3.5: 21 x 21 / (21 + 7 + 1)


def test_strength_and_a_sword_change_a_fireball_by_nothing() -> None:
    strong = _me("fireball", atk=47, strength=55, weapon="iron_sword")
    assert attack_of(strong, MAGIC) == 10.5
    assert _fireball_damage(strong, _foe()) == 15


def test_armour_and_vitality_change_the_magic_defence_by_nothing() -> None:
    armoured = _foe(defence=60, vitality=55, armour="leather_armor")
    assert defence_against(armoured, MAGIC) == 3.5
    assert _fireball_damage(_me("fireball"), armoured) == 15


def test_each_point_of_intelligence_and_of_spirit_moves_its_number() -> None:
    assert attack_of(_me(intelligence=6), MAGIC) - attack_of(_me(), MAGIC) == pytest.approx(0.5)
    assert defence_against(_foe(spirit=6), MAGIC) - defence_against(_foe(), MAGIC) == pytest.approx(0.3)


def test_a_class_and_a_breakthrough_that_give_the_attribute_count() -> None:
    assert attack_of(_me(class_id="MAGE_ARCHMAGE"), MAGIC) == 12.5  # intelligence 5 + 4
    assert defence_against(_foe(class_id="MAGE_ARCHMAGE"), MAGIC) == pytest.approx(4.1)  # spirit 5 + 2
    assert defence_against(_foe(breakthroughs={"iron_will"}), MAGIC) == pytest.approx(4.1)  # spirit 5 + 2


def test_the_derived_stats_of_a_body_with_a_class_and_a_breakthrough_are_as_before() -> None:
    attributes = _me().attributes
    gifted = dataclasses.replace(attributes, strength=attributes.strength + 8, vitality=attributes.vitality + 2)  # Champion 4 + 2, Titan Grip 4
    with_gifts = SkillScalingService.get_effective_stats(attributes, class_id="WARRIOR_CHAMPION", active_breakthroughs={"titan_grip"})
    assert with_gifts == SkillScalingService.get_effective_stats(gifted)


def _content_with(tmp_path: Path, file: str, edit) -> Path:
    """A copy of the shipped content with ``edit`` applied to the records of ``file``."""
    root = tmp_path / "content"
    shutil.copytree(REAL, root, ignore=shutil.ignore_patterns("world_modules", "simulation_scenarios"))
    path = root / file
    records = yaml.safe_load(path.read_text())
    edit(records)
    path.write_text(yaml.safe_dump(records))
    return root


def _catalog(path: Path) -> CatalogRepository:
    repo = CatalogRepository(str(path))
    repo.load_all(strict=True)
    return repo


@pytest.mark.parametrize(("file", "edit", "damage"), [
    ("entities/stat_profiles.yaml", lambda records: [row.update(own_magic=13.0) for row in records], 24),  # a body of an archetype takes its profile's number: 15.5 x 2 = 31 against 3.5
    ("combat/blow_settings.yaml", lambda records: records[0].update(first_magic_defence=20.0), 6),  # 21 against 21.5
    ("progression/attribute_uses.yaml", lambda records: next(row for row in records[0]["uses"] if row["changes"] == "magic_attack").update(per_point=1.5), 24),  # 15.5 x 2 = 31 against 3.5
])
def test_another_first_number_or_amount_moves_the_damage(tmp_path, monkeypatch, file, edit, damage) -> None:
    changed = _catalog(_content_with(tmp_path, file, edit))
    assert changed.fingerprint != _catalog(REAL).fingerprint
    monkeypatch.setattr(uses_reader, "warmed_catalog", lambda: changed)
    monkeypatch.setattr(settings_reader, "warmed_catalog", lambda: changed)
    assert _fireball_damage(_me("fireball"), _foe()) == damage


def test_a_body_picks_fireball_against_armour_and_its_physical_blow_against_much_spirit() -> None:
    me = _me("fireball")
    armoured, spirited = _foe(defence=40), _foe(defence=4, spirit=90)
    assert choose_blow(_state(me, armoured), me, armoured).skill.id == "fireball"  # fireball 15 against plain 1
    assert choose_blow(_state(me, spirited), me, spirited).skill is None  # plain 6 against fireball 5


def test_a_tie_still_goes_to_the_plain_blow_then_to_the_lower_id() -> None:
    defences = {PHYSICAL: 4.0, MAGIC: 4.0}
    plain, fireball, strike = Blow(None, 20, 1), Blow(skill_row("fireball"), 20, 1), Blow(skill_row("power_strike"), 20, 1)
    assert hardest_blow([fireball, strike, plain], defences) is plain
    assert hardest_blow([strike, fireball], defences) is fireball


def _wear(skill_id):
    me = _me(skill_id, weapon="iron_sword")
    victim, attacker = _strike(me, _foe(armour="leather_armor"), skill_id)
    assert victim.combat.damage_taken > 0
    return attacker.equipment, victim.equipment


def test_a_magic_blow_wears_neither_the_weapon_nor_the_armour() -> None:
    assert _wear("fireball") == (None, None)


def test_a_physical_skill_wears_both_as_before() -> None:
    weapon, armour = _wear("power_strike")
    assert weapon.durability_delta == {EquipSlot.MAIN_HAND: -1.0}
    assert armour.durability_delta == {EquipSlot.TORSO: -0.5}


@pytest.mark.parametrize("atk", [1, 9, 12.5, 40])
@pytest.mark.parametrize("defence", [0, 4.2, 30])
@pytest.mark.parametrize("skill_id", ["power_strike", "HEAVY_STRIKE"])
def test_a_physical_skill_does_the_damage_it_did(atk, defence, skill_id) -> None:
    attack = atk * skill_row(skill_id).power
    expected = max(1, int(attack * (attack / (attack + defence * 2.0 + 1.0))))
    assert _strike(_me(skill_id, atk=atk), _foe(defence=defence), skill_id)[0].combat.damage_taken == expected
    plain = CombatResolutionSystem.resolve_attack(_me(atk=atk), _foe(defence=defence), _state(_me(atk=atk), _foe(defence=defence)))
    assert plain.damage_taken == max(1, int(atk * (atk / (atk + defence * 2.0 + 1.0))))


def _row(records, skill_id):
    return next(record for record in records if record["id"] == skill_id)


@pytest.mark.parametrize("strict", [True, False])
@pytest.mark.parametrize(("skill_id", "element", "message"), [
    ("power_strike", "fire", r"skills\.yaml: row 'power_strike': element 'fire' stands on a magical row only"),
    ("fireball", "steam", r"skills\.yaml: row 'fireball': unknown element 'steam'"),
])
def test_a_wrong_element_stops_the_load(tmp_path, skill_id, element, message, strict) -> None:
    repo = CatalogRepository(str(_content_with(tmp_path, "progression/skills.yaml", lambda records: _row(records, skill_id).update(element=element))))
    with pytest.raises(SkillElementError, match=message):
        repo.load_all(strict=strict)


@pytest.mark.parametrize("strict", [True, False])
def test_a_missing_number_stops_the_load_naming_the_file(tmp_path, strict) -> None:
    repo = CatalogRepository(str(_content_with(tmp_path, "combat/blow_settings.yaml", lambda records: records[0].pop("first_magic_defence"))))
    with pytest.raises(BlowSettingsError, match=r"(?s)data/content/combat/blow_settings\.yaml.*first_magic_defence"):
        repo.load_all(strict=strict)


def test_a_missing_file_names_itself_when_a_magic_blow_asks(tmp_path) -> None:
    root = _content_with(tmp_path, "combat/blow_settings.yaml", lambda records: None)
    (root / "combat/blow_settings.yaml").unlink()
    with pytest.raises(BlowSettingsError, match="data/content/combat/blow_settings.yaml"):
        settings_reader.blow_settings(_catalog(root))
