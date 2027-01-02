"""What is left of the low-hp retreat rows (TCK-20261028-LOW-HP-RETREAT-BRANCH-HOLDS-A-STARVING-SUBJECT-IN-PLACE-BESIDE-A-NON-ACTING-HOSTILE): the low-hp retreat and the panic branch
were deleted with the switch to the scored brain (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA). A hurt body's need against an idle neighbour is in
test_surv07_precedence_grid.py (reading 3); the movement layer's hold and the acting-hostile rows of a badly hurt body are pinned here.
"""
from __future__ import annotations

from dataclasses import replace

from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.movement_modes import MovementMode
from src.core.state import AuthoritativeState, RegionState, TaskComponent
from src.engine.decision.danger_reading import read_danger
from src.engine.decision.decide import decide
from src.engine.kernel import Kernel
from tests.meal_values import EAT_PRICE_GOLD
from src.engine.tactical import TacticalDecisionSystem
from src.platform.rng import DeterministicRNG
from tests.helpers.judgement import clock
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.unit.engine.lodging_kernel import hero, profile
from tests.unit.tactical.test_surv07_precedence_grid import ATTACKS_THE_HERO, INN_ID, PRESSING_HUNGER, _hungry_hero, _struck

HP = 8  # of 85 in the decide rows: under 15%
OPEN_GROUND = {"open": RegionState(id="open", name="open", bounds=(0, 0, 80, 80))}


def _hurt_beside_an_acting_hostile(regions, struck=False, foe_kind="MONSTER", foe_task=ATTACKS_THE_HERO):
    """A badly hurt, hungry hero at the inn with a far stronger hostile adjacent that has just stepped closer (``foe_task`` None: only stands there), or,
    ``struck``, has just hit it."""
    state, me = _hungry_hero(PRESSING_HUNGER, hostile_at=(39.0, 30.0), hostile_task=foe_task)
    me = replace(me, combat=replace(me.combat, hp=HP))
    state = replace(state, entities={**state.entities, me.id: me, 2: replace(state.entities[2], kind=foe_kind)}, regions=regions)
    if struck:
        state, me = _struck(state, me)
    reading = read_danger(me, state)
    assert [t.body.id for t in reading.threats] == [2], "the hostile must be read as a threat"
    update = TacticalDecisionSystem.evaluate_entity_intent(state, me)
    payload = (update.task.payload_set if update.task is not None else None) or {}
    return payload, decide(me, state, reading).answers


def test_a_hungry_badly_hurt_body_with_no_way_out_begins_no_meal_beside_a_closing_hostile_and_eats_once_it_stands_still():
    """A cornered body gives a closing foe no strike (ruling F3), and no meal begins while an enemy that can strike it acts: it waits, then eats."""
    payload, answers = _hurt_beside_an_acting_hostile(regions={})
    assert answers.chance_to_get_away == 0.0, "the row must have no way out"
    assert payload == {}, f"got {payload}"
    after, _ = _hurt_beside_an_acting_hostile(regions={}, foe_task=None)
    assert after.get("action") == "EAT" and after.get("target_id") == INN_ID, f"got {after}"


def test_a_hungry_badly_hurt_body_with_no_way_out_strikes_a_hostile_engaged_with_it():
    payload, answers = _hurt_beside_an_acting_hostile(regions={}, struck=True)
    assert answers.chance_to_get_away == 0.0, "the row must have no way out"
    assert payload.get("action") == "ATTACK" and payload.get("target_id") == 2, f"got {payload}"


def test_a_hungry_badly_hurt_body_with_a_way_out_flees_an_acting_hostile_and_does_not_eat():
    """The hostile is a troll, slower than the hero (1.75 ticks a tile to 1.25), so no blow is expected on the way."""
    payload, answers = _hurt_beside_an_acting_hostile(regions=OPEN_GROUND, foe_kind="troll")
    assert answers.chance_to_get_away > 0.0, "the row must have a way out"
    assert payload.get("reason") == "FLEE_THREAT" and payload.get("action") != "EAT", f"got {payload}"


