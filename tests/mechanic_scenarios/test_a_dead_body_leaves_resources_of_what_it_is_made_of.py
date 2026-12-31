"""A dead body leaves resources by what it is made of, and they rot with it, through the real kernel with default flags (Bible 03 section 3.3; EXCH-02).

Five kinds starve and a sixth is struck down; the control is the same scene with the body yields switched off, so a body leaves only its meat. A second scene
has a looter at a body that holds hide and bone: what it takes is in its bag and does not rot."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace
from unittest.mock import patch

import pytest

from src.core.builder import V2EntityBuilder
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.state import AuthoritativeState, CorpseState, InventoryComponent,ItemStack, TaskComponent
from src.domains.world_emergence.schema import WorldEventCategory
from tests.helpers.act_proposal_scenes import tuples, with_task
from tests.helpers.entities import make_entity
from tests.helpers.scenario import Arm, compile_world, run_scenario, run_with_control

pytestmark = [pytest.mark.domain("resource"), pytest.mark.level("scenario")]

RESOURCES = ("bone", "hide", "scale", "silk", "slime_gel")
STARVING = {1: ("human", "town_council"), 2: ("wolf", "wild_beast_pack"), 3: ("spider", "wild_beast_pack"), 4: ("slime", "wild_beast_pack"), 5: ("spirit", "wild_beast_pack")}
TROLL, KILLER = 6, 7


def _world(entities, **parts):
    """A compiled world (for its factions and their relations) holding only the staged bodies and corpses."""
    return replace(compile_world("frontier_living_world"), entities=entities, corpses=parts.get("corpses", {}), ground_items={}, resource_nodes={}, world_time=1200)


def _body(entity_id, kind, faction, x, y, **combat):
    return V2EntityBuilder(entity_id).kind(kind).properties({"species_id": kind, "faction_id": faction}).location(x, y).combat(**{"alive": True, "hp": 40, **combat}).build()


def _scene():
    bodies = {i: _body(i, kind, faction, 30.0 * i, 5.0) for i, (kind, faction) in STARVING.items()}
    bodies[TROLL] = _body(TROLL, "troll", "wild_beast_pack", 30.0, 80.0)
    bodies[KILLER] = make_entity(KILLER, kind="human", pos=(31.0, 80.0), hp=500, max_hp=500, atk=200, def_stat=0, readiness=100, attack_range=1,
                                 properties={"species_id": "human", "faction_id": "town_council", "archetype_id": "frontier_guard"})
    return _world(bodies)


def _dying(state):
    entities = {i: replace(e, combat=replace(e.combat, hp=1), biological=replace(e.biological, hunger=100.0)) if i in STARVING else e
                for i, e in state.entities.items()}
    entities[TROLL] = replace(entities[TROLL], combat=replace(entities[TROLL].combat, hp=1))
    hit = replace(entities[KILLER].combat, last_attacker_id=TROLL, last_hit_tick=state.tick - 1, last_hit_damage=1, last_hit_attackers=(TROLL,), last_hit_damages=(1,))
    entities[KILLER] = replace(entities[KILLER], combat=hit, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": TROLL}))
    return replace(state, entities=entities)


def _check_setup(state: AuthoritativeState, arm: Arm) -> bool:
    assert sorted(state.entities) == [1, 2, 3, 4, 5, TROLL, KILLER] and not state.corpses
    assert all(state.entities[i].combat.hp == 1 and state.entities[i].biological.hunger == 100.0 for i in STARVING)
    assert not any(s.item_id in RESOURCES for e in state.entities.values() for s in e.inventory.items), "nobody carries a resource"
    return True


def _left(state):
    """(original body, item, quantity) of every resource on a corpse this tick."""
    return {(c.original_entity_id, s.item_id, s.quantity) for c in state.corpses.values() for s in c.items if s.item_id in RESOURCES}


def _rotted(state):
    return {(int(e.subject), e.payload["item_id"], e.payload["quantity"]) for e in state.recent_world_events
            if e.category == WorldEventCategory.RESOURCE_DECAYED}


@contextmanager
def _no_yields():
    with patch("src.engine.apply_plan.body_yield", lambda entity: []):
        yield


def test_each_body_leaves_its_own_materials_and_they_leave_the_world_with_it():
    run = run_with_control(_scene, ticks=175, stage_treatment=_dying, control_rule_off=_no_yields, check_setup=_check_setup, observe=_rotted,
                           trace=lambda s: (_left(s), {c.original_entity_id for c in s.corpses.values()},
                                            sum(st.quantity for g in s.ground_items.values() for st in g.stack() if st.item_id in RESOURCES)))
    made = set().union(*(left for left, _bodies, _ground in run.treatment.trace))
    assert {1, 2, 3, 4, 5, TROLL} <= set().union(*(bodies for _left_, bodies, _ground in run.treatment.trace)), "six bodies, or this shows nothing"
    assert made == {(1, "bone", 1), (2, "hide", 1), (2, "bone", 1), (3, "silk", 1), (4, "slime_gel", 1), (TROLL, "hide", 2), (TROLL, "bone", 2)}
    assert not run.treatment.final_state.corpses
    assert {(subject - 1000000, item, quantity) for subject, item, quantity in run.treatment.observed} == made
    assert not any(ground for _l, _b, ground in run.treatment.trace), "a resource never falls to the ground"
    assert not any(left for left, _b, _g in run.control.trace) and run.control.observed == set()
    assert any(bodies for _l, bodies, _g in run.control.trace), "the control bodies die too"


def test_what_a_looter_takes_is_in_its_bag_and_does_not_rot():
    compiled = compile_world("frontier_living_world")
    body = tuples(next(e for e in compiled.entities.values() if e.kind == "human" and e.navigation.lodged_in is None))
    tile = (float(int(body.navigation.position[0])), float(int(body.navigation.position[1])))
    looter = replace(body, navigation=replace(body.navigation, position=tile, target=tile, path=[]), biological=replace(body.biological, hunger=0.0),
                     inventory=InventoryComponent(),
                     action=ActionRecord("loot", ActionTarget(TargetSort.CORPSE, 1000051), since_tick=compiled.tick - 9, until_tick=compiled.tick))
    looter = with_task(looter, {"action": "INTERACT", "target_id": 1000051})
    corpse = CorpseState(id=1000051, original_entity_id=51, position=tile, items=[ItemStack("hide", 1), ItemStack("bone", 2)], decay_tick=compiled.tick + 40)
    run = run_scenario(_world({looter.id: looter}, corpses={corpse.id: corpse}), ticks=60, observe=_rotted)
    bag = {(s.item_id, s.quantity) for s in run.final_state.entities[looter.id].inventory.items if s.item_id in RESOURCES}
    assert bag == {("hide", 1), ("bone", 2)}
    assert run.observed == set() and not run.final_state.corpses
