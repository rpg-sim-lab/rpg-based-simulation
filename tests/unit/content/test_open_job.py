"""The open jobs the role catalog declares, and the two writers that give a body one: a job change and coming of age (item 8 stage 8a)."""
from __future__ import annotations

import ast
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.content.life_stages import life_stages
from src.content.common_knowledge_seed import warmed_catalog
from src.content.open_job import open_job_of
from src.content.schema import OpenJobSettings, RoleDefinition
from src.content.validator import open_job_issues
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.core.state import AuthoritativeState, LifeStage
from src.core.updates import EntityUpdate, IdentityUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.intent.action_intent import ActionIntent, ActionIntentAdapter
from src.systems.lifecycle_systems.lifecycle import LifecycleSystem

DESTINATIONS = (EntityRole.SHOPKEEPER, EntityRole.WORKER, EntityRole.GUARD)


def _role(role_id: str, legacy: str, open_job: bool = True) -> RoleDefinition:
    return RoleDefinition(id=role_id, display_name=role_id, role_family="labor", legacy_engine_role=legacy, open_job=open_job,
                          job=OpenJobSettings(order=1, density=1.0, aptitude_attribute="strength", personality_trait="bravery") if open_job else None)


def _catalog(*roles: RoleDefinition) -> SimpleNamespace:
    return SimpleNamespace(roles={r.id: r for r in roles})


def _citizen(occupation="citizen", **identity):
    return V2EntityBuilder(1).kind("human").identity(role=EntityRole.CITIZEN, occupation=occupation, faction=Faction.TOWN_COUNCIL, **identity).build()


def _change(entity, target):
    ActionIntentAdapter.clear_traces()
    update = ActionIntentAdapter.execute(entity, ActionIntent(kind="CHANGE_OCCUPATION", actor_id=entity.id, target_id=target))
    return update, ActionIntentAdapter.get_traces()[-1].execution_result


def _applied(entity, updates):
    return ApplyPath.apply_generation(AuthoritativeState(tick=0, seed=1, entities={1: entity}), StateUpdate(entity_updates=updates)).entities[1]


def _come_of_age():
    child = V2EntityBuilder(1).kind("human").identity(role=EntityRole.CITIZEN, faction=Faction.TOWN_COUNCIL, life_stage=LifeStage.CHILD).lifecycle(age_ticks=life_stages("human").adult_ticks, max_age_ticks=99999999, parent_a_entity_id=8, parent_b_entity_id=9, birth_tick=1).build()
    state = AuthoritativeState(tick=100, seed=42, entities={1: child})
    return state, LifecycleSystem.resolve_lifecycle(state, StateUpdate())


# ---- the catalog ----

def test_exactly_three_roles_are_open_jobs_and_the_real_catalog_is_valid():
    assert {rid for rid, r in warmed_catalog().roles.items() if r.open_job} == {"shopkeeper", "worker", "guard"}
    assert open_job_issues(warmed_catalog()) == []


@pytest.mark.parametrize("legacy", DESTINATIONS)
def test_every_destination_has_an_open_job_that_declares_that_legacy_role(legacy):
    job = open_job_of(legacy)
    assert job.legacy_role == legacy == EntityRole[warmed_catalog().roles[job.role_id].legacy_engine_role]


@pytest.mark.parametrize("legacy", [EntityRole.HERO, EntityRole.MONSTER, EntityRole.CITIZEN, 99])
def test_a_legacy_role_with_no_open_job_gives_none(legacy):
    assert open_job_of(legacy) is None


def test_the_flag_decides_not_the_catalog_order():
    assert open_job_of(EntityRole.WORKER, _catalog(_role("first", "WORKER", False), _role("second", "WORKER"))).role_id == "second"


def test_two_open_jobs_for_one_legacy_role_are_an_error_and_neither_is_picked():
    catalog = _catalog(_role("a", "WORKER"), _role("b", "WORKER"), _role("c", "GUARD"))
    assert [(i.rule_id, i.severity, i.target_id) for i in open_job_issues(catalog)] == [("CAT-REL-021", "ERROR", "a"), ("CAT-REL-021", "ERROR", "b")]
    assert open_job_of(EntityRole.WORKER, catalog) is None


# ---- a job change ----

@pytest.mark.parametrize("legacy", DESTINATIONS)
def test_a_job_change_writes_the_occupation_and_the_legacy_role_it_declares(legacy):
    update, result = _change(_citizen(), f"role_{int(legacy)}")
    identity = update[1].identity
    assert result == "SUCCESS" and identity.role_set == legacy
    assert identity.role_set == EntityRole[warmed_catalog().roles[identity.occupation_set].legacy_engine_role]


def test_a_job_change_to_a_role_with_no_open_job_writes_neither_field():
    update, result = _change(_citizen(), f"role_{int(EntityRole.HERO)}")
    assert result == "FAILED_REQUIREMENTS: no_open_job_for_role"
    assert update[1].identity is None and update[1].readiness_delta == 0.0


@pytest.mark.parametrize("old", ["healer", "priest"])
def test_a_citizen_specialist_that_changes_job_takes_the_new_label_and_nothing_else(old):
    assert warmed_catalog().roles[old].legacy_engine_role == "CITIZEN"
    before = _citizen(old)
    update, _ = _change(before, f"role_{int(EntityRole.GUARD)}")
    after, role_only = (_applied(before, u) for u in (update, {1: EntityUpdate(entity_id=1, identity=IdentityUpdate(role_set=int(EntityRole.GUARD)))}))
    assert (after.identity.occupation, after.identity.role) == ("guard", EntityRole.GUARD)
    assert replace(after, identity=replace(after.identity, occupation=old)) == role_only, "the label is the only thing 8a adds to the role write"


# ---- coming of age ----

def test_coming_of_age_commits_the_occupation_and_the_legacy_role_it_declares():
    state, refined = _come_of_age()
    identity = ApplyPath.apply_generation(state, refined).entities[1].identity
    assert state.entities[1].identity.occupation is None and identity.life_stage == LifeStage.ADULT
    assert identity.role in DESTINATIONS and identity.occupation == open_job_of(identity.role).role_id


def test_coming_of_age_with_no_open_job_writes_neither_field_and_still_ages(monkeypatch):
    monkeypatch.setattr("src.systems.lifecycle_systems.lifecycle.open_job_of", lambda role: None)
    identity = _come_of_age()[1].entity_updates[1].identity
    assert identity.life_stage_set == LifeStage.ADULT
    assert identity.role_set is None and identity.occupation_set is None


# ---- no id in code ----

def test_every_occupation_write_in_src_comes_from_the_open_job():
    """`occupation_set` is built only from the looked-up job, never from a literal or an EntityRole name."""
    writes = {}
    for path in sorted(Path("src").rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.keyword) and node.arg == "occupation_set":
                writes.setdefault(path.as_posix(), []).append(ast.unparse(node.value))
    writes.pop("src/core/updates.py", None)  # `merge` carries the field
    assert writes == {"src/engine/intent/action_intent.py": ["job.role_id"], "src/systems/lifecycle_systems/lifecycle.py": ["job.role_id"]}
