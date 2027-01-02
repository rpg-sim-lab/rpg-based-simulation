"""TCK-20261031-A-RETREAT-PROJECT-OUTLIVES-ITS-THREAT, commit 2: a COMBAT_RETREAT project completes when its threat is gone AND the subject is clear of it.

The end is `objective_outcome`'s retreat branch (shared by the evaluator and the strategic work queue): COMPLETED with the typed end THREAT_CLEARED once `present_threat_to` is false
and the subject has reached the destination or stayed clear for CLEAR_TICKS (the window itself is tested in test_retreat_clear_window.py; here a project whose window has run is built with `_clear`). The retreat here is created through the real selection path (a wounded hero a hostile has struck), never hand-built, so a
GoalKind-vs-ProjectKind or string-vs-enum mismatch cannot skip the branch unseen.
An idle hostile does not start a retreat, so the path is given a blow from it; the blow is taken off again afterwards, so the hostile of the returned scene is idle unless a row makes it act.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.core.combat_constants import CLEAR_TICKS
from src.core.held_intent import HeldAction
from src.core.state import AuthoritativeState, BuildingState, RegionState
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectState,
    ProjectStatus,
    is_live_project,
)
from src.core.updates import EntityUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.decision.danger_reading import read_danger
from src.engine.decision.decide import carry_on_proposal, decide
from src.engine.known_places import _building_place, with_known_places
from src.engine.need_wake import NEED_WAKE_CADENCE
from src.engine.service_admission import admits_at
from src.engine.tactical import TacticalDecisionSystem
from src.systems.strategic_systems.entity_target_objective import (
    ObjectiveOutcome,
    close_entity_target_project,
    entity_target_outcome,
    objective_outcome,
)
from src.systems.strategic_systems.intelligence import StrategicIntelligenceSystem
from src.systems.strategic_systems.work_queue import StrategicWorkQueue
from tests.helpers.clock import DAY_WORLD_TIME

TICK = 60
_OPEN_GROUND = {"open": RegionState(id="open", name="Open", bounds=(-50, -50, 50, 50))}  # a way out, so that a flight can be bid


def _clear(project):
    """The retreat project with its clear window already run: no present threat for CLEAR_TICKS ticks up to TICK."""
    return replace(project, cleared_since=TICK - CLEAR_TICKS)


def _entity(eid, faction, pos, hp=100):
    role = EntityRole.HERO if faction == Faction.HERO_GUILD else EntityRole.MONSTER
    return (
        V2EntityBuilder(eid).kind("hero" if role == EntityRole.HERO else "monster").location(*pos).identity(role=role, faction=faction)
        .combat(hp=hp, max_hp=100, attack_range=1, readiness=100.0, alive=hp > 0).lifecycle(active=True).build()
    )


def _state(*entities, tick=TICK):
    return AuthoritativeState(tick=tick, seed=42, world_time=tick, entities={e.id: e for e in entities}, regions=_OPEN_GROUND, town_center=(0.0, 0.0))


def _struck(body, tick=TICK):
    """``body`` as hit by entity 2 on the tick before ``tick``."""
    return replace(body, combat=replace(body.combat, last_hit_tick=tick - 1, last_attacker_id=2, last_hit_attackers=(2,), last_hit_damages=(1,), last_hit_damage=1))


def _hero(foe_pos=(10.0, 11.0)):
    """A wounded hero with a retreat project the real selection path created when a hostile struck it, plus that hostile, idle again."""
    hero = _entity(1, Faction.HERO_GUILD, (10.0, 10.0), hp=10)
    foe = _entity(2, Faction.MONSTER_HORDE, foe_pos)
    struck = _struck(hero)
    update = StrategicIntelligenceSystem.evaluate_strategic_intent(_state(struck, foe), struck, force=True)
    retreats = [p for p in update.projects_add_or_update if p.kind == GoalKind.COMBAT_RETREAT]
    assert retreats, "a wounded hero struck by a hostile must adopt a retreat (non-vacuous setup)"
    project = retreats[0]
    strategic = replace(hero.strategic, projects={project.id: project}, current_project_id=project.id, current_objective_id=project.active_objective_id)
    return replace(hero, strategic=strategic), foe, project


def _objective(project):
    return next(o for o in project.objectives if o.id == project.active_objective_id)


def test_the_retreat_the_selection_path_creates_is_a_combat_retreat_project_with_no_entity_target():
    _hero_with_project, _foe, project = _hero()
    assert project.kind == GoalKind.COMBAT_RETREAT and project.status == ProjectStatus.ACTIVE
    assert _objective(project).target_entity_id is None


def test_beside_an_idle_hostile_the_brain_keeps_away_until_recover_is_applied_then_carries_it_on():
    """No retreat starts for a hostile that does nothing. The body as the pass finds it keeps away; with a RECOVER project already held, carrying it on (72: hp 10 of 100) outbids keeping away (50).
    A new RECOVER is not adopted beside the foe: a known danger prices a place that is within 5 tiles and not farther than the body stands now, so resting where it stands is dear.
    A bed is in reach and the inn serves this body (a human that can pay)."""
    hero = _entity(1, Faction.HERO_GUILD, (10.0, 10.0), hp=10)
    hero = replace(hero, kind="human", inventory=replace(hero.inventory, gold=10))  # the species is the body's kind
    foe = _entity(2, Faction.MONSTER_HORDE, (10.0, 11.0))
    inn = BuildingState(id=20003, kind="inn", position=(10.0, 10.0), functional=True)
    hero = with_known_places(hero, [_building_place(_state(hero, foe), inn, TICK, perception_settings())], 8)   # told of the inn
    state = replace(_state(hero, foe), buildings={inn.id: inn})
    assert admits_at(hero, inn, "REST", state), "setup: the inn serves this body"
    beside = StrategicIntelligenceSystem.evaluate_strategic_intent(state, hero, force=True)
    assert not {p.kind for p in beside.projects_add_or_update if p.status == ProjectStatus.ACTIVE} & {GoalKind.RECOVER, GoalKind.COMBAT_RETREAT}
    alone = replace(state, entities={hero.id: hero})
    strategic = StrategicIntelligenceSystem.evaluate_strategic_intent(alone, hero, force=True)
    adopted = {p.kind for p in strategic.projects_add_or_update if p.status == ProjectStatus.ACTIVE}
    assert GoalKind.RECOVER in adopted, "setup: with no foe the body takes the rest up"
    update = TacticalDecisionSystem.evaluate_entity_intent(state, hero)
    assert update.task.payload_set["reason"] == "KEEP_DISTANCE"

    applied = ApplyPath.apply_generation(state, StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, strategic=strategic)}), TICK + 1, TICK + 1)
    body = applied.entities[1]
    assert body.strategic.projects[body.strategic.current_project_id].kind == GoalKind.RECOVER
    reading = read_danger(body, applied)
    decision = decide(body, applied, reading, [carry_on_proposal(body, reading)])
    assert {s.proposal.action: s.total for s in decision.choice.scored} == {None: pytest.approx(72.0), HeldAction.KEEP_AWAY: pytest.approx(50.0)}
    assert decision.choice.winner.proposal.action is None
    step = TacticalDecisionSystem.evaluate_entity_intent(applied, body)
    assert step.navigation is None or step.navigation.target_set is None
    assert step.task is None or (step.task.payload_set or {}).get("reason") != "KEEP_DISTANCE"


def test_beside_an_idle_hostile_with_no_usable_bed_the_hurt_body_adopts_no_recover_and_keeps_away():
    """Nobody lies down to rest beside a present threat: with a bed the body cannot pay for there is nothing to recover by."""
    hero = replace(_entity(1, Faction.HERO_GUILD, (10.0, 10.0), hp=10), kind="human")
    hero = replace(hero, inventory=replace(hero.inventory, gold=0))
    foe = _entity(2, Faction.MONSTER_HORDE, (10.0, 11.0))
    inn = BuildingState(id=20003, kind="inn", position=(10.0, 10.0), functional=True)
    state = replace(_state(hero, foe), buildings={inn.id: inn})
    assert not admits_at(hero, inn, "REST", state), "setup: the inn does not serve a body that cannot pay"
    strategic = StrategicIntelligenceSystem.evaluate_strategic_intent(state, hero, force=True)
    adopted = {p.kind for p in strategic.projects_add_or_update if p.status == ProjectStatus.ACTIVE}
    assert GoalKind.RECOVER not in adopted and GoalKind.COMBAT_RETREAT not in adopted
    assert TacticalDecisionSystem.evaluate_entity_intent(state, hero).task.payload_set["reason"] == "KEEP_DISTANCE"


def test_it_holds_while_a_hostile_is_adjacent():
    hero, foe, project = _hero(foe_pos=(10.0, 11.0))
    assert objective_outcome(hero, _state(hero, foe), project, _objective(project)) is None
    assert close_entity_target_project(hero, _state(hero, foe), project) is None


def test_it_holds_while_a_hostile_acts_on_the_subject_from_a_distance():
    hero, foe, project = _hero()
    hero = replace(hero, combat=replace(hero.combat, last_hit_tick=TICK - 1, last_attacker_id=2, last_hit_attackers=(2,)))
    far_foe = replace(foe, navigation=replace(foe.navigation, position=(10.0, 14.0)))
    assert objective_outcome(hero, _state(hero, far_foe), project, _objective(project)) is None


def test_it_completes_with_threat_cleared_when_the_hostile_is_gone():
    hero, _foe, project = _hero()
    project = _clear(project)
    outcome = objective_outcome(hero, _state(hero), project, _objective(project))
    assert outcome == ObjectiveOutcome(ObjectiveStatus.RESOLVED, ProjectStatus.COMPLETED, ProjectEnd.THREAT_CLEARED)
    closed = close_entity_target_project(hero, _state(hero), project)
    assert (closed.status, closed.ended_by) == (ProjectStatus.COMPLETED, ProjectEnd.THREAT_CLEARED)
    assert _objective(closed).status == ObjectiveStatus.RESOLVED and not is_live_project(closed)


def test_a_wounded_subject_with_an_idle_hostile_still_in_view_holds_the_retreat():
    """present_threat_to counts WOUNDED (hp < 0.7): any perceived hostile is then a present threat, adjacent, acting or not."""
    hero, foe, project = _hero()
    idle_foe = replace(foe, navigation=replace(foe.navigation, position=(10.0, 13.0)))
    assert objective_outcome(hero, _state(hero, idle_foe), project, _objective(project)) is None


def test_it_completes_when_the_only_hostile_is_beyond_perception():
    hero, foe, project = _hero()
    far_foe = replace(foe, navigation=replace(foe.navigation, position=(10.0, 30.0)))
    project = _clear(project)
    assert objective_outcome(hero, _state(hero, far_foe), project, _objective(project)).ended_by == ProjectEnd.THREAT_CLEARED


def test_a_healed_subject_with_an_idle_distant_hostile_completes():
    """Healed to 100 hp, a hostile that is not adjacent, targeting, closing or outmatching is no present threat."""
    hero, foe, project = _hero()
    healed = replace(hero, combat=replace(hero.combat, hp=hero.combat.max_hp))
    idle_foe = replace(foe, navigation=replace(foe.navigation, position=(10.0, 14.0)))
    project = _clear(project)
    assert objective_outcome(healed, _state(healed, idle_foe), project, _objective(project)).ended_by == ProjectEnd.THREAT_CLEARED


def test_a_returning_threat_gets_a_new_retreat_through_the_scorer_not_the_old_record():
    hero, foe, project = _hero()
    closed = close_entity_target_project(hero, _state(hero), _clear(project))
    strategic = replace(hero.strategic, projects={closed.id: closed}, current_project_id="", current_objective_id="")
    hero_after = _struck(replace(hero, strategic=strategic), tick=TICK + 5)  # the threat is back and strikes
    update = StrategicIntelligenceSystem.evaluate_strategic_intent(_state(hero_after, foe, tick=TICK + 5), hero_after, force=True)
    new = [p for p in update.projects_add_or_update if p.kind == GoalKind.COMBAT_RETREAT and p.status == ProjectStatus.ACTIVE]
    assert new and all(p.ended_by is None for p in new)


def test_the_work_queue_schedules_the_evaluation_when_the_threat_leaves_and_not_while_it_holds():
    from src.core.dirty import DirtySet
    from src.core.updates import StateUpdate

    hero, foe, _project = _hero()

    def selected(state):
        # sweep_interval=10 and (tick + id) % 10 != 0 for entity 1 at tick 58: only an urgent tier selects it.
        return StrategicWorkQueue.build(state, StateUpdate(), DirtySet(), budget=10, sweep_interval=10)

    assert 1 not in selected(_state(hero, foe, tick=58))
    assert 1 in selected(_state(hero, tick=58))


def test_other_kinds_return_what_they_returned_before_with_no_end():
    hero = _entity(1, Faction.HERO_GUILD, (10.0, 10.0))
    foe = _entity(2, Faction.MONSTER_HORDE, (10.0, 11.0))
    obj = ObjectiveState(id="combat_engage_2", kind=ObjectiveKind.DEFEAT_ENEMY, target="2", status=ObjectiveStatus.ACTIVE, target_entity_id=2)
    proj = ProjectState(id="proj_combat_engage_1", kind=GoalKind.COMBAT_ENGAGE, status=ProjectStatus.ACTIVE, objectives=[obj], active_objective_id=obj.id)
    assert objective_outcome(hero, _state(hero, foe), proj, obj) is None
    dead_foe = replace(foe, combat=replace(foe.combat, alive=False, hp=0))
    state = _state(hero, dead_foe)
    assert objective_outcome(hero, state, proj, obj) == ObjectiveOutcome(*entity_target_outcome(hero, state, obj))
    assert objective_outcome(hero, state, proj, obj).ended_by is None
    # a project that is neither a retreat, entity-targeted nor a contract has no outcome
    plain = ProjectState(id="proj_hunger_1", kind=GoalKind.HUNGER, status=ProjectStatus.ACTIVE, objectives=[replace(obj, target_entity_id=None)], active_objective_id=obj.id)
    assert objective_outcome(hero, state, plain, plain.objectives[0]) is None


# --- the scorer begins on the test the retreat ends on (R1, AC9) ------------------------------------------------------------

def _projects_adopted(hero, *others, tick=TICK, world_time=None):
    state = _state(hero, *others, tick=tick)
    if world_time is not None:
        state = replace(state, world_time=world_time)
    update = StrategicIntelligenceSystem.evaluate_strategic_intent(state, hero, force=True)
    return {p.kind for p in update.projects_add_or_update if p.status == ProjectStatus.ACTIVE}


def test_a_hurt_subject_with_no_hostile_in_view_recovers_and_adopts_no_retreat():
    """AC9, from crowded_frontier s43 entity 19 (measured identically on base 30307228c and the fix, probe11 `adopt` row): the retreat was adopted at t41 with hp 5/85 = 0.059, stamina 1.0, panic 0.921, fleeing, bravery 0.178,
    retreat utility 194.8 against RECOVER 75.3, and hostile 15 one tile away and acting on it; its present threat was gone at t52 (hostile 12 tiles off). Here hp is 20/100 and no hostile is in view: RECOVER, no retreat."""
    hero = _entity(1, Faction.HERO_GUILD, (10.0, 10.0), hp=20)
    adopted = _projects_adopted(hero)
    assert GoalKind.COMBAT_RETREAT not in adopted
    assert GoalKind.RECOVER in adopted


def test_a_hurt_subject_with_a_closing_hostile_adopts_a_retreat():
    """By day (PERC-02b: the hostile has to be perceived; at night a baseline body does not see a still hostile two tiles off), the foe's last step closed the distance."""
    hero = _entity(1, Faction.HERO_GUILD, (10.0, 10.0), hp=20)
    foe = _entity(2, Faction.MONSTER_HORDE, (10.0, 12.0))
    foe = replace(foe, navigation=replace(foe.navigation, last_position=(10.0, 13.0), last_moved_tick=TICK - 1))  # the step is dated the tick before the one read: closing is an act only while recent
    assert GoalKind.COMBAT_RETREAT in _projects_adopted(hero, foe, world_time=DAY_WORLD_TIME)


