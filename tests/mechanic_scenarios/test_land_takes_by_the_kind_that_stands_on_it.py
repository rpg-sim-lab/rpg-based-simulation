"""What a hazard takes from a body follows its species (BODY-08, ENV-02; Bible ch05 "Hazard Impacts").

One human and one goblin, each alone in `frontier_extended` with one NATURAL_TERRAIN region stretched over the whole map, for the same span.
A human takes half of that hazard and a goblin none of it. The control is the same land at level 0. The human heals while the land drains it,
so what it healed is counted back on the computed side. Nothing is ordered. Real kernel, default flags, seed 42.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.core.species import species_of
from src.core.state import AuthoritativeState, EntityState
from src.engine.natural_healing import HEALING
from src.world.environment import hazard_full_health_ticks
from tests.helpers.scenario import (
    Arm,
    ControlledRun,
    ScenarioRun,
    compile_world,
    run_with_control,
)

pytestmark = [pytest.mark.domain("environment"), pytest.mark.level("scenario")]

WORLD = "frontier_extended"
LAND = "haunted_battlefield"
KINDS = {"human": "town_council", "goblin": "goblin_warband"}
LEVEL = 2.0
SPAN = 300
PROFILE = PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9})  # a loaded host must not change what the bodies do


def _alone_on_the_land(kind: str) -> AuthoritativeState:
    state = compile_world(WORLD)
    body = next(e for e in state.entities.values() if species_of(e) == kind and (e.identity.properties or {}).get("faction_id") == KINDS[kind])
    land = state.regions[LAND]
    x0, y0, x1, y1 = land.bounds
    body = replace(body, navigation=replace(body.navigation, position=((x0 + x1) / 2.0, (y0 + y1) / 2.0)),
                   biological=replace(body.biological, hunger=0.0), combat=replace(body.combat, hp=body.combat.max_hp))
    land = replace(land, bounds=(0, 0, 200, 120), calamity_intensity=0.0, hazard_kind="NATURAL_TERRAIN")
    return replace(state, entities={body.id: body}, regions={LAND: land}, town_tiles=set())  # a town tile would heal the body


def _level(state: AuthoritativeState, level: float) -> AuthoritativeState:
    return replace(state, regions={LAND: replace(state.regions[LAND], hazard_level=level)})


def _body(state: AuthoritativeState) -> EntityState:
    return next(iter(state.entities.values()))


def _check_setup(state: AuthoritativeState, arm: Arm) -> bool:
    assert len(state.entities) == 1, "the body is alone"
    body, land = _body(state), state.regions[LAND]
    assert body.combat.alive and body.combat.hp == body.combat.max_hp, "full health"
    assert land.hazard_kind == "NATURAL_TERRAIN" and land.hazard_level == (LEVEL if arm == "treatment" else 0.0), "the land"
    return True


@pytest.fixture(scope="module")
def runs() -> dict[str, ControlledRun]:
    """Both arms of each kind."""
    return {kind: run_with_control(lambda kind=kind: _alone_on_the_land(kind), ticks=SPAN, observe=_body, profile=PROFILE, stage_treatment=lambda s: _level(s, LEVEL),
                                   stage_control=lambda s: _level(s, 0.0), check_setup=_check_setup) for kind in KINDS}


def _lost(run: ScenarioRun) -> int:
    return run.observed.combat.max_hp - run.observed.combat.hp


def test_the_human_loses_half_of_what_the_whole_hazard_would_take(runs: dict[str, ControlledRun]) -> None:
    """The drain at a share of one half, less what healed meanwhile."""
    max_hp = runs["human"].treatment.observed.combat.max_hp
    whole = max_hp * LEVEL * SPAN / hazard_full_health_ticks()
    healed = max_hp * SPAN / HEALING.awake_ticks
    assert _lost(runs["human"].treatment) == pytest.approx(0.5 * whole - healed, abs=2)


def test_the_goblin_loses_nothing_and_neither_does_anyone_on_land_without_a_hazard(runs: dict[str, ControlledRun]) -> None:
    """The goblin is at home on it; the control arms show the land is the only thing that takes health."""
    assert _lost(runs["goblin"].treatment) == 0
    assert [_lost(runs[kind].control) for kind in KINDS] == [0, 0]
