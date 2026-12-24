"""A decisive blow teaches a species' danger through the real tick, under both executors (M1 item 2, TCK-20260913-NO-MECHANISM-RECORDS-PER-ENEMY-KIND-DANGER)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.cognition.common_knowledge import believed_danger_level
from src.config.profiles import PROD_SMALL
from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.state import AuthoritativeState, TaskComponent
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.power_judgement import PowerBasis, judge_power
from src.platform.rng import DeterministicRNG
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.kernel_pinning import PinnedNormalGovernor

pytestmark = pytest.mark.integration

WOLF, PERSON, STRANGER, TICKS = 1, 2, 3, 10


def _first_rating(concurrent: bool, person_hp: int):
    """Run the wolf's staged attack until a body learns; returns (the starting state, the state after that tick)."""
    wolf = (V2EntityBuilder(WOLF).kind("wolf").location(10.0, 10.0).identity(faction=Faction.MONSTER_HORDE)
            .combat(hp=40, max_hp=40, atk=25, def_stat=0, alive=True, readiness=100.0).lifecycle(active=True).build())
    wolf = replace(wolf, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": PERSON}))
    person = (V2EntityBuilder(PERSON).kind("human").location(11.0, 10.0).identity(faction=Faction.HERO_GUILD)
              .combat(hp=person_hp, max_hp=person_hp, atk=1, def_stat=0, alive=True, readiness=0.0).lifecycle(active=True).build())
    start = AuthoritativeState(tick=1, seed=42, entities={WOLF: wolf, PERSON: person}, world_time=DAY_WORLD_TIME)
    extra = {} if concurrent else {"executor": LocalSequentialExecutor()}  # none given: PROD_SMALL has workers, so the kernel builds the concurrent adapter
    kernel = Kernel(profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=start, rng=DeterministicRNG(42),
                    flags={"audit_mode": True, "no_frame_pacing": True}, governor=PinnedNormalGovernor(), **extra)
    try:
        for _ in range(TICKS):
            kernel.tick_once()
            if any(e.self_model.knowledge.learned for e in kernel.state.entities.values()):
                break
        return start, kernel.state
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("concurrent", [False, True], ids=["sequential", "concurrent"])
def test_a_kill_moves_the_killers_belief_down_and_the_judgement_reads_it(concurrent):
    start, after = _first_rating(concurrent, person_hp=20)
    before = believed_danger_level(start.entities[WOLF], "human")
    assert before >= 1, "non-vacuity: the wolf must believe people at or above its own band"
    rating = after.entities[WOLF].self_model.knowledge.learned["danger.human"]
    assert rating.outcome == "killed"
    assert believed_danger_level(after.entities[WOLF], "human") == before - 1
    # A stranger of the species: of the body it fought, a witted observer would read the true band instead of the belief.
    stranger = replace(start.entities[PERSON], id=STRANGER)
    held = judge_power(start.entities[WOLF], stranger, start)
    learnt = judge_power(after.entities[WOLF], stranger, start)
    assert held.basis is PowerBasis.KIND_BELIEF and learnt.basis is PowerBasis.KIND_BELIEF
    assert learnt.base_band == held.base_band - 1 and learnt.perceived_band < held.perceived_band
    assert not after.entities[PERSON].combat.alive and not after.entities[PERSON].self_model.knowledge.learned


@pytest.mark.parametrize("concurrent", [False, True], ids=["sequential", "concurrent"])
def test_a_heavy_wound_is_learned_on_the_tick_it_lands_while_the_fight_is_open(concurrent):
    _, after = _first_rating(concurrent, person_hp=40)
    body = after.entities[PERSON]
    rating = body.self_model.knowledge.learned["danger.wolf"]
    assert body.combat.alive and rating.outcome == "hurt_by"
    assert rating.tick == body.combat.last_hit_tick and body.combat.fight_record is not None


@pytest.mark.parametrize("concurrent", [False, True], ids=["sequential", "concurrent"])
def test_control_blows_under_the_decisive_fraction_teach_nothing(concurrent):
    start, after = _first_rating(concurrent, person_hp=2000)
    body = after.entities[PERSON]
    assert body.combat.alive and body.combat.hp < 2000, "non-vacuity: a blow must have landed"
    for body_id, kind in ((WOLF, "human"), (PERSON, "wolf")):
        assert not after.entities[body_id].self_model.knowledge.learned
        assert believed_danger_level(after.entities[body_id], kind) == believed_danger_level(start.entities[body_id], kind)
