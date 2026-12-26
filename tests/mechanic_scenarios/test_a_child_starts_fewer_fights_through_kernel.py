"""TCK-20261225-THE-CHILD-AND-ELDER-STAGE-MULTIPLIERS-NAME-GOALS-THAT-DO-NOT-EXIST: a child does not start a fight an equal adult starts, and a child
that is hit still answers.

START: two bodies alone on open ground by day, 5 tiles apart, no blow yet. The other body has no readiness and regains none, so only the subject can
start anything. A townsperson faces a goblin it believes its equal, and a goblin faces a townsperson it believes its equal. Bravery 0, stamina full.
MAIN      the subject is a child, or (townsperson only) an elder: nobody has struck.
CONTROL 1 the same subject as an adult: it has struck.
CONTROL 2 the same child with the CHILD factor at 1: it has struck, so the data row is what holds it back.
HIT       a lizardfolk beside the body has just hit it. With a way out the child runs; walled in it strikes back. An adult does the same.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace
from typing import Iterator

import pytest

import src.engine.decision.motive as motive_module
from src.content.schema import COMMON_KNOWLEDGE_DANGER_LEVELS
from src.content_semantics.faction import get_faction_semantics_service
from src.core.builder import V2EntityBuilder
from src.core.self_model import LearnedRating
from src.core.species import species_of
from src.core.state import AuthoritativeState, EntityState, LifeStage, RegionState
from src.engine.decision.danger_reading import read_danger
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.scenario import ControlledRun, run_with_control
from tests.mechanic_scenarios.test_a_cornered_body_answers_a_hit_from_beyond_its_reach_through_kernel import (
    LIZARDFOLK_ID,
    OPEN,
    SUBJECT_ID,
    _scene,
)

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("scenario")]

START = 117  # just before the bodies' goal pass
TICKS = 60   # more than one goal pass, and time to walk 5 tiles and strike
ANSWER_TICKS = 15
FOE, SUBJECT = 1, 2
APART = 5    # inside the distance a contextual enemy is one, outside the distance a stronger body is near

# (subject, its atk and hp), (the other, its atk and hp), the band gap the subject must believe
PAIRS = {
    "person_and_goblin": (("human", "town_council", 10, 100), ("goblin", "goblin_warband", 10, 100), lambda gap: gap == 0),
    "goblin_and_person": (("goblin", "goblin_warband", 10, 100), ("human", "town_council", 10, 100), lambda gap: gap == 0),
}


def _body(eid: int, who: tuple[str, str, int, int], x: float) -> EntityState:
    species, faction_id, atk, hp = who
    bucket = get_faction_semantics_service().get_legacy_faction_bucket(faction_id)
    body = (V2EntityBuilder(eid).kind(species).location(x, 20.0).identity(faction=bucket, properties={"species_id": species, "faction_id": faction_id})
            .lifecycle(active=True).inventory(gold=0).combat(hp=hp, max_hp=hp, atk=atk, attack_range=1, alive=True, readiness=100.0).build())
    return replace(body, identity=replace(body.identity, personality=replace(body.identity.personality, bravery=0.0)))


def _of_stage(state: AuthoritativeState, body_id: int, stage: LifeStage) -> AuthoritativeState:
    body = state.entities[body_id]
    return replace(state, entities={**state.entities, body_id: replace(body, identity=replace(body.identity, life_stage=stage))})


def _meeting(pair: str) -> AuthoritativeState:
    """The two bodies, with the subject's belief about the other's kind set to the first danger level that gives the pair's band gap."""
    who, other, believed = PAIRS[pair]
    foe = _body(FOE, other, 20.0 + APART)
    foe = replace(foe, combat=replace(foe.combat, readiness=0.0, readiness_speed=0.0))
    field = RegionState(id="field", name="Field", bounds=(0, 0, 60, 60))
    for level in COMMON_KNOWLEDGE_DANGER_LEVELS:
        subject = _body(SUBJECT, who, 20.0)
        rating = LearnedRating("danger", species_of(foe), "hurt_by", START, level)
        subject = replace(subject, self_model=subject.self_model.with_learned({rating.key: rating}))
        state = AuthoritativeState(tick=START, seed=42, entities={FOE: foe, SUBJECT: subject}, world_time=DAY_WORLD_TIME, regions={field.id: field})
        gaps = [t.band_gap for t in read_danger(subject, state).threats]
        if len(gaps) == 1 and believed(gaps[0]):
            return state
    raise AssertionError(f"no danger level gives {pair} the band gap the scene needs")


