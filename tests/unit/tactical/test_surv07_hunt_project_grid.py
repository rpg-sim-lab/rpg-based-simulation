"""SURV-07 LAW P grid, HUNT rows (TCK-20261031-AN-ENGAGEMENT-OVERRIDES-A-PRESSING-NEED; designer's defect read on 039c148a8, ruling: the gate does not stop a fight with
hostile h when HUNGER is pressing and relation(subject, h) is Relation.PREDATION, the predicate `opening_steps._hunt_step` uses).

Entities come from the compiled `frontier_living_world` (a wolf and a person are both hunters of `small_plant_eater`; a goblin is a faction-hostile non-prey for a person).
The prey is a hostile in sight and not acting. Rows state what the RULING requires; a row that fails on 039c148a8 is the defect, not a changed expectation."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.core.strategic import ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus
from src.engine.appraisal import Relation
from src.engine.executor import LocalSequentialExecutor
from src.engine.hostility import relation
from src.engine.kernel import Kernel
from src.engine.tactical import TacticalDecisionSystem
from src.platform.rng import DeterministicRNG
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.helpers.scenario import DEFAULT_FLAGS, DEFAULT_SEED, compile_world
from src.core.species import species_of
from tests.helpers.judgement import clock

PRESSING_HUNGER, CALM_HUNGER, PRESSING_DEBT = 90.0, 20.0, 95.0
STARVING_HUNGER = 100.0
HUNT_TICKS = 300  # prey that is followed keeps running: the faster wolf reaches it after about 70 ticks, a spider, no faster than its prey, after about 260


@pytest.fixture(scope="module")
def world():
    return compile_world("frontier_living_world", 42)


def _species(world, species):
    return next(e for e in world.entities.values() if species_of(e) == species)


def _at(entity, x, y):
    return replace(entity, navigation=replace(entity.navigation, position=(x, y)))


def _with_project(subject, project_kind, objective_kind, prey):
    obj = ObjectiveState(id="obj_hunt", kind=objective_kind, target=str(prey.id), target_entity_id=prey.id, status=ObjectiveStatus.ACTIVE)
    # The score a hunger project of this pressure is stored with: it is what hunting bids, and a project scored 0 stands still.
    proj = ProjectState(id="proj_hunt", kind=project_kind, status=ProjectStatus.ACTIVE, score=PRESSING_HUNGER, objectives=[obj], active_objective_id=obj.id)
    return replace(subject, strategic=replace(subject.strategic, projects={proj.id: proj}, current_project_id=proj.id, current_objective_id=obj.id))


def _decide(world, hunter_species, *, prey_dx, project=("hunger", ObjectiveKind.REACH_LOCATION), hunger=PRESSING_HUNGER, debt=0.0, extra=(), prey_moving=False, check_prey=True):
    """The hunter at (30, 30), the prey `prey_dx` tiles east; `extra` is [(species, dx, dy)] of other entities."""
    base = _species(world, hunter_species)
    herd = _species(world, "small_plant_eater")
    hunter = replace(_at(base, 30.0, 30.0), biological=replace(base.biological, hunger=hunger, sleep_debt=debt))
    prey = _at(herd, 30.0 + prey_dx, 30.0)
    if prey_moving:  # PERC-02a: the prey took a step on the tick before the decision, so it is heard (a still small prey is perceived only by touch or a strong sense)
        prey = replace(prey, navigation=replace(prey.navigation, last_moved_tick=world.tick))
    assert not check_prey or relation(hunter, prey, state=clock(False, world.tick + 1)) is Relation.PREDATION or hunger < 50.0, "the fixture must make the herd the hunter's prey"
    if project is not None:
        hunter = _with_project(hunter, project[0], project[1], prey)
    ents = {hunter.id: hunter, prey.id: prey}
    for sp, dx, dy in extra:
        e = next(x for x in world.entities.values() if species_of(x) == sp and x.id not in ents)
        ents[e.id] = _at(e, 30.0 + dx, 30.0 + dy)
    state = replace(world, entities=ents, tick=world.tick + 1)
    update = TacticalDecisionSystem.evaluate_entity_intent(state, hunter)
    return (update.task.payload_set if update.task is not None else None) or {}, update, hunter, prey, ents


HUNTERS = ["wolf", "human"]
KIND_STRIKES = {"wolf": "bite"}  # the strike a kind's own row offers it; a blow is the ordinary one or that strike


def _strikes(payload, species, target_id):
    blow = payload.get("action") == "ATTACK" or (payload.get("action") == "SKILL" and payload.get("skill_id") == KIND_STRIKES.get(species))
    return blow and payload.get("target_id") == target_id


@pytest.mark.parametrize("sp", HUNTERS)
def test_hunger_project_on_prey_walks_to_a_moving_prey_at_three_tiles(world, sp):
    """PERC-02a: a still small prey three tiles off is not perceived by a human (see the law row below); a prey that just stepped is heard, so the hunter walks to it."""
    payload, update, hunter, prey, _ = _decide(world, sp, prey_dx=3.0, prey_moving=True)
    assert update.navigation is not None and update.navigation.target_set is not None, f"must walk toward the prey; got {payload}"


def test_a_wolf_walks_to_a_still_small_prey_at_three_tiles_by_scent(world):
    payload, update, hunter, prey, _ = _decide(world, "wolf", prey_dx=3.0)
    assert update.navigation is not None and update.navigation.target_set is not None, f"must walk toward the prey; got {payload}"


def test_a_human_hunter_perceives_a_still_small_prey_at_three_tiles_by_day_but_not_at_fourteen_or_at_night(world):
    """PERC 3a changed expectation (divergence 2.229, AC1/AC2; WITH THE OWNER; it reverses the PERC-02a law of #715 6966454372 that a still small body is perceived only by touch or a strong enough sense):
    an ordinary observer sees a still small body by day out to 13 tiles and at night only to 2. So a human hunter finds a still small prey at three tiles by day, not at fourteen, and not at three by night.
    The moving-prey rows (a prey that just stepped is heard) are unchanged."""
    from src.engine.behavior_consumers import get_entity_signals, get_perception_gate
    state_tick = world.tick + 1
    _, _, hunter, prey, _ = _decide(world, "human", prey_dx=3.0, project=None, check_prey=False)
    gate = get_perception_gate()
    day3 = gate.can_perceive(hunter, get_entity_signals(prey, state_tick), {"distance": 3.0, "reach": 3.0, "night": False})
    assert day3.perceived is True and day3.signals_used == ["visibility"]
    assert relation(hunter, prey, state=clock(False, state_tick)) is Relation.PREDATION
    day14 = gate.can_perceive(hunter, get_entity_signals(prey, state_tick), {"distance": 14.0, "reach": 14.0, "night": False})
    assert day14.perceived is False and day14.signals_used == []
    night3 = gate.can_perceive(hunter, get_entity_signals(prey, state_tick), {"distance": 3.0, "reach": 3.0, "night": True})
    assert night3.perceived is False and night3.signals_used == []
    assert relation(hunter, prey, state=clock(True, state_tick)) is Relation.NONE


@pytest.mark.parametrize("sp", HUNTERS)
def test_hunger_project_on_prey_strikes_it_at_one_tile(world, sp):
    payload, update, hunter, prey, _ = _decide(world, sp, prey_dx=1.0)
    assert _strikes(payload, sp, prey.id), f"got {payload}"


@pytest.mark.parametrize("sp", HUNTERS)
def test_combat_engage_project_on_prey_by_a_hungry_hunter_strikes_it_at_one_tile(world, sp):
    payload, update, hunter, prey, _ = _decide(world, sp, prey_dx=1.0, project=("combat", ObjectiveKind.DEFEAT_ENEMY))
    assert _strikes(payload, sp, prey.id), f"got {payload}"


@pytest.mark.parametrize("sp", ["wolf", "spider"])
def test_a_starving_meat_eater_beside_prey_gets_the_hunt_project_and_strikes_it(world, sp):
    """Nothing is struck without a chosen fight: the strategic pass gives the hunter the hunger project on the prey, and the brain strikes it."""
    wolf = _at(_species(world, sp), 30.0, 30.0)
    wolf = replace(wolf, biological=replace(wolf.biological, hunger=STARVING_HUNGER, sleep_debt=0.0))
    prey = _at(_species(world, "small_plant_eater"), 31.0, 30.0)
    state = replace(world, entities={wolf.id: wolf, prey.id: prey}, world_time=DAY_WORLD_TIME)
    kernel = Kernel(profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=state, rng=DeterministicRNG(DEFAULT_SEED),
                    flags={**DEFAULT_FLAGS, "no_replay": True, "audit_mode": True}, executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    hunted = struck = False
    try:
        for _ in range(HUNT_TICKS):
            kernel.tick_once()
            hunter, quarry = kernel._state.entities[wolf.id], kernel._state.entities.get(prey.id)
            project = hunter.strategic.projects.get(hunter.strategic.current_project_id or "")
            hunted = hunted or (project is not None and project.kind == "hunger" and any(o.target_entity_id == prey.id for o in project.objectives))
            struck = struck or (quarry is not None and quarry.combat.last_attacker_id == wolf.id)
    finally:
        kernel.shutdown()
    assert hunted and struck, f"hunt project on the prey: {hunted}; prey struck by the {sp}: {struck}"


def test_pressing_sleep_only_with_prey_in_view_does_not_engage_it(world):
    """Hunger below the onset (so prey is not a hunger matter), sleep debt pressing: no exemption, the wait stands."""
    payload, update, hunter, prey, _ = _decide(world, "human", prey_dx=1.0, project=None, hunger=CALM_HUNGER, debt=PRESSING_DEBT)
    assert payload.get("action") != "ATTACK", f"got {payload}"


def test_prey_and_a_non_prey_hostile_both_in_view_engages_the_prey_only(world):
    payload, update, hunter, prey, ents = _decide(world, "human", prey_dx=1.0, extra=[("goblin", 0.0, 1.0)])
    goblin_ids = {i for i, e in ents.items() if species_of(e) == "goblin"}
    assert payload.get("action") == "ATTACK" and payload.get("target_id") == prey.id and payload.get("target_id") not in goblin_ids, f"got {payload}"


def test_a_non_prey_non_acting_hostile_alone_is_not_engaged_by_a_pressing_hunter(world):
    base = _species(world, "human")
    hunter = replace(_at(base, 30.0, 30.0), biological=replace(base.biological, hunger=PRESSING_HUNGER, sleep_debt=0.0))
    gob = _at(_species(world, "goblin"), 31.0, 30.0)
    assert relation(hunter, gob, state=clock(False, None)) is not Relation.PREDATION
    state = replace(world, entities={hunter.id: hunter, gob.id: gob}, tick=world.tick + 1)
    update = TacticalDecisionSystem.evaluate_entity_intent(state, hunter)
    payload = (update.task.payload_set if update.task is not None else None) or {}
    assert payload.get("action") != "ATTACK", f"got {payload}"


# ---- the guard: an active need project whose objective names no living target keeps its walk; the exemption does not apply ---------------------------------

def _decide_with_way(world, project_kind, target, *, hunger=PRESSING_HUNGER, prey_dx=1.0, extra_prey_acting=False):
    base = _species(world, "human")
    herd = _species(world, "small_plant_eater")
    hunter = replace(_at(base, 30.0, 30.0), biological=replace(base.biological, hunger=hunger, sleep_debt=0.0))
    prey = _at(herd, 30.0 + prey_dx, 30.0)
    obj = ObjectiveState(id="obj_way", kind=ObjectiveKind.REACH_LOCATION, target=str(target), status=ObjectiveStatus.ACTIVE)
    proj = ProjectState(id="proj_way", kind=project_kind, status=ProjectStatus.ACTIVE, objectives=[obj], active_objective_id=obj.id)
    hunter = replace(hunter, strategic=replace(hunter.strategic, projects={proj.id: proj}, current_project_id=proj.id, current_objective_id=obj.id))
    state = replace(world, entities={hunter.id: hunter, prey.id: prey}, tick=world.tick + 1)
    update = TacticalDecisionSystem.evaluate_entity_intent(state, hunter)
    return (update.task.payload_set if update.task is not None else None) or {}, update


def _an_inn(world):
    return next(b for b in world.buildings.values() if b.kind == "inn")


def test_hunger_project_on_an_inn_stays_on_its_walk_with_prey_adjacent(world):
    inn = _an_inn(world)
    payload, update = _decide_with_way(world, "hunger", inn.id)
    assert payload.get("action") != "ATTACK" and update.navigation is not None and update.navigation.target_set is not None, f"got {payload}"


def test_fatigue_project_with_hunger_pressing_stays_on_its_walk_with_prey_adjacent(world):
    inn = _an_inn(world)
    payload, update = _decide_with_way(world, "fatigue", inn.id)
    assert payload.get("action") != "ATTACK" and update.navigation is not None and update.navigation.target_set is not None, f"got {payload}"


def test_hunger_project_on_a_carcass_stays_on_its_way_with_prey_adjacent(world):
    payload, update = _decide_with_way(world, "hunger", 99999)     # an objective naming a carcass id: no living target
    assert payload.get("action") != "ATTACK", f"got {payload}"


def test_a_hostile_acting_on_a_hungry_hunter_takes_the_normal_path_unchanged(world):
    """Hunger pressing with a hostile ACTING on the subject: `need_yields` is true, so the exemption never applies and the threat is fought as before."""
    from src.core.state import TaskComponent
    base = _species(world, "human")
    hunter = replace(_at(base, 30.0, 30.0), biological=replace(base.biological, hunger=PRESSING_HUNGER, sleep_debt=0.0))
    gob = _at(_species(world, "goblin"), 31.0, 30.0)
    gob = replace(gob, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": hunter.id}))
    # PERC-02b (divergence 2.211): the goblin ACTS on the hunter by the blow it landed, not by its task; the hunter felt a hit from it this tick.
    hunter = replace(hunter, combat=replace(hunter.combat, last_attacker_id=gob.id, last_hit_attackers=(gob.id,), last_hit_tick=world.tick + 1))
    state = replace(world, entities={hunter.id: hunter, gob.id: gob}, tick=world.tick + 1)
    update = TacticalDecisionSystem.evaluate_entity_intent(state, hunter)
    payload = (update.task.payload_set if update.task is not None else None) or {}
    assert payload.get("action") == "ATTACK" and payload.get("target_id") == gob.id, f"got {payload}"


def test_a_hostile_whose_task_names_a_hungry_hunter_but_has_not_hit_or_closed_does_not_take_the_exemption_away(world):
    """PERC-02b changed expectation: the same scene with the goblin's ATTACK as a task only (no blow, no closing step) is not an act, so `need_yields` is false and the hunter stays on its way."""
    from src.core.state import TaskComponent
    base = _species(world, "human")
    hunter = replace(_at(base, 30.0, 30.0), biological=replace(base.biological, hunger=PRESSING_HUNGER, sleep_debt=0.0))
    gob = _at(_species(world, "goblin"), 31.0, 30.0)
    gob = replace(gob, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": hunter.id}))
    state = replace(world, entities={hunter.id: hunter, gob.id: gob}, tick=world.tick + 1)
    update = TacticalDecisionSystem.evaluate_entity_intent(state, hunter)
    payload = (update.task.payload_set if update.task is not None else None) or {}
    assert payload.get("action") != "ATTACK", f"got {payload}"


# ---- the hunt project is not suspended by its own prey, and it ends with its target (designer's condition on the exemption) ------------------------------------

def _suspends(update):
    return update.strategic is not None and bool(update.strategic.projects_add_or_update) and any(
        getattr(p.status, "value", p.status) == "SUSPENDED" for p in update.strategic.projects_add_or_update)


@pytest.mark.parametrize("sp", HUNTERS)
def test_the_hunt_project_stays_current_and_active_with_its_prey_in_view(world, sp):
    payload, update, hunter, prey, _ = _decide(world, sp, prey_dx=1.0)
    assert not _suspends(update), "the hunter's own hunt project must not be suspended by its prey"
    assert update.strategic is None or update.strategic.current_project_id_set != ""


@pytest.mark.parametrize("sp", HUNTERS)
def test_a_combat_engage_project_is_not_suspended_by_the_prey_it_chose(world, sp):
    payload, update, hunter, prey, _ = _decide(world, sp, prey_dx=1.0, project=("combat", ObjectiveKind.DEFEAT_ENEMY))
    assert not _suspends(update), "the body struck is the one the project itself chose"


def test_a_hunt_project_naming_x_pursues_x_and_does_not_strike_a_nearer_prey_y(world):
    base = _species(world, "human")
    herd = [e for e in world.entities.values() if species_of(e) == "small_plant_eater"][:2]
    x, y = _at(herd[0], 33.0, 30.0), _at(herd[1], 31.0, 30.0)
    x = replace(x, navigation=replace(x.navigation, last_moved_tick=world.tick))  # PERC-02a: x (three tiles off) just stepped, so it is heard; y is still and touched at one tile
    hunter = replace(_at(base, 30.0, 30.0), biological=replace(base.biological, hunger=PRESSING_HUNGER, sleep_debt=0.0))
    hunter = _with_project(hunter, "hunger", ObjectiveKind.REACH_LOCATION, x)
    state = replace(world, entities={hunter.id: hunter, x.id: x, y.id: y}, tick=world.tick + 1)
    update = TacticalDecisionSystem.evaluate_entity_intent(state, hunter)
    payload = (update.task.payload_set if update.task is not None else None) or {}
    assert not _suspends(update)
    assert payload.get("target_id") == x.id and update.navigation is not None and update.navigation.target_set is not None, f"got {payload}"


def _hunter_with_hunt(world, prey_alive=True, prey_dx=1.0):
    base = _species(world, "human")
    herd = _species(world, "small_plant_eater")
    hunter = replace(_at(base, 30.0, 30.0), biological=replace(base.biological, hunger=PRESSING_HUNGER, sleep_debt=0.0))
    prey = _at(herd, 30.0 + prey_dx, 30.0)
    if not prey_alive:
        prey = replace(prey, combat=replace(prey.combat, alive=False, hp=0))
    hunter = _with_project(hunter, "hunger", ObjectiveKind.REACH_LOCATION, prey)
    return replace(world, entities={hunter.id: hunter, prey.id: prey}, tick=world.tick + 1), hunter, prey


def test_the_hunt_objective_ends_with_its_target_dead_gone_or_out_of_perception(world):
    """Pins `_hunt_step`'s docstring ("the objective ends with its target") against the lifecycle predicate the evaluator and the work queue share."""
    from src.core.combat_constants import ENTITY_TARGET_PERCEPTION_RADIUS
    from src.core.strategic import ObjectiveStatus, ProjectStatus
    from src.systems.strategic_systems.entity_target_objective import objective_outcome
    for kwargs, expected in (({"prey_alive": False}, (ObjectiveStatus.RESOLVED, ProjectStatus.COMPLETED)),
                             ({"prey_dx": ENTITY_TARGET_PERCEPTION_RADIUS + 5.0}, (ObjectiveStatus.FAILED, ProjectStatus.ABANDONED))):
        state, hunter, prey = _hunter_with_hunt(world, **kwargs)
        project = hunter.strategic.projects[hunter.strategic.current_project_id]
        out = objective_outcome(hunter, state, project, project.objectives[0])
        assert out is not None and (out.objective, out.project) == expected, kwargs
    state, hunter, prey = _hunter_with_hunt(world)
    project = hunter.strategic.projects[hunter.strategic.current_project_id]
    assert objective_outcome(hunter, state, project, project.objectives[0]) is None     # alive and in view: it holds
    gone = replace(state, entities={hunter.id: hunter})
    out = objective_outcome(hunter, gone, project, project.objectives[0])
    assert out is not None and out.project == ProjectStatus.ABANDONED


def test_the_evaluator_clears_the_current_project_when_the_prey_dies(world):
    from src.core.strategic import ProjectStatus
    from src.systems.strategic_systems.intelligence import StrategicIntelligenceSystem
    state, hunter, prey = _hunter_with_hunt(world, prey_alive=False)
    up = StrategicIntelligenceSystem.evaluate_strategic_intent(state, hunter, force=True)
    assert up.current_project_id_set == "" and up.current_objective_id_set == "", "no stuck current project"
    assert up.projects_add_or_update and up.projects_add_or_update[0].status == ProjectStatus.COMPLETED, "no orphan: the project is COMPLETED"


def test_one_decision_reads_every_body_with_the_same_inputs_the_hostile_list_and_the_predation_relation_agree(world):
    """PERC-02a rule (rpg-designer 2026-11-18): within ONE decision every perception read of another body uses the same inputs (tick, night, reach). A mover three tiles off (heard) and a still body one
    tile off (touched) are both in the hostile list `classify_neighbours` builds AND both read as prey through `relation`; neither read may disagree about who is perceived."""
    from src.core.calendar import is_night
    from src.engine.hostility import source_identity
    from src.engine.tactical_avoid import classify_neighbours
    base, herd = _species(world, "human"), [e for e in world.entities.values() if species_of(e) == "small_plant_eater"][:2]
    hunter = replace(_at(base, 30.0, 30.0), biological=replace(base.biological, hunger=PRESSING_HUNGER, sleep_debt=0.0))
    tick = world.tick + 1
    mover = replace(_at(herd[0], 33.0, 30.0), navigation=replace(_at(herd[0], 33.0, 30.0).navigation, last_moved_tick=tick - 1))
    still = _at(herd[1], 31.0, 30.0)
    night = is_night(world.world_time)
    hostiles = classify_neighbours(hunter, [mover, still], source_identity(hunter), clock(night, tick)).hostiles
    prey = [h for h in hostiles if relation(hunter, h, state=clock(night, tick)) is Relation.PREDATION]
    assert {h.id for h in hostiles} == {mover.id, still.id}
    assert {h.id for h in prey} == {h.id for h in hostiles}, "the predation relation must perceive exactly who the hostile list perceived"
