"""A curious body walks to one in sight, is told of a place it did not know, and goes to see it; with no shared language it is told nothing; a told place that is gone is given up and forgotten;
a hungry body eats before it is told; a stronger foe takes it off the ask. (TCK-20261226-A-BODY-TELLS-ANOTHER-OF-A-PLACE-IT-KNOWS)

Two species: a merchant asks another person, a wolf asks another wolf. The teller is a copy of the asker without curiosity, two tiles off; the staging is that of the visit and search scenes."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.perception_settings import perception_settings
from src.core.cognition import known_places_of
from src.core.models.inventory import ItemStack
from src.core.strategic import ProjectEnd
from src.engine import known_places
from src.engine.legality import LegalityServiceV2
from src.strategy.errand import current_errand
from tests.helpers.scenario import run_scenario, run_with_control
from tests.helpers.staging import at, stage, with_needs
from tests.mechanic_scenarios.test_a_body_sets_out_for_a_place_it_knows import (
    HUNGRY,
    INCURIOUS,
    SEED,
    SITE_IDS,
    _alone,
    _broken_off,
    _compiled,
    _foe_id,
    _record_brain_turns,
    _remembered,
    _sites,
    _standing,
    _subject_and_profile,
    _visits,
    _with_a_meal,
    _with_a_stronger_foe,
)
from tests.mechanic_scenarios.test_a_curious_body_searches_the_unknown import _unhomed
from tests.mechanic_scenarios.test_entity_target_navigation_tracks_live_position_through_kernel import (
    FULL_LOAD,
)

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("scenario")]

KINDS = ("merchant", "wolf")
TELLER = 950_001
FOUND = f"building:{SITE_IDS[0]}"
ASKED = f"body:{TELLER}"
LONG = 900
# Where the teller stands, as offsets from the start (the first open one). NEAR: at talking distance. DIAGONAL: 9.9 straight (in sight) and 14 to walk, so the asker's next brain turn (10 ticks on) comes before it is near enough to be told.
NEAR = ((-2, 0), (0, -2), (-1, -1))
DIAGONAL = ((7, 7), (6, 7), (7, 6))
# A cognition profile that shares no language with the asker's kind: the animal one for a person, a speaking one for a wolf.
STRANGER = {"merchant": "instinctive_animal", "wolf": "arcane_scholar"}


def _with_teller(body_id: int, *, profile=None, at_offsets=NEAR):
    """A second body that saw the first site's building just now, at the first open one of ``at_offsets``."""
    def apply(state):
        body = state.entities[body_id]
        x, y = _sites()[0]
        spot = next(p for p in ((x + dx, y + dy) for dx, dy in at_offsets) if LegalityServiceV2.is_statically_open(p, state))
        properties = {**body.identity.properties, "drive_profile_id": INCURIOUS}
        if profile:
            properties["cognition_profile_id"] = profile
        teller = replace(body, id=TELLER, navigation=replace(body.navigation, position=spot), identity=replace(body.identity, properties=properties))
        teller = known_places.with_known_places(teller, [replace(_remembered(1), last_seen_tick=state.tick)], perception_settings().known_places_per_kind)
        return replace(state, entities={**state.entities, TELLER: teller})

    return apply


def _told(state, body_id: int):
    return tuple((p.place_id, p.told.source_id) for p in known_places_of(state.entities[body_id], "building") if p.told is not None)


def _row(body_id: int):
    def read(state):
        body = state.entities[body_id]
        return body.navigation.position, _visits(body), _told(state, body_id), body.biological.hunger

    return read


def _scene(body_id: int, profile, *, standing=True, teller_profile=None, at_offsets=NEAR):
    stages = [_alone(body_id, profile=profile), _unhomed(body_id), _with_teller(body_id, profile=teller_profile, at_offsets=at_offsets)]
    return stage(*stages, _standing(1)) if standing else stage(*stages)


def _two_ended(body_id: int):
    return lambda state: sum(end is not None for _, end in _visits(state.entities[body_id])) >= 2


@pytest.mark.parametrize("kind", KINDS)
def test_a_body_told_of_a_place_walks_there_and_with_no_shared_language_it_is_told_nothing(kind):
    body_id, profile = _subject_and_profile(kind)

    def check_setup(state, arm):
        assert not known_places_of(state.entities[body_id], "building") and SITE_IDS[0] in state.buildings and TELLER in state.entities
        return True

    result = run_with_control(_compiled, ticks=LONG, seed=SEED, check_setup=check_setup, until=_two_ended(body_id), trace=_row(body_id), observe=lambda s: s.entities[body_id],
                              stage_treatment=_scene(body_id, profile), stage_control=_scene(body_id, profile, teller_profile=STRANGER[kind]))

    assert _visits(result.treatment.observed)[:2] == [(ASKED, ProjectEnd.ARRIVED), (FOUND, ProjectEnd.ARRIVED)]
    assert any(row[2] == ((FOUND, TELLER),) for row in result.treatment.trace)
    assert all(not row[2] and ASKED not in [target for target, _ in row[1]] for row in result.control.trace)


