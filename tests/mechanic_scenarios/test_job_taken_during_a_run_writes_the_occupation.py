"""A body that takes up work during a run carries that work as its occupation, through the real Kernel (item 8 stage 8a).

TCK-20261222-M1-ITEM-8-STAGE-8A-A-JOB-CHANGE-WRITES-THE-OCCUPATION. Scenario: a small hand-built TOWN region (no wildlife spawns in it), so nothing competes with the job.
The two ways a body takes up work are both staged: a citizen walks to an open job, and a child with a birth record comes of age.

Expectations (written before the first run):
- a citizen fit only for one job, with that job open, ends with that job's role AND its label in the same commit; the label is never ahead of or behind the role;
- the same citizen with the job already held by someone else keeps both its role and its label;
- a child a tick or two below adult age becomes an adult with a job's role and that job's label, both written in the tick it comes of age;
- the party role read from the label follows the new work: a guard is a TANK, a worker is SUPPORT.
"""
from __future__ import annotations

import pytest

from src.content.life_stages import life_stages
from src.core.life_span import stage_for
from src.content.open_job import open_job_of
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.core.state import AuthoritativeState, LifeStage, RegionState
from src.systems.social_systems.party_composition import (
    PartyCompositionScorer,
    PartyRole,
)
from tests.helpers.scenario import run_scenario

BODY, HOLDER = 1, 2
ADULT_AGE = life_stages("human").adult_ticks
JOBS = (EntityRole.SHOPKEEPER, EntityRole.WORKER, EntityRole.GUARD)
PARTY_ROLE = {EntityRole.WORKER: PartyRole.SUPPORT, EntityRole.GUARD: PartyRole.TANK}
FLAGS = {"no_frame_pacing": True, "no_replay": True}
# The aptitudes below the bar (5) for every job but the wanted one, so the vacancy decides and not the order the jobs are looked at.
FIT_ONLY_FOR = {EntityRole.WORKER: {"charisma": 1, "strength": 1}, EntityRole.GUARD: {"charisma": 1, "endurance": 1}}


def _town(*bodies):
    region = RegionState(id="town", name="Town", bounds=(0, 0, 20, 20), kind="TOWN")
    return AuthoritativeState(tick=0, seed=42, world_time=0, entities={b.id: b for b in bodies}, regions={"town": region})


def _person(eid, role, occupation):
    return V2EntityBuilder(eid).kind("human").location(5.0, 5.0).identity(role=role, faction=Faction.TOWN_COUNCIL, occupation=occupation).combat(readiness=100.0)


def _work(state):
    identity = state.entities[BODY].identity
    return identity.role, identity.occupation


def _citizen_run(job, ticks, *others):
    citizen = _person(BODY, EntityRole.CITIZEN, "citizen").attributes(**FIT_ONLY_FOR[job]).build()
    return run_scenario(_town(citizen, *others), ticks=ticks, observe=_work, trace=_work, flags=FLAGS, until=lambda s: _work(s)[0] != EntityRole.CITIZEN)


@pytest.mark.parametrize("job", [EntityRole.WORKER, EntityRole.GUARD])
def test_an_open_job_gives_the_citizen_that_takes_it_the_role_and_the_label_together(job):
    run = _citizen_run(job, 200)
    assert run.first_tick is not None, "the citizen never took the open job"
    assert run.observed == (job, open_job_of(job).role_id)
    assert set(run.trace[:-1]) == {(EntityRole.CITIZEN, "citizen")}, "neither field moved before the job was taken"
    before, after = (PartyCompositionScorer.infer_party_role(s.entities[BODY]) for s in (run.initial_state, run.final_state))
    assert (before, after) == (PartyRole.SUPPORT, PARTY_ROLE[job])


def test_a_citizen_whose_only_fitting_job_is_taken_keeps_its_role_and_its_label():
    holder = _person(HOLDER, EntityRole.GUARD, "guard").build()
    run = _citizen_run(EntityRole.GUARD, 200, holder)
    assert run.first_tick is None and set(run.trace) == {(EntityRole.CITIZEN, "citizen")}


def test_a_newborn_with_no_occupation_yet_may_take_an_open_job():
    newborn = _person(BODY, EntityRole.CITIZEN, None).attributes(**FIT_ONLY_FOR[EntityRole.WORKER]).build()
    run = run_scenario(_town(newborn), ticks=200, observe=_work, flags=FLAGS, until=lambda s: _work(s)[1] is not None)
    assert run.observed == (EntityRole.WORKER, "worker")


def test_a_child_that_comes_of_age_is_given_the_role_and_the_label_of_its_first_job_in_that_tick():
    child = (_person(BODY, EntityRole.CITIZEN, None).identity(life_stage=LifeStage.CHILD)
             .lifecycle(active=True, age_ticks=ADULT_AGE - 2, parent_a_entity_id=8, parent_b_entity_id=9).build())
    assert stage_for(child.lifecycle.age_ticks, life_stages("human")) == LifeStage.CHILD, "staged below adult age"
    run = run_scenario(_town(child), ticks=6, observe=_work, flags=FLAGS,
                       trace=lambda s: (s.entities[BODY].identity.life_stage, *_work(s)), until=lambda s: s.entities[BODY].identity.life_stage == LifeStage.ADULT)
    assert run.first_tick is not None and run.ticks > 1, "it was a child for at least one whole tick, then came of age"
    assert set(run.trace[:-1]) == {(LifeStage.CHILD, EntityRole.CITIZEN, None)}
    role, occupation = run.observed
    assert role in JOBS and occupation == open_job_of(role).role_id
