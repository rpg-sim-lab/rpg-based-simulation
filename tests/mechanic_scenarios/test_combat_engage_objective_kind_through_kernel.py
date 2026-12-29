"""A won ``COMBAT_ENGAGE`` goal reaches the project as a ``DEFEAT_ENEMY`` objective, through the real pipeline
(TCK-20261002-GOAL-WINNER-CONSUMPTION-DISCARDS-DECIDED-OBJECTIVE-KIND, test_plan.md T3/T4).

World: ``mechanic_scenario_combat_judgement_withdrawal`` -- goblin_warband vs orc_clan, which the content
catalog calls hostile, two tiles apart. Before the fix the same run materialised these objectives as
``reach_location``; the resolver is never consulted on this path, so only a real ``Kernel.tick_once()`` proves
the wiring.

Deliberately NOT asserted here: that a decision-path attack resolves. Measured on this world, 300 ticks: the
two entities are tactically evaluated twice and then chase each other's last position without ever attacking.
That is ``TCK-20261002-COMBAT-OBJECTIVE-TARGETS-ENTITY-VIA-FIXED-POINT-AND-NEVER-TERMINATES`` (entity id used as
a fixed-point target), which this ticket's plan forbids fixing here.
"""
import os
from dataclasses import fields, replace

from src.config.profiles import PROD_SMALL
from src.core.held_intent import HeldAction
from src.core.models.inventory import ItemStack
from src.core.region_resolution import world_extent
from src.core.strategic import ObjectiveKind
from src.domains.combat_engagement.memory_store import opponent_subject_key
from src.domains.combat_engagement.schema import OpponentModel
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.repository import WorldRepository
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.helpers.scenario import empty_inventories
from tests.mechanic_scenarios.test_entity_target_navigation_tracks_live_position_through_kernel import (
    FULL_LOAD,
)

WORLD_ID = "mechanic_scenario_combat_judgement_withdrawal"
SEED = 42


def _equal_and_met(state, bravery):
    """Body 1 is given body 2's fighting numbers, each has met the other, so each judges its foe equal, and both have ``bravery`` (a compiled scene body has 0, the most timid)."""
    one, two = state.entities[1], state.entities[2]
    one = replace(one, combat=replace(one.combat, hp=two.combat.hp, max_hp=two.combat.max_hp, atk=two.combat.atk, def_stat=two.combat.def_stat))
    bodies = dict(state.entities)
    for body, other_id in ((one, 2), (two, 1)):
        met = OpponentModel(subject_key=opponent_subject_key(other_id), estimated_power=1.0, uncertainty=0.5, confidence=0.5, outcomes=())
        memory = body.cognition.memory
        stats = {**memory.combat.opponent_stats, met.subject_key: met}
        identity = replace(body.identity, personality=replace(body.identity.personality, bravery=bravery))
        bodies[body.id] = replace(body, identity=identity, cognition=replace(body.cognition, memory=replace(memory, combat=replace(memory.combat, opponent_stats=stats))))
    return replace(state, entities=bodies)


BRAVE_ENOUGH, TIMID = 0.7, 0.1
NO_REPICK_TICKS = 60
OPEN_GROUND_MARGIN = 120
REGION_CACHES = ("_regions_global_bounds", "_region_list_cache", "_region_index_cache", "_building_region_map_cache", "_readonly_cache", "_readonly_entities_cache")


def _on_open_ground(state):
    """Every region widened by OPEN_GROUND_MARGIN on each side, so that neither body reaches the world's edge in the window."""
    m = OPEN_GROUND_MARGIN
    regions = {key: replace(r, bounds=(r.bounds[0] - m, r.bounds[1] - m, r.bounds[2] + m, r.bounds[3] + m)) for key, r in state.regions.items()}
    return replace(state, regions=regions, **{f.name: None for f in fields(state) if f.init and f.name in REGION_CACHES})


def _loaded(state, body_id):
    """``body_id`` under a full load: at one pace a foe that begins beside a fleeing body strikes it at every step, until it turns and fights."""
    body = state.entities[body_id]
    return replace(state, entities={**state.entities, body_id: replace(body, inventory=replace(body.inventory, items=[ItemStack("iron_ore", FULL_LOAD)]))})


