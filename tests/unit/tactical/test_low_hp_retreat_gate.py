"""What is left of the low-hp retreat rows (TCK-20261028-LOW-HP-RETREAT-BRANCH-HOLDS-A-STARVING-SUBJECT-IN-PLACE-BESIDE-A-NON-ACTING-HOSTILE): the low-hp retreat and the panic branch
were deleted with the switch to the scored brain (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA). A hurt body's need against an idle neighbour is in
test_surv07_precedence_grid.py (reading 3); the movement layer's hold is pinned here.
"""
from __future__ import annotations

from dataclasses import replace

from src.core.movement_modes import MovementMode
from tests.helpers.judgement import clock


def test_a_still_foe_that_names_the_hero_but_has_not_hit_or_closed_does_not_hold_the_stored_step():
    """PERC-02b changed expectation (divergence 2.211, amends 2.89): an adjacent foe whose task names the hero but which has neither hit it nor closed onto it is unengaged, so the hero's
    stored step is taken at the movement layer; the same foe after a hit inside the window holds it (the kernel row above)."""
    from src.core.builder import V2EntityBuilder
    from src.core.enums import Faction
    from src.core.state import TaskComponent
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
