"""A hungry hunter goes after the food its own senses tell it about (ch02, ch04 "Known places"; PERC-02, SURV-06).

Each scene runs the real kernel: one meat eater, bodies placed by hand on open ground, by day.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Optional, Tuple

import pytest

from src.core.models.inventory import ItemStack
from src.core.models.world_records import CorpseState
from src.core.state import AuthoritativeState, EntityState
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import run_scenario

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("mechanic_scenario"), pytest.mark.usefixtures("blows_land_at_once")]

HUNTER, PREY, DEAD = 1, 2, 9
AT = (40.0, 40.0)
FAR_TOWN = (200.0, 40.0)


def _body(body_id: int, pos: Tuple[float, float], kind: str, faction: str, archetype: str, *, hp: int = 100, atk: int = 20, hunger: float = 0.0) -> EntityState:
    body = make_entity(body_id, kind=kind, pos=pos, hp=hp, max_hp=hp, atk=atk, def_stat=5, readiness=100, attack_range=1,
                       properties={"faction_id": faction, "archetype_id": archetype})
    return replace(body, biological=replace(body.biological, hunger=hunger))


def _wolf(hunger: float = 65.0) -> EntityState:
    return _body(HUNTER, AT, "wolf", "wild_beast_pack", "hungry_wolf", hp=300, hunger=hunger)


def _plant_eater(body_id: int, east: float) -> EntityState:
    return _body(body_id, (AT[0] + east, AT[1]), "small_plant_eater", "wild_fauna", "wild_small_plant_eater", hp=600, atk=5)


def _world(*bodies: EntityState, corpses: Tuple[CorpseState, ...] = ()) -> AuthoritativeState:
    state = make_state(entities=list(bodies), tick=1, seed=42, world_time=DAY_WORLD_TIME, town_center=FAR_TOWN)
    return replace(state, corpses={c.id: c for c in corpses})


def _quarry(hunter: EntityState) -> Optional[int]:
    """The body the hunter's current objective is about, or None."""
    project = hunter.strategic.projects.get(hunter.strategic.current_project_id or "")
    if project is None:
        return None
    objective = next((o for o in project.objectives if o.id == project.active_objective_id), None)
    return None if objective is None else objective.target_entity_id


def _row(state: AuthoritativeState):
    hunter = state.entities[HUNTER]
    return _quarry(hunter), hunter.navigation.position, hunter.biological.hunger


def _run(state: AuthoritativeState, ticks: int):
    return run_scenario(state, ticks=ticks, observe=_row, trace=_row)


def _carcass_world(food: str) -> AuthoritativeState:
    """A goblin carcass six tiles east of the wolf holding one unit of ``food``, and a live plant eater eight tiles west."""
    dead = _body(DEAD, (AT[0] + 6.0, AT[1]), "goblin", "goblin_warband", "goblin_scout")
    dead = replace(dead, combat=replace(dead.combat, alive=False, hp=0))
    corpse = CorpseState(id=1_000_000 + DEAD, original_entity_id=DEAD, position=dead.navigation.position, items=[ItemStack(food, 1)], decay_tick=5000)
    return _world(_wolf(), _plant_eater(PREY, -8.0), dead, corpses=(corpse,))


def test_a_wolf_hunts_live_prey_past_a_carcass_that_holds_only_what_it_cannot_eat():
    run = _run(_carcass_world("travel_ration"), 40)

    assert any(quarry == PREY for quarry, _, _ in run.trace), run.trace


def test_a_wolf_eats_from_a_carcass_that_holds_meat():
    run = _run(_carcass_world("raw_meat"), 60)

    assert run.final_state.entities[HUNTER].biological.hunger < 65.0, run.trace