def test_the_retreat_scorer_is_zero_without_a_present_threat_whatever_the_hp_or_panic():
    from src.ai.goals.scorers import CombatRetreatScorer

    hero = _entity(1, Faction.HERO_GUILD, (10.0, 10.0), hp=5)
    assert CombatRetreatScorer().score(hero, _state(hero)).utility == 0.0
    foe = _entity(2, Faction.MONSTER_HORDE, (10.0, 11.0))
    assert CombatRetreatScorer().score(hero, _state(hero, foe)).utility == 0.0  # an idle foe starts no retreat
    struck = _struck(hero)
    slower = replace(foe, kind="slime")  # from a foe as fast as itself a body this badly hurt does not run, it strikes
    acting = CombatRetreatScorer().score(struck, _state(struck, slower))
    assert acting.utility > 0.0 and acting.target_pos == (0.0, 0.0)


def test_the_whole_arc_recover_then_retreat_then_complete_when_the_hostile_leaves():
    hero, foe, project = _hero()
    assert objective_outcome(hero, _state(hero, foe), project, _objective(project)) is None
    closed = close_entity_target_project(hero, _state(hero), _clear(project))
    assert closed.ended_by == ProjectEnd.THREAT_CLEARED
    after = replace(hero, strategic=replace(hero.strategic, projects={closed.id: closed}, current_project_id="", current_objective_id=""))
    assert GoalKind.RECOVER in _projects_adopted(after, tick=TICK + 5) and GoalKind.COMBAT_RETREAT not in _projects_adopted(after, tick=TICK + 5)