def _has_struck(state: AuthoritativeState) -> bool:
    """Whether the subject has landed a blow on the other body."""
    return SUBJECT in state.entities[FOE].combat.last_hit_attackers or state.entities[FOE].combat.hp < state.entities[FOE].combat.max_hp


def _starting(pair: str, stage: LifeStage = LifeStage.CHILD, **kwargs) -> ControlledRun:
    return run_with_control(
        lambda: _meeting(pair), ticks=TICKS, observe=_has_struck, seed=42,
        stage_treatment=lambda state: _of_stage(state, SUBJECT, stage),
        check_setup=lambda state, arm: not _has_struck(state), **kwargs)


@contextmanager
def _children_not_held_back() -> Iterator[None]:
    rules = motive_module.decision_settings()
    open_to_children = replace(rules, engage_motive_life_stage_factor={"CHILD": 1.0, "ADULT": 1.0, "ELDER": 1.0})
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(motive_module, "decision_settings", lambda: open_to_children)
        yield


@pytest.mark.parametrize("pair", list(PAIRS))
def test_a_child_does_not_start_the_fight_an_adult_starts(pair: str) -> None:
    run = _starting(pair, stage_control=lambda state: _of_stage(state, SUBJECT, LifeStage.ADULT))
    assert run.control.observed, "the adult never struck, so the scene shows nothing"
    assert not run.treatment.observed
    assert run.treatment.final_state.entities[SUBJECT].identity.life_stage is LifeStage.CHILD


def test_an_elder_does_not_start_the_fight_an_adult_starts() -> None:
    run = _starting("person_and_goblin", LifeStage.ELDER, stage_control=lambda state: _of_stage(state, SUBJECT, LifeStage.ADULT))
    assert run.control.observed, "the adult never struck, so the scene shows nothing"
    assert not run.treatment.observed
    assert run.treatment.final_state.entities[SUBJECT].identity.life_stage is LifeStage.ELDER


@pytest.mark.parametrize("pair", list(PAIRS))
def test_it_is_the_life_stage_factor_that_holds_the_child_back(pair: str) -> None:
    run = _starting(pair, control_rule_off=_children_not_held_back)
    assert run.control.observed, "with the factor at 1 the child still did not strike: something else holds it back"
    assert not run.treatment.observed


def _hit(kind: str, *, walls: bool) -> ControlledRun:
    """The cornered test's scene, a melee lizardfolk beside the body that has just hit it: a child and, as the control, an adult."""
    return run_with_control(
        lambda: _scene(kind, OPEN, gap=1, reach=1, walls=walls), ticks=ANSWER_TICKS,
        observe=lambda state: (state.entities[SUBJECT_ID].navigation.position, state.entities[LIZARDFOLK_ID].combat.hp),
        stage_treatment=lambda state: _of_stage(state, SUBJECT_ID, LifeStage.CHILD),
        stage_control=lambda state: _of_stage(state, SUBJECT_ID, LifeStage.ADULT),
        check_setup=lambda state, arm: state.entities[SUBJECT_ID].combat.last_hit_attackers == (LIZARDFOLK_ID,))


@pytest.mark.parametrize("kind", ["human", "wolf"])
def test_a_hit_child_with_a_way_out_runs(kind: str) -> None:
    run = _hit(kind, walls=False)
    for arm in (run.treatment, run.control):
        position, _ = arm.observed
        assert position[0] > OPEN[0], f"it did not get away from the lizardfolk to its west: {position}"


@pytest.mark.parametrize("kind", ["human", "wolf"])
def test_a_hit_child_that_is_walled_in_strikes_back(kind: str) -> None:
    run = _hit(kind, walls=True)
    for arm in (run.treatment, run.control):
        position, attacker_hp = arm.observed
        assert position == OPEN
        assert attacker_hp < arm.initial_state.entities[LIZARDFOLK_ID].combat.hp, "it stood still"
