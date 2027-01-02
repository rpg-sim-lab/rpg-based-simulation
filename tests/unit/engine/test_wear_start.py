"""What the action step and the brain refuse a putting on for, and why an act says it is not open (TCK-20270102-CHANGING-GEAR-TAKES-TIME)."""
from dataclasses import replace

import pytest

from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.state import (
    AuthoritativeState,
    EquipSlot,
    ItemStack,
    RegionState,
    ResourceNodeState,
)
from src.core.updates import EntityUpdate, StateUpdate, TaskUpdate
from src.engine.pipeline_phases.body_actions import BodyActionPhase
from src.engine.tactical_rest import HARMFUL_LAND_KEY, UNDER_BLOWS_KEY, gear_at_hand

BODY, FOE, NODE, TICK = 1, 2, 9, 100
_ASK = TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "EQUIP", "what": "iron_sword"})


def _body(*carried, worn=None):
    one = (V2EntityBuilder(BODY).kind("human").properties({"species_id": "human"}).identity(faction=Faction.HERO_GUILD).location(2.0, 2.0)
           .combat(hp=100, max_hp=100, readiness=40.0).inventory(items=[ItemStack(item, 1) for item in carried or ("iron_sword",)])
           .lifecycle(active=True).build())
    return replace(one, equipment=replace(one.equipment, slots=worn or {}))


def _striker():
    foe = (V2EntityBuilder(FOE).kind("goblin").identity(faction=Faction.MONSTER_HORDE).location(3.0, 2.0)
           .combat(hp=20, max_hp=20, atk=1, attack_range=1).lifecycle(active=True).build())
    body = _body()
    return replace(body, combat=replace(body.combat, last_hit_tick=TICK - 1, last_hit_attackers=(FOE,))), foe


def _state(body, *, others=(), hazard=0.0, **world):
    land = RegionState(id="land", name="Land", bounds=(0, 0, 40, 40), hazard_level=hazard, hazard_kind="NATURAL_TERRAIN")
    return AuthoritativeState(tick=TICK, seed=1, entities={o.id: o for o in (body, *others)}, regions={"land": land}, **world)


def _run(state, task=None):
    update = StateUpdate(entity_updates={BODY: EntityUpdate(entity_id=BODY, task=task)} if task else {})
    return BodyActionPhase.run(state, update)


@pytest.mark.parametrize("struck", [True, False], ids=["under_blows", "control_no_striker"])
def test_the_action_step_refuses_to_begin_under_blows(struck):
    body, foe = _striker()
    out = _run(_state(body, others=(foe,) if struck else ()), _ASK)

    turn = out.entity_updates[BODY]
    assert (turn.action is None) is struck
    assert out.rejections_delta == ({UNDER_BLOWS_KEY: 1} if struck else {})


@pytest.mark.parametrize("hazard", [2.0, 0.0], ids=["harmful_land", "control_harmless_land"])
def test_nothing_is_put_on_on_land_that_harms(hazard):
    state = _state(_body(), hazard=hazard)

    out = _run(state, _ASK)

    assert (out.entity_updates[BODY].action is None) is (hazard > 0)
    assert out.rejections_delta == ({HARMFUL_LAND_KEY: 1} if hazard > 0 else {})
    assert (gear_at_hand(state, state.entities[BODY]) is None) is (hazard > 0), "the brain asks the same before it offers"


@pytest.mark.parametrize("carried,reason", [(("iron_sword",), "ACTION_ITEM_NOT_WORTH_WEARING"), (("wood",), "ACTION_SOURCE_MISSING")],
                         ids=["carried_but_worse_than_the_worn", "not_carried"])
def test_a_running_putting_on_says_why_it_stops(carried, reason):
    better = {EquipSlot.MAIN_HAND: "steel_sword"}
    record = ActionRecord("put_on_weapon", ActionTarget(TargetSort.SELF, BODY), since_tick=TICK - 1, until_tick=TICK + 3, what="iron_sword")
    body = replace(_body(*carried, "steel_sword", worn=better), action=record)

    assert _run(_state(body)).rejections_delta.get(reason) == 1


def test_a_gathering_this_body_may_not_do_says_so():
    node = ResourceNodeState(id=NODE, kind="wood_node", position=(2.0, 2.0), yields_item="wood", remaining_charges=1, max_charges=1, required_ticks=10)
    wolf = replace(_body(), kind="wolf", identity=replace(_body().identity, properties={"species_id": "wolf"}),
                   action=ActionRecord("harvest_light", ActionTarget(TargetSort.NODE, NODE), since_tick=TICK - 1, until_tick=TICK + 3))

    assert _run(_state(wolf, resource_nodes={NODE: node})).rejections_delta.get("ACTION_CANNOT_GATHER") == 1
