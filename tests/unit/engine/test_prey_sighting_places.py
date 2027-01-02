"""Where a body last saw game: the one known place ``sighting:prey`` (ch04 "Known places"; PERC-02, SURV-06): who writes it, when it is gone, who reads it."""
from __future__ import annotations

import pickle
from dataclasses import replace
from typing import Optional, Tuple

import src.core.registries  # noqa: F401  (seeds the item registry from content)
from src.ai.goals.base import OpeningStepKind
from src.ai.goals.opening_steps import opening_steps
from src.content.curiosity_settings import curiosity_settings
from src.content.perception_settings import perception_settings
from src.content.settings_schema import ERRAND_PLACE_CLASSES
from src.core.cognition import CLASS_SIGHTING, PREY_SIGHTING_ID, KnownPlace, PlaceSign, known_place
from src.core.state import AuthoritativeState, EntityState, RegionState, TaskComponent
from src.core.updates import StateUpdate
from src.engine.ground_walk import least_known_order
from src.engine.huntable_prey import huntable_prey
from src.engine.known_places import KnownPlacesPhase, with_known_places
from src.engine.search_cells import cell_of
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state

SETTINGS = perception_settings()
TICK = 104   # a place-perception tick of body 1
HUNTER, PREY = 1, 2
AT = (40.0, 40.0)


def _body(body_id: int, pos: Tuple[float, float], kind: str, faction: str, archetype: str, *, hp: int = 100, atk: int = 20, hunger: float = 0.0) -> EntityState:
    body = make_entity(body_id, kind=kind, pos=pos, hp=hp, max_hp=hp, atk=atk, def_stat=5, readiness=100, attack_range=1,
                       properties={"faction_id": faction, "archetype_id": archetype})
    return replace(body, biological=replace(body.biological, hunger=hunger))


def _wolf(hunger: float = 65.0, *, held: Optional[KnownPlace] = None) -> EntityState:
    wolf = _body(HUNTER, AT, "wolf", "wild_beast_pack", "hungry_wolf", hp=300, hunger=hunger)
    return wolf if held is None else with_known_places(wolf, [held], SETTINGS.known_places_per_kind)


def _game(body_id: int, east: float, *, hp: int = 20, atk: int = 1) -> EntityState:
    return _body(body_id, (AT[0] + east, AT[1]), "small_plant_eater", "wild_fauna", "wild_small_plant_eater", hp=hp, atk=atk)


def _held(pos: Tuple[float, float], tick: int = TICK - 5) -> KnownPlace:
    return KnownPlace(PREY_SIGHTING_ID, PREY_SIGHTING_ID, pos, tick, PlaceSign())


def _world(*bodies: EntityState, tick: int = TICK) -> AuthoritativeState:
    state = make_state(entities=list(bodies), tick=tick, seed=42, world_time=DAY_WORLD_TIME, town_center=(200.0, 40.0))
    return replace(state, regions={"wild": RegionState(id="wild", name="wild", bounds=(0, 0, 100, 80), kind="WILDERNESS")})


def _after(state: AuthoritativeState) -> Optional[KnownPlace]:
    """The hunter's sighting once the known-places phase has run on ``state``."""
    staged = KnownPlacesPhase.apply(state, StateUpdate()).entity_updates.get(HUNTER)
    body = state.entities[HUNTER]
    if staged is not None and staged.cognition_bundle_set is not None:
        body = replace(body, cognition=staged.cognition_bundle_set)
    return known_place(body, PREY_SIGHTING_ID)


# --- the writer ------------------------------------------------------------------------------------------------------------------------

def test_the_sighting_is_where_the_nearest_prey_stands_and_the_newest_overwrites():
    assert _after(_world(_wolf(), _game(PREY, 12.0), _game(3, -6.0))) == _held((34.0, 40.0), TICK)
    assert _after(_world(_wolf(held=_held((20.0, 20.0))), _game(PREY, 12.0))) == _held((52.0, 40.0), TICK)


def test_a_fed_body_and_a_tick_with_no_place_perception_write_nothing():
    assert _after(_world(_wolf(hunger=0.0), _game(PREY, 6.0))) is None
    assert _after(_world(_wolf(), _game(PREY, 6.0), tick=TICK + 1)) is None


# --- gone ------------------------------------------------------------------------------------------------------------------------------

def test_a_sighting_is_kept_for_the_days_of_data_and_no_longer():
    far = (80.0, 10.0)
    limit = SETTINGS.prey_sighting_ticks
    assert _after(_world(_wolf(held=_held(far, TICK - limit)))) is not None
    assert _after(_world(_wolf(held=_held(far, TICK - limit - 1)))) is None


