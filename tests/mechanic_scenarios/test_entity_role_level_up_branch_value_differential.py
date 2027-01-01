"""Runtime-evidence program, value-differential axis (TCK-20260921-MECHANISM-PROGRESSION-VALUE-
DIFFERENTIAL-INSTRUMENT), wave 2: `entity_role` (`src/core/enums.py::EntityRole`) and the level-up in
`EvolutionSystem.evaluate()`. The role gates nothing there any more: a body of either role learns the skills it meets the
requirements of, and gets the same attribute points (TCK-20261227-SKILLS-BY-NATURE-AND-NEED).

Same-tick outcome through a real Kernel tick: the goblin attacks a staged-HP=1 orc with its
`evolution_points` staged at 95, so the kill crosses the 100-XP level-1 threshold; only
`identity.role` differs between the arms.
"""
import os
from dataclasses import replace

import pytest

from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.repository import WorldRepository
from src.engine.kernel import Kernel
from src.config.profiles import PROD_SMALL
from src.platform.rng import DeterministicRNG
from src.core.state import TaskComponent
from src.core.enums import EntityRole

pytestmark = [pytest.mark.usefixtures("blows_land_at_once")]  # what a level-up gives, not a swing's time

WORLD_ID = "mechanic_scenario_combat_judgement_withdrawal"
GOBLIN_ID = 1
ORC_ID = 2
SEED = 42


def _compile_world():
    repo = WorldRepository(os.path.join("data", "worlds"))
    spec, context = repo.load_world_with_context(WORLD_ID)
    state, _report = WorldCompiler.compile(spec, SEED, context=context)
    return state


def _run_arm(*, attacker_role: EntityRole):
    state = _compile_world()
    goblin = state.entities[GOBLIN_ID]
    orc = state.entities[ORC_ID]

    goblin = replace(
        goblin,
        navigation=replace(goblin.navigation, position=(0.0, 0.0)),
        identity=replace(goblin.identity, role=attacker_role, evolution_points=95),
        task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": ORC_ID}),
    )
    orc = replace(
        orc,
        navigation=replace(orc.navigation, position=(1.0, 0.0)),
        combat=replace(orc.combat, hp=1),
    )

    new_entities = dict(state.entities)
    new_entities[GOBLIN_ID] = goblin
    new_entities[ORC_ID] = orc
    object.__setattr__(state, "entities", new_entities)

    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True})
    try:
        kernel.tick_once()
        final_state = kernel._state
    finally:
        kernel.shutdown()
    return final_state.entities[GOBLIN_ID]


def test_the_role_does_not_change_the_skills_learned_on_level_up():
    hero = _run_arm(attacker_role=EntityRole.HERO)
    guard = _run_arm(attacker_role=EntityRole.GUARD)

    assert (hero.identity.evolution_level, guard.identity.evolution_level) == (2, 2), "the staged kill did not cross level 2"
    assert set(hero.identity.learned_skills) == set(guard.identity.learned_skills)
    assert "power_strike" in guard.identity.learned_skills
    assert hero.identity.unspent_ap == guard.identity.unspent_ap == 0
