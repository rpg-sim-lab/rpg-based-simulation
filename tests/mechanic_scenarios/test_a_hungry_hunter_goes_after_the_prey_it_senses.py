"""A hungry hunter goes after the food its own senses tell it about (ch02, ch04 "Known places"; PERC-02, SURV-06).

Each scene runs the real kernel: one meat eater, bodies placed by hand on open ground, by day.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Optional, Tuple

import pytest

from src.ai.goals.base import OpeningStepKind
from src.ai.goals.opening_steps import opening_steps
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.cognition import PREY_SIGHTING_ID, known_place
from src.core.fight import FightOpponent, FightRecord
from src.core.models.inventory import ItemStack
from src.core.models.world_records import CorpseState
from src.core.state import AuthoritativeState, EntityState, RegionState
from src.core.strategic import SEARCH_TARGET_ID, ObjectiveStatus
from src.engine.hostility import attack_allowed, has_reason_to_fight_wild
from src.engine.huntable_prey import huntable_prey
from src.engine.power_judgement import judge_power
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


OTHER = 3


def _hunting_the_far_one() -> AuthoritativeState:
    """The tick a wolf's hunt for a plant eater twelve tiles east begins."""
    run = run_scenario(_world(_wolf(), _plant_eater(PREY, 12.0)), ticks=40, observe=_row, trace=_row,
                       until=lambda s: _quarry(s.entities[HUNTER]) == PREY)
    assert run.first_tick is not None, run.trace
    return run.final_state


def _with_another(state: AuthoritativeState, east: float, north: float) -> AuthoritativeState:
    """``state`` with a second plant eater that far from where the hunter stands now."""
    x, y = state.entities[HUNTER].navigation.position
    other = _body(OTHER, (x + east, y - north),"small_plant_eater", "wild_fauna", "wild_small_plant_eater", hp=600, atk=5)
    return replace(state, entities={**state.entities, OTHER: other})


def _hunted_in_turn(state: AuthoritativeState, ticks: int) -> list:
    """The quarries the hunter's objective names, in order, with repeats in a row taken once."""
    quarries = [quarry for quarry, _, _ in _run(state, ticks).trace if quarry is not None]
    return [quarry for i, quarry in enumerate(quarries) if i == 0 or quarry != quarries[i - 1]]


def _hunt_candidate(state: AuthoritativeState) -> Optional[int]:
    hunter = state.entities[HUNTER]
    return next(step.target_entity_id for step in opening_steps(hunter, state) if step.kind is OpeningStepKind.HUNT)


def test_a_hunt_changes_once_to_prey_less_than_half_as_far_and_the_left_one_is_failed():
    start = _hunting_the_far_one()
    assert _hunted_in_turn(_with_another(start, 0.0, 9.0), 12) == [PREY]

    # The quarry farther off and the other on the way to it: the other stays under half as far for the ten ticks until the next strategic pass.
    x, y = start.entities[HUNTER].navigation.position
    prey = start.entities[PREY]
    farther = replace(start, entities={**start.entities, PREY: replace(prey, navigation=replace(prey.navigation, position=(x + 16.0, y)))})
    run = run_scenario(_with_another(farther, 6.0, 0.0), ticks=40, observe=_row, trace=_row,
                       until=lambda s: _quarry(s.entities[HUNTER]) == OTHER)

    assert run.first_tick is not None, run.trace
    hunter = run.final_state.entities[HUNTER]
    project = hunter.strategic.projects[hunter.strategic.current_project_id]
    assert [(o.target_entity_id, o.status) for o in project.objectives] == [(PREY, ObjectiveStatus.FAILED), (OTHER, ObjectiveStatus.ACTIVE)]
    assert _hunt_candidate(run.final_state) == OTHER   # the one left behind is not taken back


def test_a_hunt_does_not_swing_between_two_prey_at_about_the_same_distance():
    assert _hunted_in_turn(_with_another(_hunting_the_far_one(), 0.0, 11.0), 60) == [PREY]


def _hurt(state: AuthoritativeState) -> AuthoritativeState:
    quarry = state.entities[PREY]
    record = FightRecord(opponents=(FightOpponent(HUNTER, 1, None, taken=5),), started_tick=state.tick, last_blow_tick=state.tick, own_level=1, own_band=None)
    return replace(state, entities={**state.entities, PREY: replace(quarry, combat=replace(quarry.combat, fight_record=record))})


def _in_reach(state: AuthoritativeState) -> AuthoritativeState:
    hunter = state.entities[HUNTER]
    return replace(state, entities={**state.entities, HUNTER: replace(hunter, combat=replace(hunter.combat, range=20, base_range=20))})


def _swinging(state: AuthoritativeState) -> AuthoritativeState:
    hunter = state.entities[HUNTER]
    blow = ActionRecord(action="attack", target=ActionTarget(TargetSort.BODY, PREY), since_tick=state.tick, until_tick=state.tick + 3)
    return replace(state, entities={**state.entities, HUNTER: replace(hunter, action=blow)})


@pytest.mark.parametrize("committed", [_hurt, _in_reach, _swinging], ids=["hurt", "in_reach", "swinging"])
def test_a_hunter_stays_with_a_quarry_it_is_committed_to(committed):
    state = _with_another(_hunting_the_far_one(), 0.0, 3.0)
    assert _hunt_candidate(state) == OTHER

    assert _hunt_candidate(committed(state)) == PREY


