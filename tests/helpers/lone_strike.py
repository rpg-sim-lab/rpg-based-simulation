"""One body's first blow on one chosen foe, run on calm land through the real kernel."""
from __future__ import annotations

from dataclasses import replace

from src.content_semantics.faction import get_faction_semantics_service
from src.core.builder import V2EntityBuilder
from src.core.fight import FightOpponent, FightRecord
from src.core.navigation_component import NavigationComponent
from src.core.state import AuthoritativeState, EntityState, RegionState, TaskComponent
from src.core.strategic import StrategicComponent
from tests.helpers.chosen_fight import choosing
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.held_still import neither_steps_nor_strikes
from tests.helpers.scenario import run_scenario

BODY_ID, FOE_ID = 9001, 9002  # above every id a world compiles
START, TICKS = 100, 60
HERE = (20.0, 20.0)
FOE_HP = 200


def _placed(body: EntityState, spot: tuple[float, float]) -> EntityState:
    return replace(body, navigation=NavigationComponent(position=spot), strategic=StrategicComponent(), task=TaskComponent())


def _fighting(body: EntityState, quarry: int) -> EntityState:
    record = FightRecord((FightOpponent(quarry, 1, None, taken=1),), started_tick=START - 1, last_blow_tick=START - 1, own_level=1, own_band=None)
    chosen = choosing(body, quarry)
    return replace(chosen, combat=replace(chosen.combat, fight_record=record),
                   identity=replace(chosen.identity, personality=replace(chosen.identity.personality, bravery=1.0)))


def _facing(body: EntityState, species: str, faction: str, distance: int) -> AuthoritativeState:
    """``body``, as dressed, facing a foe ``distance`` tiles off that neither strikes nor steps."""
    bucket = get_faction_semantics_service().get_legacy_faction_bucket(faction)
    foe = (V2EntityBuilder(FOE_ID).kind(species).location(HERE[0] + distance, HERE[1])
           .identity(faction=bucket, properties={"species_id": species, "faction_id": faction})
           .lifecycle(active=True).inventory(gold=0).combat(hp=FOE_HP, max_hp=FOE_HP, atk=1, attack_range=1, alive=True, readiness=0.0).build())
    foe = neither_steps_nor_strikes(foe)
    striker = _fighting(_placed(replace(body, id=BODY_ID), HERE), FOE_ID)
    striker = replace(striker, combat=replace(striker.combat, readiness=100.0))
    land = RegionState(id="land", name="Land", bounds=(0, 0, 40, 40))
    return AuthoritativeState(tick=START, seed=1, entities={BODY_ID: striker, FOE_ID: foe}, world_time=DAY_WORLD_TIME, regions={land.id: land})


def first_hit(body: EntityState, *, species: str = "human", faction: str = "town_council", distance: int = 1) -> tuple[tuple[float, float], float]:
    """Where the body stands when its first hit lands, and what the hit took."""
    run = run_scenario(_facing(body, species, faction, distance), ticks=TICKS,
                       observe=lambda s: (s.entities[BODY_ID].navigation.position, s.entities[FOE_ID].combat.hp),
                       until=lambda s: s.entities[FOE_ID].combat.hp < FOE_HP)
    spot, hp = run.observed
    assert hp < FOE_HP, "the body never hit, so the scene shows nothing"
    return spot, FOE_HP - hp
