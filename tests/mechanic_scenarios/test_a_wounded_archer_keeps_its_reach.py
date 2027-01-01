"""TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH: a body's own reach survives the derived-stat recompute that a wound or a level starts.

A compiled archer (a goblin archer, reach 3; a lizardfolk shaman, reach 3, another species) stands beside a townsperson that strikes it once, hard enough to wound.
Then, staged from that state, the townsperson stands 3 tiles off and the archer has chosen to fight it: the archer shoots from where it stands. In the second
continuation the shot kills and the XP raises the archer's level, which recomputes again.

The control puts the old rule back (the recompute starts from reach 1): the same archer walks up and hits from the next tile.
Both arms are the real kernel with the default flags; each run is staged before its first tick.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest

from src.content_semantics.faction import get_faction_semantics_service
from src.core.builder import V2EntityBuilder
from src.core.fight import FightOpponent, FightRecord
from src.core.navigation_component import NavigationComponent
from src.core.state import AuthoritativeState, EntityState, RegionState, TaskComponent
from src.core.strategic import StrategicComponent
from src.progression.leveling import LevelingService
from tests.helpers.chosen_fight import choosing
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.graze import with_graze_chance
from tests.helpers.held_still import neither_steps_nor_strikes
from tests.helpers.scenario import ScenarioRun, compile_world, run_scenario

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]

WORLD = "frontier_marches"
ARCHERS = ["goblin_archer", "lizardfolk_shaman"]
ARMS = ["own_reach", "old_rule"]
ARCHER_ID, FOE_ID = 9001, 9002  # above every id the world compiles
START, TICKS = 100, 60
HERE, BESIDE, AFAR = (20.0, 20.0), (21.0, 20.0), (23.0, 20.0)
REACH = 3


@pytest.fixture(scope="module")
def compiled_archers() -> dict[str, EntityState]:
    """The first body of each archer archetype the world compiles."""
    bodies = sorted(compile_world(WORLD).entities.values(), key=lambda e: e.id)
    return {name: next(e for e in bodies if (e.identity.properties or {}).get("archetype_id") == name) for name in ARCHERS}


def _restore_the_old_rule(monkeypatch: pytest.MonkeyPatch, arm: str) -> None:
    if arm == "old_rule":
        real = LevelingService.recalculate_combat_stats
        monkeypatch.setattr(LevelingService, "recalculate_combat_stats",
                            staticmethod(lambda *args, **kwargs: real(*args, **{**kwargs, "base_range": 1})))


def _placed(body: EntityState, spot: tuple[float, float]) -> EntityState:
    """``body`` at ``spot`` with nothing under way: no plan, no task and no swing kept from the run it comes from."""
    return replace(body, navigation=NavigationComponent(position=spot), strategic=StrategicComponent(), task=TaskComponent(), action=None)


def _fighting(body: EntityState, quarry: int) -> EntityState:
    """``body`` with a chosen fight against ``quarry``, brave, and with hp already taken from it in the open fight (so it may start on it)."""
    record = FightRecord((FightOpponent(quarry, 1, None, taken=1),), started_tick=START - 1, last_blow_tick=START - 1, own_level=1, own_band=None)
    chosen = choosing(body, quarry)
    return replace(chosen, combat=replace(chosen.combat, fight_record=record),
                   identity=replace(chosen.identity, personality=replace(chosen.identity.personality, bravery=1.0)))


def _the_blow(archer: EntityState) -> AuthoritativeState:
    """The townsperson beside the archer, with the ATK that takes about two fifths of the archer's health in one blow (a wound is over a quarter)."""
    atk = int(0.4 * archer.combat.max_hp) + 2 * archer.combat.def_stat + 2
    bucket = get_faction_semantics_service().get_legacy_faction_bucket("town_council")
    foe = (V2EntityBuilder(FOE_ID).kind("human").location(*BESIDE).identity(faction=bucket, properties={"species_id": "human", "faction_id": "town_council"})
           .lifecycle(active=True).inventory(gold=0).combat(hp=200, max_hp=200, atk=atk, attack_range=1, alive=True, readiness=100.0).build())
    subject = _placed(replace(archer, id=ARCHER_ID), HERE)
    subject = with_graze_chance(replace(subject, combat=replace(subject.combat, readiness=0.0)))  # the one blow must wound, not graze
    land = RegionState(id="land", name="Land", bounds=(0, 0, 40, 40))
    return AuthoritativeState(tick=START, seed=1, entities={ARCHER_ID: subject, FOE_ID: _fighting(foe, ARCHER_ID)}, world_time=DAY_WORLD_TIME,
                              regions={land.id: land})


