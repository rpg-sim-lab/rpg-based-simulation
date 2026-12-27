"""TCK-20261109-STATE-TOWN-CENTER-DEFAULT-IS-A-SENTINEL-A-RETREAT-CAN-AIM-AT: `state.town_center` is None in a world with no town, and no reader turns that into a place."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals.scorers import (
    CombatRetreatScorer,
    RecoverScorer,
    ResolveBlockerScorer,
    TownScorer,
)
from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.models.inventory import ItemStack
from src.core.state import AuthoritativeState, BuildingState, RegionState
from src.core.strategic import REST_HERE_TARGET_ID, BlockerState
from src.core.updates import StateUpdate
from src.engine.cadence import SystemCadence
from src.systems.strategic_systems.redirection import StrategicRedirectionSystem
from src.systems.world_systems.navigation import FlowFieldService
from src.town.town_navigation import TownNavigation
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.scenario import compile_world

pytestmark = [pytest.mark.domain("strategic_cognition"), pytest.mark.level("unit")]

TOWN = (20.0, 20.0)
AT = (50.0, 50.0)


def _body(hp=30, *, blockers=None, loaded=False):
    body = (V2EntityBuilder(1).kind("human").location(*AT).identity(faction=Faction.HERO_GUILD).combat(hp=hp, max_hp=100, alive=True, readiness=100.0)
            .lifecycle(active=True).build())
    if loaded:
        body = replace(body, inventory=replace(body.inventory, items=[ItemStack(item_id="wood", quantity=1)]))
    if blockers:
        body = replace(body, strategic=replace(body.strategic, blockers={b.id: b for b in blockers}))
    return body


def _foe():
    return (V2EntityBuilder(2).kind("goblin").location(AT[0] + 1, AT[1]).identity(faction=Faction.MONSTER_HORDE).combat(hp=100, max_hp=100, alive=True)
            .lifecycle(active=True).build())


def _state(body, *others, town_center=None, buildings=None):
    return AuthoritativeState(tick=100, seed=42, world_time=DAY_WORLD_TIME, entities={e.id: e for e in (body, *others)},
                              buildings=buildings or {}, town_center=town_center)


def test_a_state_with_no_town_has_no_town_centre():
    assert AuthoritativeState(tick=0, seed=1).town_center is None
    assert compile_world("wilderness_survival").town_center is None


def test_the_town_goal_scores_zero_without_a_town_and_aims_at_the_town_with_one():
    body = _body()
    assert TownScorer().score(body, _state(body)).utility == 0.0
    assert TownScorer().score(body, _state(body, town_center=TOWN)).target_pos == TOWN


def test_the_retreat_goal_scores_zero_without_a_town_and_aims_at_the_town_with_one():
    body, foe = _body(hp=10), _foe()
    open_ground = {"open": RegionState(id="open", name="Open", bounds=(0, 0, 100, 100))}  # a way out, so that a flight can be bid
    idle = CombatRetreatScorer().score(body, replace(_state(body, foe, town_center=TOWN), regions=open_ground))
    assert (idle.utility, idle.target_pos) == (0.0, None)  # an idle foe starts no retreat
    struck = replace(body, combat=replace(body.combat, last_attacker_id=2, last_hit_tick=99, last_hit_damage=1, last_hit_attackers=(2,), last_hit_damages=(1,)))
    none = CombatRetreatScorer().score(struck, replace(_state(struck, foe), regions=open_ground))
    assert (none.utility, none.target_pos) == (0.0, None)
    with_town = CombatRetreatScorer().score(struck, replace(_state(struck, foe, town_center=TOWN), regions=open_ground))
    assert with_town.utility > 0 and with_town.target_pos == TOWN


def test_an_explicit_origin_is_still_a_town_centre_as_an_old_checkpoint_holds_it():
    body = _body()
    assert TownScorer().score(body, _state(body, town_center=(0.0, 0.0))).target_pos == (0.0, 0.0)


def test_the_blocker_goal_takes_the_first_blocker_that_has_a_place():
    nowhere = BlockerState(id="b1", kind="gold", subject="bed")
    somewhere = BlockerState(id="b2", kind="access", subject="(3.0, 4.0)")
    body = _body(blockers=[nowhere, somewhere])
    score = ResolveBlockerScorer().score(body, _state(body))
    assert (score.utility, score.target_id, score.target_pos) == (80.0, "b2", (3.0, 4.0))
    with_town = ResolveBlockerScorer().score(body, _state(body, town_center=TOWN))
    assert (with_town.target_id, with_town.target_pos) == ("b2", (3.0, 4.0))  # a town changes nothing
    alone = _body(blockers=[nowhere])
    assert ResolveBlockerScorer().score(alone, _state(alone)).utility == 0.0
    assert ResolveBlockerScorer().score(alone, _state(alone, town_center=TOWN)).utility == 0.0


@pytest.mark.parametrize("hp", [30, 45])
@pytest.mark.parametrize("town_center", [None, TOWN])
def test_no_bed_and_a_threat_beside_the_body_means_no_rest(hp, town_center):
    body = _body(hp=hp)
    assert RecoverScorer().score(body, _state(body, town_center=town_center)).target_id == REST_HERE_TARGET_ID
    assert RecoverScorer().score(body, _state(body, _foe(), town_center=town_center)).utility == 0.0


def test_an_inn_in_reach_stays_a_way_to_recover_beside_a_threat():
    body = replace(_body(), inventory=replace(_body().inventory, gold=10))
    inn = BuildingState(id=10, kind="inn", position=(AT[0] + 3, AT[1]))
    from src.content.perception_settings import perception_settings
    from src.engine.known_places import _building_place, with_known_places
    state = _state(body, _foe(), buildings={10: inn})
    body = with_known_places(body, [_building_place(state, inn,int(state.tick), perception_settings())], 8)
    assert RecoverScorer().score(body, state).target_id == "10"


@pytest.mark.parametrize("town_center", [None, TOWN])
def test_a_loaded_body_with_no_goal_gets_no_walk_target_with_or_without_a_town(town_center):
    body = _body(hp=100, loaded=True)
    update = StrategicRedirectionSystem.enforce(_state(body, town_center=town_center), StateUpdate(), SystemCadence(strategic_intelligence=1))
    navigation = getattr(update.entity_updates.get(1), "navigation", None)
    assert (navigation.target_set if navigation else None) is None


def test_the_town_helpers_name_no_place_without_a_town():
    body = _body()
    state = _state(body)
    assert not TownNavigation.is_in_town(body, state)
    assert FlowFieldService.get_flow_direction(AT, "TOWN", state) is None