def _carcass_world(food: str, prey_at: float = -8.0) -> AuthoritativeState:
    """A goblin carcass six tiles east of the wolf holding one unit of ``food``, and a live plant eater ``prey_at`` tiles east (eight west unless given)."""
    dead = _body(DEAD, (AT[0] + 6.0, AT[1]), "goblin", "goblin_warband", "goblin_scout")
    dead = replace(dead, combat=replace(dead.combat, alive=False, hp=0))
    corpse = CorpseState(id=1_000_000 + DEAD, original_entity_id=DEAD, position=dead.navigation.position, items=[ItemStack(food, 1)], decay_tick=5000)
    return _world(_wolf(), _plant_eater(PREY, prey_at), dead, corpses=(corpse,))


def test_a_wolf_hunts_live_prey_past_a_carcass_that_holds_only_what_it_cannot_eat():
    run = _run(_carcass_world("travel_ration"), 40)

    assert any(quarry == PREY for quarry, _, _ in run.trace), run.trace


def test_a_wolf_eats_from_a_carcass_that_holds_meat():
    # The live prey stands far off: a meal takes 20 ticks, and a plant eater near enough to come and strike would stop it (the meal's own rule).
    run = _run(_carcass_world("raw_meat", prey_at=-26.0), 60)

    assert run.final_state.entities[HUNTER].biological.hunger < 65.0, run.trace


def _goblin_of(atk: int) -> EntityState:
    return _body(PREY, (AT[0] + 4.0, AT[1]), "goblin", "goblin_warband", "goblin_scout", hp=100, atk=atk)


def _person_of(atk: int) -> EntityState:
    return _body(PREY, (AT[0] + 4.0, AT[1]), "human", "town_council", "frontier_guard", hp=100, atk=atk)


EQUALS = {"goblin": _goblin_of, "person": _person_of}


def _wolf_of(atk: int, hunger: float) -> EntityState:
    return _body(HUNTER, AT, "wolf", "wild_beast_pack", "hungry_wolf", hp=100, atk=atk, hunger=hunger)


def _hunting_person_of(atk: int, hunger: float) -> EntityState:
    return _body(HUNTER, AT, "human", "town_council", "frontier_guard", hp=100, atk=atk, hunger=hunger)


def _gap(hunter: EntityState, other: EntityState) -> int:
    judged = judge_power(hunter, other, _world(hunter, other))
    return judged.own_band - judged.perceived_band


def _equals(make_hunter, make_other, hunger: float) -> Tuple[EntityState, EntityState]:
    """A hunter and a body of the same strength that the hunter judges to be in its own band."""
    pairs = ((make_hunter(atk, hunger), make_other(atk)) for atk in range(1, 200))
    return next((hunter, other) for hunter, other in pairs if _gap(hunter, other) == 0)


def _blows_on_the_other(hunter: EntityState, other: EntityState) -> Optional[int]:
    """The first tick at which ``other`` has lost health, or None."""
    return run_scenario(_world(hunter, other), ticks=60, observe=_row, trace=_row,
                        until=lambda s: s.entities[PREY].combat.hp < other.combat.hp).first_tick


@pytest.mark.parametrize("make_other", EQUALS.values(), ids=EQUALS)
def test_a_starving_wolf_attacks_an_equal_and_a_hungry_one_does_not(make_other):
    assert _blows_on_the_other(*_equals(_wolf_of, make_other, 95.0)) is not None
    assert _blows_on_the_other(*_equals(_wolf_of, make_other, 60.0)) is None


def test_the_equal_a_starving_wolf_goes_after_may_strike_back_and_has_a_reason_to():
    wolf, other = _equals(_wolf_of, _goblin_of, 95.0)
    state = _world(wolf, other)

    assert has_reason_to_fight_wild(other, wolf, state=state)
    assert attack_allowed(other, wolf, False, state=state) and attack_allowed(wolf, other, False, state=state)


def test_a_starving_person_does_not_hunt_a_person():
    assert _blows_on_the_other(*_equals(_hunting_person_of, _person_of, 95.0)) is None


def _standing_while_searching(trace) -> int:
    """The most ticks in a row the hunter stood on one tile while its current step was a search."""
    longest = run = 0
    for before, row in zip(trace, trace[1:]):
        run = run + 1 if row[0] and row[1] == before[1] else 0
        longest = max(longest, run)
    return longest


def test_a_wolf_partly_fed_by_its_kill_searches_on_and_does_not_stand_where_it_saw_game():
    game = (_body(2 + i, (AT[0] + east, AT[1]), "small_plant_eater", "wild_fauna", "wild_small_plant_eater", hp=20, atk=1) for i, east in enumerate((6.0, 9.0, 12.0)))

    def searching_at(s: AuthoritativeState):
        hunter = s.entities[HUNTER]
        project = hunter.strategic.projects.get(hunter.strategic.current_project_id or "")
        objective = None if project is None else next((o for o in project.objectives if o.id == project.active_objective_id), None)
        return objective is not None and objective.target == SEARCH_TARGET_ID, hunter.navigation.position, hunter.biological.hunger

    run = run_scenario(_world(_wolf(), *game), ticks=900, observe=searching_at, trace=searching_at)

    assert any(searching and 20.0 <= hunger < 40.0 for searching, _, hunger in run.trace), "it searched again partly fed"
    assert _standing_while_searching(run.trace) <= 40, _standing_while_searching(run.trace)
