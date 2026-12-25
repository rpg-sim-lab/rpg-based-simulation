"""A body that dies of old age is dead like any other: it reads not alive, leaves one corpse with its goods and its meat, and nothing violent happens (ch02 "Death").

The real kernel with default flags. A human with a named heir, a wolf with none and an undead (a kind that leaves no meat) stand at their maximum age; the control is the
same bodies one tick younger."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.species import species_of
from src.core.death_cause import DeathCause
from src.core.state import InventoryComponent
from tests.helpers.act_proposal_scenes import tuples
from tests.helpers.entities import stack
from tests.helpers.scenario import Arm, compile_world, run_with_control

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("mechanic_scenario")]

PERSON, BEAST, UNDEAD = "person with an heir", "beast without one", "body with no meat"
DYING = (PERSON, BEAST, UNDEAD)


def _scene():
    state = compile_world("frontier_living_world")
    humans = [e for e in state.entities.values() if e.kind == "human"][:2]
    wolf = next(e for e in state.entities.values() if species_of(e) == "wolf")
    undead = next(e for e in state.entities.values() if species_of(e) == "undead")
    bodies = {}
    for body, goods, heir in ((humans[0], [stack("wood", 2)], humans[1].id), (wolf, [stack("iron_ore", 1)], None), (undead, [stack("stone", 1)], None)):
        bodies[body.id] = replace(tuples(body), inventory=InventoryComponent(gold=7, items=goods),
                                  lifecycle=replace(body.lifecycle, heir_entity_id=heir))
    bodies[humans[1].id] = replace(tuples(humans[1]), inventory=InventoryComponent(),
                                   navigation=replace(humans[1].navigation, position=(humans[0].navigation.position[0] + 5, humans[0].navigation.position[1])))
    return replace(state, entities=bodies, corpses={}, ground_items={})


def _aged(short: int):
    """Stage the two dying bodies ``short`` ticks below their maximum age (the heir keeps its age)."""
    def stage(state):
        return replace(state, entities={i: replace(e, lifecycle=replace(e.lifecycle, age_ticks=e.lifecycle.max_age_ticks - short)) if e.inventory.gold else e
                                        for i, e in state.entities.items()})
    return stage


def _ids(state):
    old = [e for e in state.entities.values() if e.inventory.gold]
    person = next(e for e in old if e.kind == "human")
    by_kind = {species_of(e): e.id for e in old}
    return {PERSON: person.id, BEAST: by_kind["wolf"], UNDEAD: by_kind["undead"], "heir": person.lifecycle.heir_entity_id}


def _check_setup(state, arm: Arm) -> bool:
    ids = _ids(state)
    for name in DYING:
        body = state.entities[ids[name]]
        assert body.combat.alive and body.combat.hp > 0 and body.lifecycle.active, name
        assert (body.lifecycle.age_ticks >= body.lifecycle.max_age_ticks) is (arm == "treatment"), name
    assert state.entities[ids[BEAST]].lifecycle.heir_entity_id is None and state.entities[ids[UNDEAD]].lifecycle.heir_entity_id is None
    return True


def _corpses(state, body_id):
    return [c for c in state.corpses.values() if c.original_entity_id == body_id]


def _held(items):
    return sorted((s.item_id, s.quantity) for s in items)


def test_an_old_age_death_is_a_death_for_every_kind():
    run = run_with_control(_scene, ticks=1, stage_treatment=_aged(0), stage_control=_aged(1), observe=lambda s: None, check_setup=_check_setup)
    dead, young, before = run.treatment.final_state, run.control.final_state, run.treatment.initial_state
    ids = _ids(before)
    for name in DYING:
        body = dead.entities[ids[name]]
        assert body.lifecycle.death_record.cause == DeathCause.OLD_AGE and not body.lifecycle.active, name
        assert not body.combat.alive, name
        assert body.combat.hp == 0, name
        assert body.combat.last_attacker_id == before.entities[ids[name]].combat.last_attacker_id, name
        assert len(_corpses(dead, ids[name])) == 1, name
        assert young.entities[ids[name]].combat.alive and not _corpses(young, ids[name]), f"{name} one tick younger lives on"

    estate, = _corpses(dead, ids[PERSON])
    carcass, = _corpses(dead, ids[BEAST])
    assert (estate.gold, [i for i in _held(estate.items) if i[0] != "raw_meat"]) == (0, [("bone", 1)]), "the heir took it: only the body's own bone is there"
    assert (dead.entities[ids["heir"]].inventory.gold, _held(dead.entities[ids["heir"]].inventory.items)) == (7, [("wood", 2)])
    assert carcass.gold == 7 and ("iron_ore", 1) in _held(carcass.items) and any(i == "raw_meat" for i, _ in _held(carcass.items))
    bones, = _corpses(dead, ids[UNDEAD])
    assert (bones.gold, _held(bones.items)) == (7, [("bone", 1), ("stone", 1)]), "a kind without meat leaves its goods and its bone"
    for name in (BEAST, UNDEAD):
        record = dead.entities[ids[name]].inventory
        assert (record.gold, record.items) == (0, []), f"{name}: nothing stays on the dead record"


def test_one_tick_later_the_body_is_still_dead_with_one_corpse():
    run = run_with_control(_scene, ticks=3, stage_treatment=_aged(0), stage_control=_aged(10), observe=lambda s: None, check_setup=lambda s, a: True)
    ids = _ids(run.treatment.initial_state)
    for name in DYING:
        body = run.treatment.final_state.entities[ids[name]]
        assert (body.combat.alive, body.combat.hp) == (False, 0) and len(_corpses(run.treatment.final_state, ids[name])) == 1, name
        assert run.control.final_state.entities[ids[name]].combat.alive, name
