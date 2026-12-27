"""A curious body walks to one in sight, is told of a place it did not know, and goes to see it; with no shared language it is told nothing; a told place that is gone is given up and forgotten;
a hungry body eats first. (TCK-20261226-A-BODY-TELLS-ANOTHER-OF-A-PLACE-IT-KNOWS)

Two species: a merchant asks another person, a wolf asks another wolf. The teller is a copy of the asker without curiosity, two tiles off; the staging is that of the visit and search scenes."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.perception_settings import perception_settings
from src.core.cognition import known_places_of
from src.core.strategic import ProjectEnd
from src.engine import known_places
from src.engine.legality import LegalityServiceV2
from tests.helpers.scenario import run_scenario, run_with_control
from tests.helpers.staging import stage, with_needs
from tests.mechanic_scenarios.test_a_body_sets_out_for_a_place_it_knows import (
    HUNGRY,
    INCURIOUS,
    SEED,
    SITE_IDS,
    _alone,
    _compiled,
    _remembered,
    _sites,
    _standing,
    _subject_and_profile,
    _visits,
    _with_a_meal,
)
from tests.mechanic_scenarios.test_a_curious_body_searches_the_unknown import _unhomed

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("scenario")]

KINDS = ("merchant", "wolf")
TELLER = 950_001
FOUND = f"building:{SITE_IDS[0]}"
ASKED = f"body:{TELLER}"
LONG = 900
# A cognition profile that shares no language with the asker's kind: the animal one for a person, a speaking one for a wolf.
STRANGER = {"merchant": "instinctive_animal", "wolf": "arcane_scholar"}


def _with_teller(body_id: int, *, profile=None):
    """A second body two tiles from the start, on the side away from the place, that saw the first site's building just now."""
    def apply(state):
        body = state.entities[body_id]
        x, y = _sites()[0]
        spot = next(p for p in ((x - 2, y), (x, y - 2), (x - 1, y - 1)) if LegalityServiceV2.is_statically_open(p, state))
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


def _scene(body_id: int, profile, *, standing=True, teller_profile=None):
    stages = [_alone(body_id, profile=profile), _unhomed(body_id), _with_teller(body_id, profile=teller_profile)]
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


@pytest.mark.parametrize("kind", KINDS)
def test_a_hungry_asker_eats_first(kind):
    body_id, profile = _subject_and_profile(kind)
    scene = stage(_scene(body_id, profile), _with_a_meal(body_id), with_needs(body_id, hunger=HUNGRY))(_compiled())

    run = run_scenario(scene, ticks=300, seed=SEED, trace=_row(body_id), observe=lambda s: s.entities[body_id])

    meal = next((i for i, row in enumerate(run.trace) if row[3] < HUNGRY), None)
    told = next((i for i, row in enumerate(run.trace) if row[2]), None)
    assert meal is not None and (told is None or meal < told), (meal, told)


@pytest.mark.parametrize("kind", KINDS)
def test_the_same_seed_asks_the_same_way_twice(kind):
    body_id, profile = _subject_and_profile(kind)
    scene = _scene(body_id, profile)(_compiled())
    runs = [run_scenario(scene, ticks=LONG, seed=SEED, until=_two_ended(body_id), trace=_row(body_id), observe=lambda s: s.entities[body_id]) for _ in range(2)]
    assert runs[0].trace == runs[1].trace
