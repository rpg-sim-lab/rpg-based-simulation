"""A grown, fed pair conceives, carries and bears young through the real kernel, and the young's birth gift is its own roll or what a parent can hand on
(TCK-20261227-THE-BIRTH-TEST-WAITS-FOR-A-BIRTH-BY-CHANCE). A human pair, which needs a bond, and a wolf pair, which needs none.

No birth chance or time is changed. The draw of a conception check depends only on the world seed, the tick and the mother's number, so the scene asks that
draw for the first check from `FIRST_LOOK` at which the mother passes her kind's chance, and starts the world one tick before it.

The control is the same pair at the same check with the mate still a child."""
import dataclasses
from functools import partial

import pytest

from src.content.life_stages import life_stages
from src.content.progression_settings import progression_settings
from src.content.schema import ReproductionProfileDefinition
from src.content_semantics.birth_talent import own_gift
from src.core.birth_gift import BirthGift
from src.core.enums import Domain
from src.core.models.social import CreatureCard
from src.core.state import AuthoritativeState, EntityState, LifeStage
from src.engine.behavior_consumers import get_catalog
from src.systems.world_systems.generator import EntityGenerator
from src.world import births
from src.world.mate_gate import passes_mate_gate
from tests.helpers.entities import make_entity, make_state, with_social
from tests.helpers.scenario import run_with_control

SEED = 42
FLAGS = {"no_frame_pacing": True, "no_replay": True}
MOTHER, MATE, FIRST_YOUNG = 1, 2, 3
FIRST_LOOK = 600
CHECK = 30
# kind: (faction, archetype, reproduction profile). The human profile asks for a bond, the wolf profile does not.
KINDS = {
    "human": ("town_council", "village_worker", "humanoid_births"),
    "wolf": ("wild_beast_pack", "hungry_wolf", "carnivore_births"),
}
# The mother's rank is above what a parent can hand on, the father's is at it: a handed-on rank has both a floor and a ceiling.
GIFTS = {MOTHER: BirthGift("legendary"), MATE: BirthGift("excellent")}


def _profile(kind: str) -> ReproductionProfileDefinition:
    profile = get_catalog().get_reproduction_profile(KINDS[kind][2])
    assert isinstance(profile, ReproductionProfileDefinition), f"{kind!r} has no reproduction profile"
    return profile


def _adult_ticks(kind: str) -> int:
    stages = life_stages(kind)
    assert stages is not None, f"{kind!r} declares no life stages"
    return stages.adult_ticks


def _passes_the_draw(kind: str, tick: int) -> bool:
    """The conception draw of the births check at `tick` for the mother, as BirthService makes it."""
    rng = EntityGenerator.for_state(make_state(tick=tick, seed=SEED)).rng
    return rng.get_float(Domain.SPAWN, tick, MOTHER, sub_id=births.BIRTH_DRAW_SUB_ID) < _profile(kind).birth_chance_per_check


def _conception_tick(kind: str) -> int:
    return next(tick for tick in range(FIRST_LOOK, FIRST_LOOK + 100_000 * CHECK, CHECK) if _passes_the_draw(kind, tick))


def _pair(kind: str) -> AuthoritativeState:
    faction, archetype, _ = KINDS[kind]
    bodies = []
    for body_id, other_id, x in ((MOTHER, MATE, 5.0), (MATE, MOTHER, 8.0)):
        body = make_entity(body_id, kind=kind, pos=(x, 5.0), hunger=0.0, life_stage=LifeStage.ADULT,
                           properties={"faction_id": faction, "archetype_id": archetype})
        if _profile(kind).mate_gate == "bond":
            body = with_social(body, cards=[CreatureCard(subject_id=other_id, feeling=1.0)])
        lifecycle = dataclasses.replace(body.lifecycle, age_ticks=_adult_ticks(kind), birth_gift=GIFTS[body_id])
        bodies.append(dataclasses.replace(body, lifecycle=lifecycle))
    return make_state(entities=bodies, tick=_conception_tick(kind) - 1, seed=SEED, world_time=1200, next_entity_id=FIRST_YOUNG)