def test_a_body_that_has_come_to_the_sighting_and_finds_no_game_drops_it():
    near = SETTINGS.search_mark_tiles
    assert _after(_world(_wolf(held=_held(AT)))) is None
    assert _after(_world(_wolf(held=_held((AT[0] + near, AT[1]))))) is None
    assert _after(_world(_wolf(held=_held((AT[0] + near + 1.0, AT[1]))))) is not None, "not there yet"
    assert _after(_world(_wolf(held=_held(AT)), tick=TICK + 1)) is not None, "a tick on which it did not look says nothing"


def test_a_sighting_on_a_tile_a_resting_body_holds_is_dropped_from_beside_it():
    beside = (AT[0] + 1.0, AT[1])
    resting = _body(3, beside, "wolf", "wild_beast_pack", "hungry_wolf", hp=300)
    resting = replace(resting, task=TaskComponent(payload={"action": "REST"}))

    assert _after(_world(_wolf(held=_held(beside)), resting)) is None


def test_a_sighting_is_dropped_when_the_game_there_is_now_judged_too_strong():
    band = [_body(i, (AT[0] + 2.0, AT[1] + dy), "goblin", "goblin_warband", "goblin_scout") for i, dy in ((PREY, 0.0), (3, 1.0), (4, -1.0))]
    state = _world(_wolf(held=_held(AT)), *band)
    assert huntable_prey(state.entities[HUNTER], _world(_wolf(), band[0])), "one alone is game"
    assert not huntable_prey(state.entities[HUNTER], state), "three together are too strong"

    assert _after(state) is None


def test_a_fed_body_that_stands_at_a_sighting_keeps_it():
    assert _after(_world(_wolf(hunger=0.0, held=_held(AT)))) == _held(AT), "it is not looking for game"


def test_a_search_of_a_body_not_hungry_enough_to_hunt_passes_the_sighting_by():
    game = (AT[0] + 13.0, AT[1])

    assert _search_target(_wolf(hunger=30.0, held=_held(game))) != game


# --- the readers -----------------------------------------------------------------------------------------------------------------------

def _search_target(body: EntityState) -> Optional[Tuple[float, float]]:
    state = _world(body)
    step = next(s for s in opening_steps(state.entities[HUNTER], state) if s.kind is OpeningStepKind.SEARCH)
    assert step.available, step.reason
    return step.target_pos


def _marked(body: EntityState, position: Tuple[float, float], tick: int) -> EntityState:
    spatial = replace(body.cognition.memory.spatial, swept_cells={cell_of(position, SETTINGS.search_cell_tiles): tick})
    return replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=spatial)))


def test_a_search_goes_to_the_sighting_until_its_cell_is_searched_after_it():
    game = (AT[0] + 13.0, AT[1])
    body = _wolf(held=_held(game))

    assert _search_target(body) == game
    assert _search_target(_marked(body, game, TICK - 6)) == game, "a mark older than the sighting does not count"
    assert _search_target(_marked(body, game, TICK - 1)) != game


def test_a_search_leaves_a_sighting_outside_the_home_range():
    game = (AT[0] + 13.0, AT[1])
    body = _wolf(held=_held(game))
    homed = replace(body, navigation=replace(body.navigation, home_position=AT, leash_radius=8.0))

    assert _search_target(homed) != game


def test_the_walk_over_unseen_ground_does_not_count_a_sighting_as_something_known():
    bare, holding = _wolf(), _wolf(held=_held((70.0, 40.0)))
    order = least_known_order(_world(bare), bare, SETTINGS)
    with_one = least_known_order(_world(holding), holding, SETTINGS)
    cells = [(x, y) for x in range(12) for y in range(10)]

    assert sorted(cells, key=with_one) == sorted(cells, key=order)


def test_no_errand_goes_to_a_sighting():
    assert CLASS_SIGHTING not in ERRAND_PLACE_CLASSES
    assert not [o.id for o in curiosity_settings().options if CLASS_SIGHTING in o.places]


# --- saved, and read only --------------------------------------------------------------------------------------------------------------

def test_a_sighting_survives_a_save_and_a_load_and_is_part_of_the_state_only_when_held():
    held = _held((52.0, 40.0))
    loaded = pickle.loads(pickle.dumps(_world(_wolf(held=held))))

    assert known_place(loaded.entities[HUNTER], PREY_SIGHTING_ID) == held
    assert "known_places" not in _wolf().cognition.memory.spatial.to_canonical_dict()


def test_neither_the_phase_nor_the_search_changes_the_state_it_reads():
    state = _world(_wolf(held=_held((53.0, 40.0))), _game(PREY, 12.0))
    before = state.entities[HUNTER].cognition.memory.spatial.to_canonical_dict()

    KnownPlacesPhase.apply(state, StateUpdate())
    opening_steps(state.entities[HUNTER], state)

    assert state.entities[HUNTER].cognition.memory.spatial.to_canonical_dict() == before
