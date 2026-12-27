"""TCK-20261007-BIOLOGICAL-NEEDS-ESCALATE-ABOVE-ORDINARY-GOALS-BEFORE-THE-CONSEQUENCE-LINE-SURV-07: rest in place (SURV-06, SURV-07).

A fatigue project that cannot reach a bed before the sleep debt crosses sleep's full line (the collapse line), or that has no bed to walk to, sleeps
where it stands unless a present threat holds (AGENCY-07's predicate); otherwise the walk to the inn continues as before.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.ai.goals.scorers import SleepScorer
from src.core.enums import Faction
from src.core.movement_modes import MovementMode
from src.core.state import AuthoritativeState, BuildingState
from src.core.strategic import GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus
from src.core.updates import EntityUpdate, StateUpdate, TaskUpdate
from src.engine.apply import ApplyPath
from src.engine.behavior_consumers import configure_behavior_consumers, reset_behavior_consumers
from src.engine.pipeline_phases.actions import ActionRoutingPhase
from src.engine.tactical import TacticalDecisionSystem
from src.engine.tactical_rest import rest_in_place_update
from tests.unit.engine import lodging_kernel as lodging

INN_ID = 20003


@pytest.fixture(scope="module", autouse=True)
def _consumers():
    from src.content.repository import CatalogRepository

    repo = CatalogRepository("data/content")
    repo.load_all()
    configure_behavior_consumers(repo)
    yield
    reset_behavior_consumers()


def _hero(pos=(0, 0), sleep_debt=50.0, target="20003", with_project=True, project_kind=GoalKind.FATIGUE):
    hero = (V2EntityBuilder(1).kind("hero").location(float(pos[0]), float(pos[1])).identity(faction=Faction.HERO_GUILD)
            .combat(hp=100, max_hp=100, alive=True, readiness=100.0).lifecycle(active=True).build())
    hero = replace(hero, biological=replace(hero.biological, sleep_debt=sleep_debt))
    if not with_project:
        return hero
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=target, status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p1", kind=project_kind, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id="o1")
    return replace(hero, strategic=replace(hero.strategic, projects={"p1": project}, current_project_id="p1", current_objective_id="o1"))


def _state(*entities, inn=(200.0, 0.0)):
    buildings = {INN_ID: BuildingState(id=INN_ID, kind="inn", position=inn, functional=True)}
    return AuthoritativeState(tick=500, seed=1, entities={e.id: e for e in entities}, buildings=buildings)


def _monster(pos, targeting=None, from_pos=None):
    """``from_pos`` is the tile the monster stepped from (its ``last_position``): a step that closed the distance is how a hostile is observably coming (PERC-02b, divergence 2.211)."""
    m = (V2EntityBuilder(2).kind("monster").location(float(pos[0]), float(pos[1])).identity(faction=Faction.MONSTER_HORDE)
         .combat(hp=100, max_hp=100, alive=True, readiness=100.0).lifecycle(active=True).build())
    if targeting is not None:
        m = replace(m, task=replace(m.task, payload={"target_id": targeting}))
    if from_pos is not None:
        m = replace(m, navigation=replace(m.navigation, last_position=(float(from_pos[0]), float(from_pos[1])), last_moved_tick=499))  # the step is dated the tick before the 500 these states read at: closing is an act only while recent
    return m


def _action(update):
    return (update.task.payload_set or {}).get("action") if update is not None and update.task is not None else None


def test_a_bed_too_far_to_reach_in_time_means_resting_where_it_stands():
    hero = _hero(sleep_debt=89.0)  # inn 200 tiles away: (89 + 0.05 * 200) / 98 = 1.01, past the collapse line
    update = rest_in_place_update(_state(hero), hero, [])
    assert _action(update) == "REST" and update.task.payload_set["reason"] == "REST_IN_PLACE"
    assert update.navigation.target_clear


def test_a_lodged_body_keeps_the_rest_its_bed_was_granted_for():
    hero = _hero(sleep_debt=89.0)
    lodged = replace(hero, navigation=replace(hero.navigation, lodged_in=INN_ID))
    assert _action(rest_in_place_update(_state(hero), hero, [])) == "REST"  # the same body out of bed rests where it stands
    assert rest_in_place_update(_state(lodged), lodged, []) is None


def test_a_bed_reachable_in_time_keeps_the_walk_going():
    hero = _hero(sleep_debt=50.0)  # (50 + 10) / 98 = 0.61
    assert rest_in_place_update(_state(hero), hero, []) is None


def test_a_near_bed_can_still_be_too_late_for_a_very_tired_subject():
    hero = _hero(pos=(190, 0), sleep_debt=97.6)  # inn 10 tiles away: (97.6 + 0.5) / 98 = 1.001
    assert _action(rest_in_place_update(_state(hero), hero, [])) == "REST"


def test_a_very_tired_subject_walks_to_a_bed_it_reaches_before_the_collapse_line():
    near = _hero(pos=(195, 0), sleep_debt=88.0)  # inn 5 tiles away: (88 + 0.25) / 98 = 0.90, past sleep's onset, short of the line
    assert rest_in_place_update(_state(near), near, []) is None
    far = _hero(sleep_debt=88.0)  # inn 220 tiles away: (88 + 11) / 98 = 1.01, it would collapse on the way
    assert _action(rest_in_place_update(_state(far, inn=(220.0, 0.0)), far, [])) == "REST"


def test_at_the_bed_the_building_branch_decides_not_this_one():
    hero = _hero(pos=(199, 0), sleep_debt=90.0)
    assert rest_in_place_update(_state(hero), hero, []) is None


def test_a_fatigue_project_that_names_no_place_rests_in_place():
    hero = _hero(sleep_debt=30.0, target="not_a_building")
    assert _action(rest_in_place_update(_state(hero), hero, [])) == "REST"


def test_a_present_threat_means_no_rest():
    hero = _hero(sleep_debt=90.0)
    assert rest_in_place_update(_state(hero), hero, [_monster((1, 0))]) is None  # adjacent
    assert rest_in_place_update(_state(hero), hero, [_monster((4, 0), from_pos=(5, 0))]) is None  # coming for it: its last step closed the distance within threat range
    assert _action(rest_in_place_update(_state(hero), hero, [_monster((9, 0), targeting=1)])) == "REST"  # PERC-02b: a still targeter 9 tiles off is no threat (its task is not read)


def test_a_hostile_merely_seen_is_not_a_threat_so_the_subject_still_rests():
    hero = _hero(sleep_debt=90.0)
    assert _action(rest_in_place_update(_state(hero), hero, [_monster((12, 0))])) == "REST"


def test_no_fatigue_project_or_little_sleep_debt_means_no_rest():
    assert rest_in_place_update(_state(_hero(with_project=False, sleep_debt=90.0)), _hero(with_project=False, sleep_debt=90.0), []) is None
    assert rest_in_place_update(_state(_hero(sleep_debt=4.0)), _hero(sleep_debt=4.0), []) is None  # rested: a sleep ends below debt 5
    nearly = _hero(sleep_debt=10.0, target="not_a_building")  # no bed to walk to
    assert _action(rest_in_place_update(_state(nearly), nearly, [])) == "REST"  # already on a sleep project: rests to the end
    other = _hero(sleep_debt=90.0, project_kind=GoalKind.HARVESTING)
    assert rest_in_place_update(_state(other), other, []) is None


def test_the_tactical_pass_dispatches_the_rest():
    hero = _hero(sleep_debt=90.0)
    update = TacticalDecisionSystem.evaluate_entity_intent(_state(hero), hero)
    assert _action(update) == "REST" and update.task.payload_set["reason"] == "REST_IN_PLACE"


def test_each_kinds_own_sleep_rate_decides_when_a_walk_is_too_late(monkeypatch):
    """Same debt, same inn 100 tiles away: a high-rate kind would reach it past the escalation line and rests in place; a medium
    or low-rate kind still walks. A wrong rate shows up as a wrong dispatch."""
    import src.engine.tactical_rest as tr

    hero = _hero(sleep_debt=91.0)
    state = _state(hero, inn=(100.0, 0.0))
    for rate, rests in ((0.075, True), (0.05, False), (0.025, False)):
        monkeypatch.setattr(tr, "need_rates", lambda entity, r=rate: (0.1, r))
        update = rest_in_place_update(state, hero, [])
        assert (_action(update) == "REST") is rests, rate


def test_a_kind_that_never_builds_sleep_debt_gets_no_early_rest_from_the_walk():
    """The real catalog profile with sleep 'none' (undead_purpose): the walk adds nothing, so a debt well under the line keeps walking."""
    hero = _hero(sleep_debt=91.0)
    hero = replace(hero, identity=replace(hero.identity, properties={**(hero.identity.properties or {}), "need_profile_id": "undead_purpose"}))
    assert rest_in_place_update(_state(hero, inn=(100.0, 0.0)), hero, []) is None


def test_beside_the_inn_or_a_home_the_building_branch_rests_not_this_hook():
    """Adjacent reach (an orthogonal neighbour of the building tile) is a bed within reach, whatever the debt."""
    hero = _hero(pos=(199, 0), sleep_debt=95.0)
    assert rest_in_place_update(_state(hero), hero, []) is None
    hero = _hero(pos=(199, 0), sleep_debt=95.0, target="9")
    home_state = AuthoritativeState(
        tick=500, seed=1, entities={1: hero},
        buildings={9: BuildingState(id=9, kind="home", position=(200.0, 0.0), functional=True)},
    )
    assert rest_in_place_update(home_state, hero, []) is None


def test_no_rest_starts_on_the_door_of_a_building_that_serves_no_bed_either():
    hero = _hero(pos=(199, 0), sleep_debt=95.0)
    market = AuthoritativeState(
        tick=500, seed=1, entities={1: hero},
        buildings={
            20003: BuildingState(id=20003, kind="inn", position=(600.0, 0.0), functional=True),
            7: BuildingState(id=7, kind="market", position=(200.0, 0.0), functional=True),
        },
    )
    assert rest_in_place_update(market, hero, []) is None  # a door tile: the body goes on to the tile it rests on
    one_off = replace(hero, navigation=replace(hero.navigation, position=(198.0, 0.0)))
    assert _action(rest_in_place_update(replace(market, entities={1: one_off}), one_off, [])) == "REST"  # one tile off the door it rests, a market being no bed within reach


# A rest that ends rested completes the fatigue project in the same tick. The project used to complete only when the 10-tick strategic pass found the debt below the wake line, which is also the line
# from which a held fatigue project rests again, so a body could rest a few ticks, rise, and rest again for hours (orc_nap, crowded_frontier seed 45: 226 such rests, one every 10 ticks).
def _held_sleep(sleep_debt, action="REST", project_kind=GoalKind.FATIGUE, status=ProjectStatus.ACTIVE, current=True, with_project=True, movement_mode=None):
    """One routed tick of a hero holding ``action`` where it stands, applied: the hero as that tick leaves it."""
    hero = _hero(sleep_debt=sleep_debt, target="rest_here", project_kind=project_kind, with_project=with_project)
    payload = {"action": action}
    hero = replace(hero, task=replace(hero.task, work_kind="ENTITY_ACT", payload=payload))
    if with_project:
        hero = replace(hero, strategic=replace(hero.strategic, projects={"p1": replace(hero.strategic.projects["p1"], status=status)},
                                               current_project_id="p1" if current else "", current_objective_id="o1" if current else ""))
    if movement_mode is not None:
        hero = replace(hero, navigation=replace(hero.navigation, movement_mode=movement_mode))
    state = _state(hero)
    update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set=dict(payload)))})
    routed = ActionRoutingPhase.route(state, update)
    return ApplyPath._apply_entity_update(hero, routed.entity_updates[1])


@pytest.mark.parametrize("action", ["REST", "SLEEP"])
def test_a_sleep_that_ends_rested_completes_the_fatigue_project(action):
    after = _held_sleep(sleep_debt=4.85, action=action)
    assert after.task.payload == {}
    assert after.strategic.projects["p1"].status == ProjectStatus.COMPLETED
    assert after.strategic.current_project_id == ""


def test_after_a_rested_wake_a_debt_back_over_the_wake_line_starts_no_new_rest():
    after = _held_sleep(sleep_debt=4.85)
    risen = replace(after, biological=replace(after.biological, sleep_debt=5.15))  # seven ticks awake
    assert rest_in_place_update(_state(risen), risen, []) is None


def test_a_sleep_not_yet_rested_is_held_and_its_project_stays():
    after = _held_sleep(sleep_debt=5.15)
    assert after.task.payload.get("action") == "REST"
    assert after.strategic.projects["p1"].status == ProjectStatus.ACTIVE
    assert after.strategic.current_project_id == "p1"


def test_a_sleep_that_ends_rested_leaves_another_kind_of_project_alone():
    after = _held_sleep(sleep_debt=4.85, project_kind=GoalKind.HUNGER)
    assert after.strategic.projects["p1"].status == ProjectStatus.ACTIVE
    assert after.strategic.current_project_id == "p1"


@pytest.mark.parametrize("kwargs", [{"current": False}, {"status": ProjectStatus.SUSPENDED}])
def test_a_rested_wake_leaves_a_fatigue_project_that_is_not_current_and_active(kwargs):
    after = _held_sleep(sleep_debt=4.85, **kwargs)
    assert after.task.payload == {}
    assert after.strategic.projects["p1"].status == kwargs.get("status", ProjectStatus.ACTIVE)
    assert after.strategic.current_project_id == ("p1" if kwargs.get("current", True) else "")


def test_a_rested_wake_with_no_project_adds_none():
    after = _held_sleep(sleep_debt=4.85, with_project=False)
    assert after.task.payload == {}
    assert after.strategic.projects == {} and not after.strategic.current_project_id


def test_an_action_that_is_not_a_sleep_leaves_the_fatigue_project_alone():
    after = _held_sleep(sleep_debt=4.85, action="SELL")  # a typed no-op that succeeds and ends its task
    assert after.task.payload == {}
    assert after.strategic.projects["p1"].status == ProjectStatus.ACTIVE
    assert after.strategic.current_project_id == "p1"


def test_a_collapse_that_ends_rested_completes_the_project_and_resets_its_hold_in_one_update():
    after = _held_sleep(sleep_debt=4.85, action="SLEEP", movement_mode=MovementMode.HOLD)
    assert after.strategic.projects["p1"].status == ProjectStatus.COMPLETED
    assert after.navigation.movement_mode == MovementMode.WANDER


def test_once_the_project_is_completed_the_sleep_goal_waits_for_its_starting_line_again():
    after = _held_sleep(sleep_debt=4.85)
    risen = replace(after, biological=replace(after.biological, sleep_debt=5.15))
    assert SleepScorer().score(risen, _state(risen)).target_id is None
    held = _hero(sleep_debt=5.15, target="rest_here")  # the control: with the project still current it is proposed
    assert SleepScorer().score(held, _state(held)).target_id is not None


def test_a_rest_refused_for_want_of_a_bed_ends_the_project_as_the_refusal_does_not_as_completed():
    k = lodging.kernel([lodging.hero(1, lodging.REACH[0]), lodging.hero(9, lodging.REACH[3], action=None)], beds=1)
    try:
        lodging.run(k, 3)  # hero 1 takes the one bed
        newcomer = lodging.hero(9, lodging.REACH[3], debt=4.85)
        state = replace(k._state, entities={**k._state.entities, 9: newcomer})
        update = StateUpdate(entity_updates={9: EntityUpdate(entity_id=9, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set=dict(newcomer.task.payload)))})
        routed = ActionRoutingPhase.route(state, update).entity_updates[9]
        assert routed.navigation.failure_reason == "NO_BED_FREE"
        after = ApplyPath._apply_entity_update(newcomer, routed)
    finally:
        k.shutdown()
    project = after.strategic.projects["p1"]
    assert project.status == ProjectStatus.ABANDONED and project.ended_by.value == "WAY_CLOSED"
    assert not after.strategic.current_project_id