@pytest.mark.parametrize("kind", KINDS)
def test_a_told_place_that_is_gone_is_given_up_and_forgotten(kind):
    body_id, profile = _subject_and_profile(kind)
    scene = _scene(body_id, profile, standing=False)(_compiled())
    assert not scene.buildings

    run = run_scenario(scene, ticks=LONG, seed=SEED, until=_two_ended(body_id), trace=_row(body_id), observe=lambda s: s.entities[body_id])

    assert _visits(run.observed)[:2] == [(ASKED, ProjectEnd.ARRIVED), (FOUND, ProjectEnd.PLACE_GONE)], run.trace
    assert FOUND not in run.observed.cognition.memory.spatial.known_places


def _asking(body_id: int):
    def read(state):
        objective = current_errand(state.entities[body_id])
        return objective is not None and objective.errand_act == "ask"

    return read


def _set_out_to_ask(body_id: int, profile, at_offsets):
    """The state of a real run at the first tick on which the body is on its way to ask, having been told nothing yet."""
    scene = _scene(body_id, profile, at_offsets=at_offsets)(_compiled())
    run = run_scenario(scene, ticks=100, seed=SEED, until=_asking(body_id), observe=lambda s: s)
    assert run.first_tick is not None and not _told(run.final_state, body_id), "setup: the body sets out to ask"
    return run.final_state


@pytest.mark.parametrize("kind", KINDS)
def test_an_asker_that_grows_hungry_eats_before_it_is_told_and_the_ask_ends(kind):
    body_id, profile = _subject_and_profile(kind)
    scene = stage(_with_a_meal(body_id), with_needs(body_id, hunger=HUNGRY))(_set_out_to_ask(body_id, profile, DIAGONAL))

    run = run_scenario(scene, ticks=300, seed=SEED, trace=_row(body_id), observe=lambda s: s.entities[body_id])

    meal = next((i for i, row in enumerate(run.trace) if row[3] < HUNGRY), None)
    told = next((i for i, row in enumerate(run.trace) if row[2]), None)
    assert meal is not None and (told is None or meal < told), (meal, told)
    assert _visits(run.observed)[0][0] == ASKED and _visits(run.observed)[0][1] is not None, "the ask went on to an end; it is not held for good"


@pytest.mark.parametrize("kind", ("merchant",))
def test_at_the_first_turn_on_which_a_stronger_foe_is_coming_the_ask_gives_way(kind, monkeypatch):
    body_id, profile = _subject_and_profile(kind)
    foe_id, broke = _foe_id(), _broken_off(body_id)
    scene = _with_a_stronger_foe(body_id)(_set_out_to_ask(body_id, profile, DIAGONAL))
    x, y = scene.entities[body_id].navigation.position
    # A full load makes the walk to the teller longer than the two brain turns the foe needs to notice the body and come.
    asker = scene.entities[body_id]
    asker = replace(asker, inventory=replace(asker.inventory, items=[ItemStack("iron_ore", FULL_LOAD)]))
    scene = replace(scene, entities={**scene.entities, body_id: asker})
    # Eleven tiles: in sight at the foe's brain turn, and still a few tiles off, on its way, at the asker's next one (a foe that arrives decides again at once, 2.362).
    near = next(p for p in ((x + 11, y), (x + 11, y + 1), (x + 10, y + 2)) if LegalityServiceV2.is_statically_open(p, scene))
    scene = at(foe_id, near)(scene)
    turns = _record_brain_turns(monkeypatch, body_id, foe_id)

    run = run_scenario(scene, ticks=100, seed=SEED, until=lambda s: any(coming for _, coming in turns),
                       trace=lambda s: (s.tick, broke(s), _told(s, body_id)), observe=lambda s: s.entities[body_id])

    decided = next((tick for tick, coming in turns if coming), None)
    assert decided is not None, f"setup: a brain turn on which the foe is coming\nturns={turns}"
    # the run stops after the tick of that turn, so the last row is its outcome
    assert run.trace[-1][1:] == (True, ()), f"flight or fight about the foe wins that turn, before anything is told\n{run.trace}"


@pytest.mark.parametrize("kind", KINDS)
def test_the_same_seed_asks_the_same_way_twice(kind):
    body_id, profile = _subject_and_profile(kind)
    scene = _scene(body_id, profile)(_compiled())
    runs = [run_scenario(scene, ticks=LONG, seed=SEED, until=_two_ended(body_id), trace=_row(body_id), observe=lambda s: s.entities[body_id]) for _ in range(2)]
    assert runs[0].trace == runs[1].trace