def _mate_is_a_child(state: AuthoritativeState) -> AuthoritativeState:
    mate = state.entities[MATE]
    child = dataclasses.replace(mate, identity=dataclasses.replace(mate.identity, life_stage=LifeStage.CHILD),
                                lifecycle=dataclasses.replace(mate.lifecycle, age_ticks=0))
    return dataclasses.replace(state, entities={**state.entities, MATE: child})


def _young(state: AuthoritativeState) -> list[EntityState]:
    return [entity for entity_id, entity in sorted(state.entities.items()) if entity_id >= FIRST_YOUNG]


@pytest.mark.parametrize("kind", sorted(KINDS))
def test_a_staged_pair_conceives_carries_and_bears_young_that_take_after_it_and_not_with_a_child(kind: str) -> None:
    """Conception on the drawn check, a litter at term with both parents named and their gifts bounded; no young with a child as the mate."""
    profile = _profile(kind)
    conceived = _conception_tick(kind)
    ticks = profile.gestation_ticks + 2 * CHECK

    def check_setup(state: AuthoritativeState, arm: str) -> bool:
        mother, mate = state.entities[MOTHER], state.entities[MATE]
        assert state.tick == conceived - 1 and _passes_the_draw(kind, conceived)
        assert mother.identity.life_stage == LifeStage.ADULT and mother.biological.hunger <= profile.fed_line
        assert mother.lifecycle.pregnancy is None and not _young(state)
        assert abs(mate.navigation.position[0] - mother.navigation.position[0]) <= profile.mate_radius_tiles
        assert passes_mate_gate(mother, mate, profile)
        assert _adult_ticks(kind) > ticks, "a child of the control must stay a child for the whole run"
        assert mate.identity.life_stage == (LifeStage.ADULT if arm == "treatment" else LifeStage.CHILD)
        return True

    runs = run_with_control(
        partial(_pair, kind), ticks=ticks, observe=lambda state: state, stage_treatment=lambda state: state,
        stage_control=_mate_is_a_child, check_setup=check_setup, trace=lambda state: state.entities[MOTHER].lifecycle.pregnancy,
        until=lambda state: bool(_young(state)), seed=SEED, flags=FLAGS,
    )

    assert not any(runs.control.trace) and not _young(runs.control.final_state)

    pregnancy = next((seen for seen in runs.treatment.trace if seen is not None), None)
    assert pregnancy is not None, "the pair did not conceive"
    assert (pregnancy.father_entity_id, pregnancy.conceived_tick, pregnancy.due_tick) == (MATE, conceived, conceived + profile.gestation_ticks)

    state = runs.treatment.final_state
    young = _young(state)
    assert len(young) == pregnancy.litter_size, "the litter was not born"
    assert state.entities[MOTHER].lifecycle.pregnancy is None

    rules = progression_settings().birth_talent
    ranks = [row.name for row in rules.ranks]  # lowest first
    for born in young:
        lifecycle = born.lifecycle
        assert (born.kind, lifecycle.parent_a_entity_id, lifecycle.parent_b_entity_id) == (kind, MOTHER, MATE)
        assert lifecycle.birth_tick == pregnancy.due_tick
        gift = lifecycle.birth_gift
        assert gift is not None and gift.rank in ranks, "a real birth must carry a birth gift with a rank of the data"

        if gift != own_gift(state.seed, born.id, born.kind):
            parents = [state.entities.get(i) for i in (MOTHER, MATE)]  # the young's recorded parents, asserted above
            # A parent without a gift counts as the lowest rank, and so does one no longer in the state.
            lower = min(ranks.index(p.lifecycle.birth_gift.rank) if p is not None and p.lifecycle.birth_gift else 0 for p in parents)
            highest = ranks.index(rules.highest_handed_on)
            assert max(min(lower, highest) - 1, 0) <= ranks.index(gift.rank) <= highest, (
                f"rank {gift.rank!r} is neither the child's own roll nor what a parent can hand on"
            )
