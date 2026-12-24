"""What a body's occupation says about it: jobs, who may take one, and how the role catalog is checked at load (item 6 stage R3c)."""
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from src.ai.job_eligibility import may_take_open_job
from src.content.common_knowledge_seed import warmed_catalog
from src.content.occupation_roles import job_filled_by, open_job_candidates
from src.content.repository import CatalogRepository
from src.content.schema import RoleDefinition
from src.content.validator import CatalogValidator, fills_job_issues
from src.core.enums import EntityRole
from src.core.state import IdentityComponent
from src.systems.world_systems.routine import RoutineService

_JOB = {"order": 1, "density": 1.0, "aptitude_attribute": "endurance", "personality_trait": "industry"}


def _role(**fields):
    return RoleDefinition(id="a", display_name="a", role_family="labor", legacy_engine_role="WORKER", **fields)


def test_the_open_jobs_and_their_values_are_the_ones_the_code_held():
    assert [(j.role_id, j.density, j.aptitude_attribute, j.personality_trait) for j in open_job_candidates()] == [
        ("shopkeeper", 0.5, "charisma", "greed"), ("worker", 1.0, "endurance", "industry"), ("guard", 0.5, "strength", "bravery")]


def test_only_the_citizen_occupation_declares_that_it_may_take_a_job():
    assert [rid for rid, r in warmed_catalog().roles.items() if r.may_take_open_job] == ["citizen"]


@pytest.mark.parametrize("occupation, role, allowed", [
    ("citizen", EntityRole.CITIZEN, True), ("healer", EntityRole.CITIZEN, False), ("priest", EntityRole.CITIZEN, False),
    (None, EntityRole.CITIZEN, True), (None, EntityRole.MONSTER, False), ("worker", EntityRole.CITIZEN, False), ("actor", EntityRole.CITIZEN, False),
])
def test_who_may_take_a_job(occupation, role, allowed):
    assert may_take_open_job(IdentityComponent(role=role, occupation=occupation)) is allowed


def test_every_fills_job_of_the_real_catalog_matches_the_legacy_role_of_its_job():
    """The head counts read occupations where they read role numbers: for every declared role the two agree."""
    roles = warmed_catalog().roles
    open_roles = {roles[job].legacy_engine_role for job in ("shopkeeper", "worker", "guard")}
    for role_id, role in roles.items():
        job = job_filled_by(IdentityComponent(role=EntityRole.CITIZEN, occupation=role_id))
        assert (job is not None) == (role.legacy_engine_role in open_roles), role_id
        assert job is None or roles[job].legacy_engine_role == role.legacy_engine_role, role_id


@pytest.mark.parametrize("fields", [
    {"open_job": True}, {"job": _JOB}, {"open_job": True, "job": {**_JOB, "aptitude_attribute": "luck"}},
    {"open_job": True, "job": {**_JOB, "density": 0}}, {"goal_utility_boosts": {"fishing": 1.0}},
])
def test_a_bad_job_declaration_is_refused_at_load(fields):
    with pytest.raises(ValidationError):
        _role(**fields)


def test_fills_job_must_name_an_open_job():
    roles = {"a": _role(fills_job="b"), "b": _role()}
    repo = SimpleNamespace(roles=roles, get_role=roles.get)
    assert [(i.rule_id, i.target_id) for i in fills_job_issues(repo)] == [("CAT-REL-022", "a")]
    assert fills_job_issues(warmed_catalog()) == []


def test_the_catalog_validator_reports_a_bad_fills_job_once():
    repo = CatalogRepository("data/content")
    repo.load_all()
    repo.roles["miner"] = repo.roles["miner"].model_copy(update={"fills_job": "citizen"})
    assert [(i.rule_id, i.target_id) for i in CatalogValidator(repo).validate() if i.rule_id == "CAT-REL-022"] == [("CAT-REL-022", "miner")]


@pytest.mark.parametrize("occupation, boost", [("worker", 15.0), ("miner", 15.0), ("guard", 0.0), (None, 0.0)])
def test_the_harvesting_boost_follows_the_occupation_not_the_role_number(occupation, boost):
    body = SimpleNamespace(identity=IdentityComponent(role=EntityRole.WORKER, occupation=occupation))
    assert RoutineService.get_role_utility_boost(body, "harvesting") == boost


def test_an_open_job_must_fill_itself():
    roles = {"a": _role(open_job=True, job=_JOB)}
    repo = SimpleNamespace(roles=roles, get_role=roles.get)
    assert [(i.rule_id, i.target_id) for i in fills_job_issues(repo)] == [("CAT-REL-022", "a")]
