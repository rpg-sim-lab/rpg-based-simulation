"""Deep land takes a share of a body's health, so two kinds of different size die of it in about the same time (Bible ch05 "Hazard Impacts").

One human (100 max health) and one wolf (45), each alone in `frontier_extended` with the haunted battlefield stretched over the whole map, so
wherever the body goes it stands in the same land (level 4.0; neither kind endures it). The control is the same land at level 0.
Nothing is ordered: the body decides, moves and rests as it does in a game. Real kernel, default flags, seed 42.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.core.species import species_of
from src.core.state import AuthoritativeState, EntityState
from src.engine.natural_healing import HEALING
from src.world.environment import hazard_full_health_ticks
from tests.helpers.no_born_traits import no_born_traits
from tests.helpers.scenario import Arm, ControlledRun, compile_world, run_with_control

pytestmark = [pytest.mark.domain("environment"), pytest.mark.level("scenario")]

WORLD = "frontier_extended"
LAND = "haunted_battlefield"
KINDS = {"human": ("town_council", 100), "wolf": ("wild_beast_pack", 45)}
LEVEL = 4.0
PROFILE = PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9})  # a loaded host must not change what the bodies do


def _alone_in_the_land(kind: str) -> AuthoritativeState:
    with no_born_traits():  # the kinds' own health is the subject
        state = compile_world(WORLD)
    faction, max_hp = KINDS[kind]
    body = next(e for e in state.entities.values() if species_of(e) == kind and (e.identity.properties or {}).get("faction_id") == faction)
    assert body.combat.max_hp == max_hp
    land = state.regions[LAND]
    x0, y0, x1, y1 = land.bounds
    body = replace(body, navigation=replace(body.navigation, position=((x0 + x1) / 2.0, (y0 + y1) / 2.0)),
                   biological=replace(body.biological, hunger=0.0), combat=replace(body.combat, hp=max_hp))
    # No town tiles: standing on one heals, and a wandering body that walks over them outlives the land's time.
    return replace(state, entities={body.id: body}, regions={LAND: replace(land, bounds=(0, 0, 200, 120), calamity_intensity=0.0)}, town_tiles=set())


def _level(state: AuthoritativeState, level: float) -> AuthoritativeState:
    return replace(state, regions={LAND: replace(state.regions[LAND], hazard_level=level)})


def _body(state: AuthoritativeState) -> EntityState:
    return next(iter(state.entities.values()))


def _check_setup(state: AuthoritativeState, arm: Arm) -> bool:
    assert len(state.entities) == 1, "the body is alone"
    body, land = _body(state), state.regions[LAND]
    assert body.combat.alive and body.combat.hp == body.combat.max_hp, "full health"
    x, y = body.navigation.position
    x0, y0, x1, y1 = land.bounds
    assert x0 <= x <= x1 and y0 <= y <= y1, "the body stands inside the land"
    assert land.hazard_level == (LEVEL if arm == "treatment" else 0.0), "the land's level"
    return True


@pytest.fixture(scope="module")
def runs() -> dict[str, ControlledRun]:
    return {kind: run_with_control(lambda kind=kind: _alone_in_the_land(kind), ticks=600, observe=_body, profile=PROFILE, stage_treatment=lambda s: _level(s, LEVEL),
                                   stage_control=lambda s: _level(s, 0.0), check_setup=_check_setup, trace=lambda s: _body(s).combat.hp,
                                   until=lambda s: not _body(s).combat.alive) for kind in KINDS}


@pytest.mark.parametrize("kind", KINDS)
def test_each_kind_dies_of_the_land_and_only_of_the_land(runs: dict[str, ControlledRun], kind: str) -> None:
    dead, spared = runs[kind].treatment.observed, runs[kind].control.observed
    assert (dead.combat.alive, dead.combat.hp, str(dead.lifecycle.death_reason)) == (False, 0, "HAZARD")
    assert (spared.combat.alive, spared.combat.hp) == (True, KINDS[kind][1])


def test_both_kinds_last_the_time_the_level_gives_whatever_their_size(runs: dict[str, ControlledRun]) -> None:
    computed = 1.0 / (LEVEL / hazard_full_health_ticks() - 1.0 / HEALING.awake_ticks)  # the body heals awake while the land drains it
    for kind in KINDS:
        assert runs[kind].treatment.ticks == pytest.approx(computed, rel=0.05), kind
