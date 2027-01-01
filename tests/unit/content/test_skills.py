"""The skills are a catalog family (data/content/progression/skills.yaml): schema-validated, part of the catalog fingerprint, and the one home of what a skill is."""
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from src.content.repository import CatalogRepository
from src.content.skill_checks import SkillUnlockError
from src.content.skills import SkillRow, SkillsError, active_skill, skill_row
from src.core.skills import SkillCategory, SkillEffect
from src.core.state import AttributeComponent
from src.progression.leveling import LevelingService

REAL = Path("data/content")
FILE = "progression/skills.yaml"


def _content_copy(tmp_path, name):
    root = tmp_path / name
    shutil.copytree(REAL, root, ignore=shutil.ignore_patterns("world_modules", "simulation_scenarios"))
    return root


def _content_with(tmp_path, name, *, duplicate=False, **values):
    """A copy of the shipped content with the first skill row changed."""
    root = _content_copy(tmp_path, name)
    path = root / FILE
    records = yaml.safe_load(path.read_text())
    records[0].update(values)
    if duplicate:
        records.append(dict(records[0]))
    path.write_text(yaml.safe_dump(records))
    return root


def _shipped():
    repo = CatalogRepository(str(REAL))
    repo.load_all(strict=True)
    return repo


def test_the_shipped_rows_carry_todays_numbers():
    repo = _shipped()
    blow, physical, magical = SkillEffect.BLOW, SkillCategory.PHYSICAL, SkillCategory.MAGICAL
    numbers = {key: (row.effect, row.category, row.power, row.cost, row.cooldown, row.range) for key, row in ((key, skill_row(key, repo)) for key in repo.skills)}
    assert numbers == {
        "power_strike": (blow, physical, 1.5, 10, 60, 1),
        "HEAVY_STRIKE": (blow, physical, 2.0, 15, 60, 1),
        "bite": (blow, physical, 1.5, 10, 60, 1),
        "arcane_burst": (blow, magical, 2.0, 10, 60, 2),
        "fireball": (blow, magical, 2.0, 25, 60, 1),
        "swift_reflexes": (SkillEffect.EVASION, physical, 0.05, 0, 0, 1),
    }


def test_changing_a_value_changes_the_catalog_fingerprint(tmp_path):
    changed = CatalogRepository(str(_content_with(tmp_path, "c", power=1.75)))
    changed.load_all(strict=True)
    assert skill_row("power_strike", changed).power == 1.75
    assert changed.fingerprint != _shipped().fingerprint


@pytest.mark.parametrize("values", [{"effect": "teleport"}, {"category": "psychic"}, {"power": 0}, {"cost": -1}, {"cooldown": -1}, {"range": 0}, {"colour": "red"}])
def test_a_bad_row_is_refused_naming_the_file(tmp_path, values):
    with pytest.raises(ValueError, match="progression/skills.yaml"):
        CatalogRepository(str(_content_with(tmp_path, "bad", **values))).load_all(strict=True)


def test_a_doubled_id_is_refused(tmp_path):
    with pytest.raises(ValueError, match="Duplicate IDs.*power_strike"):
        CatalogRepository(str(_content_with(tmp_path, "twice", duplicate=True))).load_all(strict=True)


def test_an_unlock_that_names_no_skill_is_refused(tmp_path):
    with pytest.raises(SkillUnlockError, match="level 2 unlock names skill 'power_strike'.*progression/skills.yaml"):
        CatalogRepository(str(_content_with(tmp_path, "renamed", id="other_strike"))).load_all(strict=True)


def test_a_missing_skills_file_is_named(tmp_path):
    root = _content_copy(tmp_path, "gone")
    (root / FILE).unlink()
    with pytest.raises(SkillUnlockError, match="progression/skills.yaml"):
        CatalogRepository(str(root)).load_all(strict=True)


def test_an_unknown_id_is_none_and_the_evasion_skill_is_no_active_skill():
    repo = _shipped()
    assert skill_row("no_such_skill", repo) is None and active_skill("no_such_skill", repo) is None
    assert skill_row("swift_reflexes", repo) is not None and active_skill("swift_reflexes", repo) is None
    assert active_skill("fireball", repo) is skill_row("fireball", repo)


def test_rows_are_bound_once_per_catalog():
    repo, other = _shipped(), _shipped()
    first = skill_row("fireball", repo)
    assert isinstance(first, SkillRow) and skill_row("fireball", repo) is first
    assert skill_row("fireball", other) is not first


def test_a_catalog_with_no_rows_raises_naming_the_file():
    with pytest.raises(SkillsError, match="progression/skills.yaml"):
        skill_row("fireball", SimpleNamespace(skills={}))


def _row(skill_id, effect, power):
    return SkillRow(skill_id, skill_id, "text", effect, SkillCategory.PHYSICAL, power, 0, 0, 1)


def _evasion(monkeypatch, rows, learned):
    monkeypatch.setattr("src.content.blow_settings.skill_row",{row.id: row for row in rows}.get)
    return LevelingService.recalculate_combat_stats(AttributeComponent(), learned_skills=learned)["evasion"]


def test_no_second_table_is_left_in_the_code():
    left = sorted(str(path) for path in Path("src").rglob("*.py") if "SKILL_REGISTRY" in path.read_text(encoding="utf-8"))
    assert not left


def test_the_effect_decides_the_evasion_and_not_the_id(monkeypatch):
    rows = [_row("quiet_step", SkillEffect.EVASION, 0.25), _row("swift_reflexes", SkillEffect.BLOW, 0.5)]
    none = _evasion(monkeypatch, rows, set())
    assert _evasion(monkeypatch, rows, {"quiet_step"}) == pytest.approx(none + 0.25)
    assert _evasion(monkeypatch, rows, {"swift_reflexes"}) == none


def test_evasion_rows_add_in_id_order_whatever_order_the_set_has(monkeypatch):
    rows = [_row("a", SkillEffect.EVASION, 0.01), _row("b", SkillEffect.EVASION, 0.02), _row("c", SkillEffect.EVASION, 0.03)]  # under the limit of the chance
    base = _evasion(monkeypatch, rows, set())
    first = _evasion(monkeypatch, rows, ["c", "b", "a"])
    assert first == _evasion(monkeypatch, rows, ["b", "c", "a"])
    assert first == pytest.approx(base + 0.06)