def test_a_hungry_badly_hurt_body_strikes_an_acting_hostile_that_is_not_slower():
    """A way out, but blows on the way against 8 health: flight looks worse than the strike."""
    payload, answers = _hurt_beside_an_acting_hostile(regions=OPEN_GROUND)
    assert answers.chance_to_get_away > 0.0, "the row must have a way out"
    assert payload.get("action") == "ATTACK" and payload.get("target_id") == 2, f"got {payload}"


def test_a_badly_hurt_body_with_no_way_out_beside_an_acting_hostile_does_not_walk_its_stored_target():
    """A real Kernel: hp 8 of 100, an adjacent hostile that has hit it, a region of its own tile only (nowhere to go) and a stored walk target elsewhere. It stays on its tile."""
    me = hero(1, (15.0, 15.0), debt=0.0, gold=EAT_PRICE_GOLD, action=None, project=False)
    me = replace(me, combat=replace(me.combat, hp=8, max_hp=100, def_stat=50, last_hit_tick=1, last_hit_attackers=(2,)),
                 navigation=replace(me.navigation, movement_mode=MovementMode.WANDER, target=(25.0, 25.0)))
    foe = (V2EntityBuilder(2).kind("MONSTER").location(15.0, 16.0).identity(faction=Faction.MONSTER_HORDE)
           .combat(hp=300, max_hp=300, atk=1, def_stat=5, alive=True, readiness=100.0).navigation(movement_mode=MovementMode.WANDER).lifecycle(active=True).build())
    foe = replace(foe, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": 1}))
    pen = RegionState(id="pen", name="pen", bounds=(15, 15, 15, 15))
    state = AuthoritativeState(tick=1, seed=1, entities={1: me, 2: foe}, regions={"pen": pen}, next_entity_id=3, next_node_id=1000,
                               terrain={(x, y): "plain" for x in range(30) for y in range(30)})
    assert decide(me, state, read_danger(me, state)).answers.chance_to_get_away == 0.0, "the row must have no way out"
    k = Kernel(profile(), state, DeterministicRNG(1), governor=PinnedNormalGovernor(), flags={"no_frame_pacing": True})
    try:
        for _ in range(16):
            k.tick_once()
            body = k._state.entities[1]
            assert body.combat.alive and body.navigation.position == (15.0, 15.0), f"at {body.navigation.position}, hp {body.combat.hp}, tick {k._state.tick}"
    finally:
        k.shutdown()


def test_a_still_foe_that_names_the_hero_but_has_not_hit_or_closed_does_not_hold_the_stored_step():
    """PERC-02b changed expectation (divergence 2.211, amends 2.89): an adjacent foe whose task names the hero but which has neither hit it nor closed onto it is unengaged, so the hero's
    stored step is taken at the movement layer; the same foe after a hit inside the window holds it (the kernel row above)."""
    from src.engine.candidate_selector import MovementCandidateSelector as MCS

    me = V2EntityBuilder(1).kind("hero").location(15.0, 15.0).identity(faction=Faction.HERO_GUILD).combat(hp=8, max_hp=100, alive=True, readiness=100.0).lifecycle(active=True).build()
    me = replace(me, navigation=replace(me.navigation, movement_mode=MovementMode.WANDER, target=(25.0, 25.0)))
    foe = V2EntityBuilder(2).kind("MONSTER").location(15.0, 16.0).identity(faction=Faction.MONSTER_HORDE).combat(hp=300, max_hp=300, alive=True, readiness=100.0).lifecycle(active=True).build()
    foe = replace(foe, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": 1}))
    ents = {1: me, 2: foe}
    assert MCS.movement_target(me, None, ents, MCS.position_index(ents), context=clock(False, 50)) == (25.0, 25.0)
    struck = replace(me, combat=replace(me.combat, last_hit_tick=48, last_hit_attackers=(2,)))
    ents = {1: struck, 2: foe}
    assert MCS.movement_target(struck, None, ents, MCS.position_index(ents), context=clock(False, 50)) is None