def _kernel(bravery, open_ground=False):
    repo = WorldRepository(os.path.join("data", "worlds"))
    spec, context = repo.load_world_with_context(WORLD_ID)
    state, _report = WorldCompiler.compile(spec, SEED, context=context)
    # The scenario stages two fighters with nothing in their packs; since inventory profiles are applied at compile (owner decision 34)
    # they would otherwise carry their profile coin and items. Staging only, no assertion changed.
    state = _equal_and_met(empty_inventories(state), bravery)
    if open_ground:
        state = _loaded(_on_open_ground(state), 1)
    return Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED),
                  flags={"no_frame_pacing": True, "no_replay": True}, executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())


def _run(ticks: int):
    kernel = _kernel(BRAVE_ENOUGH)
    objectives = {}
    answered = False  # body 1, once struck, issued a swing at body 2
    taken_up, swung = set(), set()  # bodies that had a project or a held strike on the other; bodies that issued a blow at the other
    try:
        for _ in range(ticks):
            kernel.tick_once()
            first = kernel._state.entities[1]
            if 2 in first.combat.last_hit_attackers and first.task.payload.get("action") in ("ATTACK", "SKILL") and first.task.payload.get("target_id") == 2:
                answered = True
            for eid, other in ((1, 2), (2, 1)):
                body = kernel._state.entities[eid]
                held = body.task.held_intent
                if held is not None and held.action is HeldAction.STRIKE and held.subject is not None and other in held.subject.ids:
                    taken_up.add(eid)
                if body.task.payload.get("action") in ("ATTACK", "SKILL") and body.task.payload.get("target_id") == other:
                    swung.add(eid)
            for entity in kernel._state.entities.values():
                for project in entity.strategic.projects.values():
                    if str(getattr(project.kind, "value", project.kind)) == "combat_engage":
                        for obj in project.objectives:
                            objectives[(entity.id, obj.id)] = (obj.kind, str(obj.target))
    finally:
        kernel.shutdown()
    taken_up |= {eid for (eid, _), (_, target) in objectives.items() if target == str(3 - eid)}
    return objectives, answered, taken_up, swung


def test_won_combat_engage_materialises_a_defeat_enemy_objective_targeting_the_hostile():
    """An equal with a way out runs from a struck blow and a cornered one strikes back (ch02, "Flight or strike"). So the struck equal that did not pick the
    fight runs first: it may hold a strike on the other without ever having the fight as a project."""
    objectives, answered, taken_up, swung = _run(40)

    assert objectives, "COMBAT_ENGAGE must win for a catalog-hostile pair"
    assert {kind for kind, _ in objectives.values()} == {ObjectiveKind.DEFEAT_ENEMY}
    assert taken_up == {1, 2}, f"each has the fight as a project or holds a strike on the other: {taken_up}"
    assert swung == {1, 2}, f"each issues a blow at the other: {swung}"
    assert answered, "the struck body answers by a strike"


def test_objective_materialisation_is_deterministic():
    assert _run(40) == _run(40)


def test_control_a_timid_body_that_breaks_off_leaves_the_foe_alone():
    """Equals of low bravery on open ground: a timid body that breaks off leaves the foe alone, and does not take it up again for NO_REPICK_TICKS ticks.
    The other may press on."""
    kernel = _kernel(TIMID, open_ground=True)
    broke_off, seen, again, on_edge = {}, set(), [], []
    try:
        for tick in range(40 + NO_REPICK_TICKS):
            kernel.tick_once()
            x_min, y_min, x_max, y_max = world_extent(kernel._state)
            for eid, other in ((1, 2), (2, 1)):
                body = kernel._state.entities[eid]
                x, y = body.navigation.position
                if x in (x_min, x_max) or y in (y_min, y_max):
                    on_edge.append((tick, eid))
                held = body.task.held_intent
                on_other = held is not None and held.subject is not None and other in held.subject.ids
                picks = {(eid, p.id) for p in body.strategic.projects.values() if str(getattr(p.kind, "value", p.kind)) == "combat_engage"}
                strikes = {(eid, held.since_tick)} if on_other and held.action is HeldAction.STRIKE else set()
                since = broke_off.get(eid)
                # A hold kept after the foe steps away is the same take, so only a new one counts.
                if since is not None and tick - since <= NO_REPICK_TICKS and (picks | strikes) - seen:
                    again.append((tick, eid))
                if since is None and on_other and held.action in (HeldAction.FLEE, HeldAction.KEEP_AWAY):
                    broke_off[eid] = tick
                seen |= picks | strikes
    finally:
        kernel.shutdown()

    assert not on_edge, f"setup: nobody stands on the world's edge: {on_edge[:10]}"
    assert broke_off and min(broke_off.values()) < 40, f"setup: a body turns away early: {broke_off}"  # the other may press on and turn later
    assert not again, f"the same foe was taken up again: {again}"