def _afar(state: AuthoritativeState, *, foe_hp: int, points: int | None = None) -> AuthoritativeState:
    """The wounded archer, whole again in health, chooses the townsperson that now stands 3 tiles off and neither steps nor strikes."""
    archer, foe = state.entities[ARCHER_ID], state.entities[FOE_ID]
    unhit: dict[str, Any] = {"last_attacker_id": None, "last_hit_tick": None, "last_hit_damage": None, "last_hit_attackers": (), "last_hit_damages": ()}
    archer = _fighting(_placed(archer, HERE), FOE_ID)
    archer = replace(archer, combat=replace(archer.combat, hp=archer.combat.max_hp, readiness=100.0, **unhit))
    if points is not None:
        archer = replace(archer, identity=replace(archer.identity, evolution_points=points))
    foe = _placed(foe, AFAR)
    foe = neither_steps_nor_strikes(replace(foe, combat=replace(foe.combat, hp=foe_hp, max_hp=foe_hp, atk=1, **unhit)))
    return replace(state, entities={**state.entities, ARCHER_ID: archer, FOE_ID: foe})


def _tiles(state: AuthoritativeState) -> float:
    here, there = state.entities[ARCHER_ID].navigation.position, state.entities[FOE_ID].navigation.position
    return abs(here[0] - there[0]) + abs(here[1] - there[1])


def _wounded_run(archer: EntityState) -> ScenarioRun:
    state = _the_blow(archer)
    assert archer.combat.range == REACH and not any(archer.equipment.slots.values()), "the reach must be the body's own"
    run = run_scenario(state, ticks=TICKS, observe=lambda s: s.entities[ARCHER_ID].combat,
                       until=lambda s: bool(s.entities[ARCHER_ID].combat.wounds))
    assert run.observed.wounds and run.observed.alive, "the blow never wounded the archer"
    return run


@pytest.mark.parametrize("arm", ARMS)
@pytest.mark.parametrize("name", ARCHERS)
def test_a_wounded_archer_shoots_from_where_it_stands(monkeypatch: pytest.MonkeyPatch, compiled_archers: dict[str, EntityState], name: str, arm: str) -> None:
    _restore_the_old_rule(monkeypatch, arm)
    wounded = _wounded_run(compiled_archers[name])
    assert wounded.observed.range == (REACH if arm == "own_reach" else 1)

    staged = _afar(wounded.final_state, foe_hp=200)
    assert _tiles(staged) == REACH
    run = run_scenario(staged, ticks=TICKS, observe=lambda s: (_tiles(s), s.entities[ARCHER_ID].navigation.position, s.entities[FOE_ID].combat.hp),
                       until=lambda s: s.entities[FOE_ID].combat.hp < 200)
    tiles, spot, hp = run.observed
    if hp >= 200:  # TEMPORARY TRACE
        rows = []

        def _see(s):
            a = s.entities[ARCHER_ID]
            rows.append((s.tick, _tiles(s), a.task.payload.get("action") or a.task.payload.get("reason"), a.action and (a.action.action, a.action.until_tick), a.combat.readiness,
                         a.combat.hp, s.entities[FOE_ID].combat.hp))

        run_scenario(staged, ticks=16, observe=lambda s: None, trace=_see)
        raise AssertionError("\n".join(str(r) for r in rows))
    assert hp < 200, "the archer never hit, so the scene shows nothing"
    assert (tiles, spot == HERE) == ((REACH, True) if arm == "own_reach" else (1, False))


@pytest.mark.parametrize("arm", ARMS)
@pytest.mark.parametrize("name", ARCHERS)
def test_a_level_change_keeps_the_reach(monkeypatch: pytest.MonkeyPatch, compiled_archers: dict[str, EntityState], name: str, arm: str) -> None:
    _restore_the_old_rule(monkeypatch, arm)
    wounded = _wounded_run(compiled_archers[name])
    level = wounded.final_state.entities[ARCHER_ID].identity.evolution_level
    staged = _afar(wounded.final_state, foe_hp=1, points=LevelingService.get_xp_required(level) - 1)

    run = run_scenario(staged, ticks=TICKS, observe=lambda s: s.entities[ARCHER_ID],
                       until=lambda s: s.entities[ARCHER_ID].identity.evolution_level > level)

    assert run.observed.identity.evolution_level > level, "the level never rose, so the scene shows nothing"
    assert run.observed.combat.range == (REACH if arm == "own_reach" else 1)
