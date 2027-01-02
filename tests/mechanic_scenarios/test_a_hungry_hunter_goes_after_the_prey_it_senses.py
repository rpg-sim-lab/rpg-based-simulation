"""A hungry hunter goes after the food its own senses tell it about (ch02, ch04 "Known places"; PERC-02, SURV-06).

Each scene runs the real kernel: one meat eater, bodies placed by hand on open ground, by day.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Optional, Tuple

import pytest

from src.core.cognition import PREY_SIGHTING_ID, known_place
from src.core.models.inventory import ItemStack
from src.core.models.world_records import CorpseState
from src.core.state import AuthoritativeState, EntityState, RegionState
from src.engine.huntable_prey import huntable_prey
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
    wild = RegionState(id="wild", name="wild", bounds=(0, 0, 100, 80), kind="WILDERNESS")   # a search needs ground to search
    return replace(state, corpses={c.id: c for c in corpses}, regions={wild.id: wild})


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


def _spider(hunger: float = 65.0) -> EntityState:
    return _body(HUNTER, AT, "spider", "wild_beast_pack", "cave_spider", hp=300, hunger=hunger)


HUNTERS = {"wolf": _wolf, "spider": _spider}


def _small_game(east: float) -> EntityState:
    return _body(PREY, (AT[0] + east, AT[1]), "small_plant_eater", "wild_fauna", "wild_small_plant_eater", hp=20, atk=1)


def _farthest_sensed(hunter: EntityState) -> int:
    """The farthest tile due east at which ``hunter`` perceives small game as prey."""
    return max(d for d in range(1, 31) if huntable_prey(hunter, _world(hunter, _small_game(float(d)))))


@pytest.mark.parametrize("make_hunter", HUNTERS.values(), ids=HUNTERS)
def test_a_hunter_sets_out_for_the_farthest_prey_it_senses_and_kills_it(make_hunter):
    reach = _farthest_sensed(make_hunter())
    assert reach > 10, reach

    run = run_scenario(_world(make_hunter(), _small_game(float(reach))), ticks=400, observe=_row, trace=_row,
                       until=lambda s: not s.entities[PREY].combat.alive)

    assert run.first_tick is not None, run.trace[:60]


@pytest.mark.parametrize("make_hunter", HUNTERS.values(), ids=HUNTERS)
def test_a_hunter_searches_when_the_prey_is_just_past_its_senses(make_hunter):
    reach = _farthest_sensed(make_hunter())

    run = _run(_world(make_hunter(), _small_game(float(reach + 1))), 40)

    assert all(quarry != PREY for quarry, _, _ in run.trace), run.trace
    assert run.final_state.entities[HUNTER].navigation.position != AT, run.trace


def _hunts_begun(trace) -> int:
    quarries = [quarry for quarry, _, _ in trace]
    return sum(1 for before, now in zip([None] + quarries, quarries) if now == PREY and before != PREY)


def _goblin(body_id: int, east: float, south: float = 0.0) -> EntityState:
    return _body(body_id, (AT[0] + east, AT[1] + south), "goblin", "goblin_warband", "goblin_scout", hp=100, atk=20)


def test_a_wolf_does_not_set_out_again_and_again_for_prey_that_has_company_far_off():
    alone = _run(_world(_wolf(), _goblin(PREY, 14.0)), 40)
    company = _run(_world(_wolf(), _goblin(PREY, 14.0), _goblin(3, 14.0, 1.0), _goblin(4, 14.0, -1.0)), 60)

    assert _hunts_begun(alone.trace) >= 1, alone.trace
    assert _hunts_begun(company.trace) <= 1, company.trace


def _sighting(state: AuthoritativeState) -> Optional[Tuple[float, float]]:
    place = known_place(state.entities[HUNTER], PREY_SIGHTING_ID)
    return None if place is None else place.position


def test_a_hunter_that_loses_its_prey_goes_where_it_last_saw_it_and_then_on():
    hunting = run_scenario(_world(_wolf(), _small_game(14.0)), ticks=60, observe=_row, trace=_row,
                           until=lambda s: _quarry(s.entities[HUNTER]) == PREY and _sighting(s) is not None)
    assert hunting.first_tick is not None, hunting.trace
    seen_at = _sighting(hunting.final_state)
    prey = hunting.final_state.entities[PREY]
    gone = replace(prey, navigation=replace(prey.navigation, position=(5.0, 75.0)))
    lost = replace(hunting.final_state, entities={**hunting.final_state.entities, PREY: gone})

    def held_and_place(s: AuthoritativeState):
        return _sighting(s), s.entities[HUNTER].navigation.position

    run = run_scenario(lost, ticks=120, observe=held_and_place, trace=held_and_place)

    reached = [i for i, (_, at) in enumerate(run.trace) if abs(at[0] - seen_at[0]) + abs(at[1] - seen_at[1]) <= 1.0]
    assert reached, run.trace
    after = run.trace[reached[0]:]
    assert after[-1][0] is None, after
    assert any(abs(at[0] - seen_at[0]) + abs(at[1] - seen_at[1]) > 3.0 for _, at in after), after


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
