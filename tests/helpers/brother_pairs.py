"""The seeds and the pair rule of the finish line (TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR), committed before any code of the traits, so nobody can choose pairs by the result.

A pair is the two children of the first litter of two that a seed gives a staged, grown, fed pair: the first births check from ``FIRST_LOOK`` at which the mother passes her
kind's conception draw and the litter drawn is 2. The world starts one tick before that check and the births run through the real kernel. Both draws depend only on the
world seed, the tick and the mother's number, so the check is found without running anything.

Seeds are steps of ``SEED_STEP``: the finish line's five start at one step, the fifty of the share at ``SHARE_FIRST_STEP`` steps. Kinds go round ``KIND_ORDER`` by the
seed's place in its list. A wolf is not among them: its litters are 4 to 7, never 2. The parents are staged with no birth gift of their own, so what makes the brothers
differ is what each was born with by itself.
"""
from __future__ import annotations

import dataclasses
from typing import List, Tuple

from src.content.life_stages import life_stages
from src.content.schema import ReproductionProfileDefinition
from src.core.enums import Domain
from src.core.models.social import CreatureCard
from src.core.state import AuthoritativeState, EntityState, LifeStage
from src.engine.behavior_consumers import get_catalog
from src.platform.rng import DeterministicRNG
from src.world import births
from tests.helpers.entities import make_entity, make_state, with_social

SEED_STEP = 20_000
SHARE_FIRST_STEP = 101
KIND_ORDER = ("human", "goblin")
FINISH_SEEDS = tuple(SEED_STEP * n for n in range(1, 6))
SHARE_SEEDS = tuple(SEED_STEP * n for n in range(SHARE_FIRST_STEP, SHARE_FIRST_STEP + 50))

MOTHER, MATE, FIRST_YOUNG = 1, 2, 3
FIRST_LOOK = 600
CHECK = 30
LAST_LOOK_CHECKS = 2_000_000
# kind: (faction, archetype, reproduction profile)
KINDS = {
    "human": ("town_council", "village_worker", "humanoid_births"),
    "goblin": ("goblin_warband", "goblin_raider", "goblin_births"),
}


def pairs(seeds: Tuple[int, ...]) -> List[Tuple[int, str]]:
    """``(seed, kind)`` of each pair, in the order of ``seeds``."""
    return [(seed, KIND_ORDER[at % len(KIND_ORDER)]) for at, seed in enumerate(seeds)]


def profile_of(kind: str) -> ReproductionProfileDefinition:
    """The reproduction profile of ``kind``."""
    profile = get_catalog().get_reproduction_profile(KINDS[kind][2])
    assert isinstance(profile, ReproductionProfileDefinition), f"{kind!r} has no reproduction profile"
    return profile


def conception_tick(seed: int, kind: str) -> int:
    """The first births check from ``FIRST_LOOK`` at which the mother conceives, by her draws, a litter of two."""
    profile = profile_of(kind)
    for tick in range(FIRST_LOOK, FIRST_LOOK + LAST_LOOK_CHECKS * CHECK, CHECK):
        rng = DeterministicRNG(seed + tick)  # the tick's generator, as EntityGenerator.for_state seeds it
        if rng.get_float(Domain.SPAWN, tick, MOTHER, sub_id=births.BIRTH_DRAW_SUB_ID) >= profile.birth_chance_per_check:
            continue
        if births._draw_litter(profile.litter_weights, rng.get_float(Domain.SPAWN, tick, MOTHER, sub_id=births.LITTER_DRAW_SUB_ID)) == 2:
            return tick
    raise AssertionError(f"seed {seed}: no {kind} litter of two in {LAST_LOOK_CHECKS} checks")


def staged_pair(seed: int, kind: str) -> AuthoritativeState:
    """The pair, grown and fed and side by side, one tick before the check at which it conceives its two."""
    faction, archetype, _ = KINDS[kind]
    stages = life_stages(kind)
    assert stages is not None, f"{kind!r} declares no life stages"
    bodies = []
    for body_id, other_id, x in ((MOTHER, MATE, 5.0), (MATE, MOTHER, 8.0)):
        body = make_entity(body_id, kind=kind, pos=(x, 5.0), hunger=0.0, life_stage=LifeStage.ADULT,
                           properties={"faction_id": faction, "archetype_id": archetype})
        if profile_of(kind).mate_gate == "bond":
            body = with_social(body, cards=[CreatureCard(subject_id=other_id, feeling=1.0)])
        bodies.append(dataclasses.replace(body, lifecycle=dataclasses.replace(body.lifecycle, age_ticks=stages.adult_ticks)))
    return make_state(entities=bodies, tick=conception_tick(seed, kind) - 1, seed=seed, world_time=1200, next_entity_id=FIRST_YOUNG)


def run_ticks(kind: str) -> int:
    """Ticks enough for the conception and the birth at term."""
    return profile_of(kind).gestation_ticks + 2 * CHECK


def brothers(state: AuthoritativeState) -> List[EntityState]:
    """The children of the run's final ``state``, in id order."""
    return [entity for entity_id, entity in sorted(state.entities.items()) if entity_id >= FIRST_YOUNG]
