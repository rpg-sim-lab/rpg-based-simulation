"""What a skill requires of a body: the form of a requirement, its one check, and the refusals at load (TCK-20261227-SKILLS-BY-NATURE-AND-NEED)."""
import dataclasses
import shutil
from pathlib import Path

import pytest
import yaml

from src.content.repository import CatalogRepository
from src.content.requirements import LearnerFacts, body_facts, meets
from src.content.settings_schema import BodyRequirement
from src.content.skill_checks import SkillUnlockError
from src.content.skills import skill_row
from src.core.classes import CLASS_REGISTRY
from src.core.state import AttributeComponent

REAL = Path("data/content")
FILE = "progression/skills.yaml"


def _facts(traits=(), strength=5, skills=(), wits=None):
    return LearnerFacts(traits=frozenset(traits), attributes={"strength": strength}, skills=frozenset(skills), wits=wits)


@pytest.mark.parametrize("requirement, met, unmet", [
    ({"trait": "strong_jaws"}, _facts(traits={"strong_jaws"}), _facts(traits={"humanoid"})),
    ({"attribute": "strength", "at_least": 8}, _facts(strength=8), _facts(strength=7)),
    ({"skill": "power_strike"}, _facts(skills={"power_strike"}), _facts()),
    ({"wits": "medium"}, _facts(wits="medium"), _facts(wits="small")),
    ({"wits": "medium"}, _facts(wits="large"), _facts(wits=None)),
], ids=["trait", "attribute", "skill", "wits", "wits_band_above_and_undeclared"])
def test_each_word_is_met_and_not_met(requirement, met, unmet):
    requires = (BodyRequirement(**requirement),)
    assert meets(requires, met) and not meets(requires, unmet)


def test_a_list_needs_every_entry_and_an_empty_list_is_met():
    both = (BodyRequirement(wits="medium"), BodyRequirement(attribute="strength", at_least=8))
    assert meets(both, _facts(wits="medium", strength=8))
    assert not meets(both, _facts(wits="medium", strength=7)) and not meets(both, _facts(wits="small", strength=8))
    assert meets((), _facts())


@pytest.mark.parametrize("bad", [
    {}, {"trait": "a", "wits": "medium"}, {"trait": "a", "at_least": 3}, {"attribute": "strength"}, {"at_least": 3}, {"wits": "huge"}, {"role": "hero"}, {"kind": "goblin"},
])
def test_a_requirement_that_is_not_one_word_is_refused(bad):
    with pytest.raises(ValueError):
        BodyRequirement(**bad)


def test_a_body_has_its_species_its_body_models_and_its_own_traits():
    repo = _shipped()
    species = repo.get_species("goblin")
    facts = body_facts("goblin", {"own_trait"}, AttributeComponent(), {"fireball"}, repo)
    assert {"own_trait", *species.natural_traits, *repo.get_body_model(species.body_model).traits} == set(facts.traits)
    assert (facts.wits, facts.attributes["strength"], facts.skills) == ("medium", 5, frozenset({"fireball"}))
    unknown = body_facts("no_such_kind", (), AttributeComponent(), (), repo)
    assert (unknown.wits, unknown.traits) == (None, frozenset())


def _shipped(root=REAL):
    repo = CatalogRepository(str(root))
    repo.load_all(strict=True)
    return repo


def _content_requiring(tmp_path, requires):
    """A copy of the shipped content where Power Strike requires `requires`."""
    root = tmp_path / "content"
    shutil.copytree(REAL, root, ignore=shutil.ignore_patterns("world_modules", "simulation_scenarios"))
    path = root / FILE
    records = yaml.safe_load(path.read_text())
    assert records[0]["id"] == "power_strike"
    records[0]["requires"] = requires
    path.write_text(yaml.safe_dump(records))
    return root


@pytest.mark.parametrize("requirement, problem", [
    ({"trait": "no_such_trait"}, "requires trait 'no_such_trait'"),
    ({"attribute": "luck", "at_least": 3}, "requires attribute 'luck'"),
    ({"skill": "no_such_skill"}, "requires skill 'no_such_skill'"),
    ({"skill": "power_strike"}, "requires itself"),
])
def test_a_row_requiring_what_nothing_declares_is_refused_naming_the_file_and_row(tmp_path, requirement, problem):
    with pytest.raises(SkillUnlockError, match=f"progression/skills.yaml: skill 'power_strike' {problem}"):
        _shipped(_content_requiring(tmp_path, [requirement]))


def test_a_skill_takes_another_requirement_by_editing_data(tmp_path):
    changed = _shipped(_content_requiring(tmp_path, [{"trait": "small_body"}]))
    goblin = body_facts("goblin", (), AttributeComponent(), (), changed)
    troll = body_facts("troll", (), AttributeComponent(), (), changed)
    assert meets(skill_row("power_strike", changed).requires, goblin) and not meets(skill_row("power_strike", changed).requires, troll)


def test_the_shipped_rows_require_what_the_table_says():
    repo = _shipped()
    rows = {key: [need.model_dump(exclude_none=True) for need in skill_row(key, repo).requires] for key in repo.skills}
    assert rows == {
        "power_strike": [{"wits": "medium"}, {"attribute": "strength", "at_least": 7}],
        "swift_reflexes": [{"wits": "medium"}],
        "fireball": [{"wits": "medium"}, {"trait": "magic_sensitive"}],
        "HEAVY_STRIKE": [{"trait": "heavy_arms"}],
        "bite": [{"trait": "strong_jaws"}],
        "arcane_burst": [{"trait": "spiritual"}],
    }


@pytest.mark.parametrize("kind", ["human", "goblin"])
def test_fireball_asks_a_body_of_medium_wits_for_a_feeling_for_magic_too(kind):
    repo = _shipped()
    requires = skill_row("fireball", repo).requires
    assert not meets(requires, body_facts(kind, (), AttributeComponent(), (), repo))
    assert meets(requires, body_facts(kind, {"magic_sensitive"}, AttributeComponent(), (), repo))


def test_no_trait_of_the_catalogue_is_a_word_another_reader_of_a_bodys_traits_looks_for():
    """A founder now carries catalogue traits, so none may change what another reader sees: the hiring appraisal, the leveling bonus and the quest
    capability match (which lowercases a trait and compares it with the verb of an objective)."""
    ids = set(_shipped().traits)
    assert not ids & {"CAUTIOUS", "LOYAL", "GREEDY", "Tough", "Strong"}
    assert not {i.split(":")[0].lower() for i in ids} & {"fetch", "eliminate"}


def test_skills_that_wait_for_each_other_are_refused(tmp_path):
    root = _content_requiring(tmp_path, [{"skill": "fireball"}])
    path = root / FILE
    records = yaml.safe_load(path.read_text())
    next(row for row in records if row["id"] == "fireball")["requires"] = [{"skill": "power_strike"}]
    path.write_text(yaml.safe_dump(records))
    with pytest.raises(SkillUnlockError, match=r"skills \['fireball', 'power_strike'\] require each other"):
        _shipped(root)


def test_a_class_that_starts_with_an_undeclared_skill_is_refused(monkeypatch):
    class_id, definition = next(iter(CLASS_REGISTRY.items()))
    monkeypatch.setitem(CLASS_REGISTRY, class_id, dataclasses.replace(definition, starting_skills=["no_such_skill"]))
    with pytest.raises(SkillUnlockError, match="starts with skill 'no_such_skill'"):
        _shipped()
