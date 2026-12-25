"""TCK-20261223-A-FINISHED-GOAL-LEAVES-ITS-BODY-WITH-NO-GOAL-UNTIL-ITS-NEXT-GOAL-PASS: a goal pass that ends the current project chooses the next one in that pass.

One row per way a pass ends a goal. The goal competition is replaced by one fixed winner, so each row tests only that the ending is followed by a choice.
"""
from __future__ import annotations

from dataclasses import fields, replace

import pytest

from src.ai.goals import GoalRegistry
from src.ai.goals.base import GoalScore
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.core.intent_result import IntentResult
from src.core.models.inventory import ItemStack
from src.core.state import AuthoritativeState
from src.core.strategic import (
    REST_HERE_TARGET_ID,
    BlockerState,
    ContractKind,
    ContractState,
    ContractStatus,
    GoalKind,
    LeadKind,
    LeadState,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectKind,
    ProjectState,
    ProjectStatus,
    end_record,
)
from src.core.update_models.strategic import StrategicUpdate
from src.core.updates import EntityUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.cadence import SystemCadence
from src.engine.policy import GovernorPolicy
from src.systems.strategic_systems import goal_end
from src.systems.strategic_systems.intelligence import StrategicIntelligenceSystem

T0 = 1000
HERE = (10.0, 10.0)


def _score(kind: GoalKind, target: str) -> GoalScore:
    return GoalScore(kind=kind, utility=80.0, target_id=target, target_pos=HERE)


REST = _score(GoalKind.FATIGUE, REST_HERE_TARGET_ID)
EAT = _score(GoalKind.HUNGER, "99")


def _project(kind, *, pid="p1", created=T0 - 1, objective_kind=ObjectiveKind.REACH_LOCATION, target="elsewhere", position=(30.0, 30.0),
             entity_target=None, blocker_ids=(), oid=None) -> ProjectState:
    objective = ObjectiveState(id=oid or f"o_{pid}", kind=objective_kind, target=target, target_position=position, target_entity_id=entity_target,
                               blocker_ids=list(blocker_ids), status=ObjectiveStatus.ACTIVE)
    return ProjectState(id=pid, kind=kind, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id=objective.id, created_tick=created)


def _hero(project: ProjectState, *, blockers=(), others=(), hunger=50.0, sleep_debt=50.0):
    hero = (
        V2EntityBuilder(1).kind("hero").location(*HERE).identity(role=EntityRole.HERO, faction=Faction.HERO_GUILD)
        .combat(hp=100, max_hp=100, attack_range=1, readiness=100.0, alive=True).lifecycle(active=True).build()
    )
    strategic = replace(hero.strategic, blockers={b.id: b for b in blockers}, projects={p.id: p for p in (project, *others)},
                        current_project_id=project.id, current_objective_id=project.active_objective_id)
    return replace(hero, strategic=strategic, biological=replace(hero.biological, hunger=hunger, sleep_debt=sleep_debt))


def _state(hero) -> AuthoritativeState:
    return AuthoritativeState(tick=T0, seed=1, world_time=T0, entities={hero.id: hero})


def _winner(monkeypatch, score: GoalScore) -> None:
    monkeypatch.setattr(GoalRegistry, "get_all_scores", staticmethod(lambda entity, state: (score,)))


def _decide(hero) -> StrategicUpdate:
    return StrategicIntelligenceSystem.evaluate_strategic_intent_with_expiry(_state(hero), hero, force=True)


def _applied(hero, update: StrategicUpdate):
    state = ApplyPath.apply_partial(_state(hero), StateUpdate(entity_updates={hero.id: EntityUpdate(entity_id=hero.id, strategic=update)}))
    return state.entities[hero.id].strategic


def _rejected(hero):
    result = IntentResult(transaction_id=None, accepted=False, reason="blocked", source_kind="ENTITY", source_id=hero.id)
    return replace(hero, identity=replace(hero.identity, latest_intent_results=[result]))


def _failing() -> ProjectState:
    return replace(_project(ProjectKind.EXPLORATION), failure_count=19)


def _with_failed_lead(hero):
    lead = LeadState(id="l1", kind=LeadKind.LOCATION, subject="iron_ore", tested=True, test_outcome="FAILURE")
    return replace(hero, strategic=replace(hero.strategic, leads={lead.id: lead}))


#: ending -> (the body as the pass finds it, the winner of the goal competition)
ENDINGS = {
    "detour_reaches_its_place": (lambda: _hero(_project("detour", position=HERE)), REST),
    "too_many_rejections": (lambda: _rejected(_hero(_failing())), REST),
    "target_is_gone": (lambda: _hero(_project(GoalKind.COMBAT_ENGAGE, objective_kind=ObjectiveKind.DEFEAT_ENEMY, target="99", entity_target=99)), REST),
    "harvest_node_not_open": (lambda: _hero(_project("harvesting", target="node_77", oid="harvesting_77")), REST),   # the end rule reads the node from the objective id
    "fed": (lambda: _hero(_project("hunger"), hunger=5.0), REST),
    "rested": (lambda: _hero(_project("fatigue"), sleep_debt=0.0), EAT),
    "career_change_no_longer_open": (lambda: _hero(_project(ProjectKind.CAREER_CHANGE)), REST),
    "blocker_timeout": (lambda: _hero(_project("resolve_blocker", created=T0 - 60, target="b1"),
                                      blockers=[BlockerState(id="b1", kind="access", subject="congestion", severity=0.5)]), REST),
    "detour_with_a_failed_lead": (lambda: _with_failed_lead(_hero(_project("detour", position=HERE))), REST),   # every ending of the resolve step carries the lead review
    "shop_gone": (lambda: _hero(_project("shopping", target="shop_5", oid="shopping_5")), REST),   # the end rule reads the building from the objective id
}


@pytest.mark.parametrize("ending", ENDINGS)
def test_the_pass_that_ends_a_goal_chooses_the_next_one(monkeypatch, ending):
    build, winner = ENDINGS[ending]
    hero = build()
    _winner(monkeypatch, winner)

    update = _decide(hero)

    after = _applied(hero, update)
    assert after.projects["p1"].status in (ProjectStatus.COMPLETED, ProjectStatus.ABANDONED)
    assert after.current_project_id not in (None, "", "p1")
    assert after.projects[after.current_project_id].kind == winner.kind


@pytest.mark.parametrize("expires", [False, True], ids=["no_expiry", "after_a_suspension_expiry"])
def test_both_choices_of_a_pass_read_the_same_policy(monkeypatch, expires):
    parked = replace(_project(ProjectKind.EXPLORATION, pid="parked"), status=ProjectStatus.SUSPENDED, suspended_since=T0 - 100_000)
    hero = _hero(_project("hunger"), hunger=5.0, others=[parked] if expires else [])
    _winner(monkeypatch, REST)
    real, seen = StrategicIntelligenceSystem.evaluate_strategic_intent, []

    def spy(*args, **kwargs):
        seen.append(kwargs.get("policy"))
        return real(*args, **kwargs)

    monkeypatch.setattr(StrategicIntelligenceSystem, "evaluate_strategic_intent", staticmethod(spy))
    policy = GovernorPolicy()

    StrategicIntelligenceSystem.evaluate_strategic_intent_with_expiry(_state(hero), hero, force=True, policy=policy)

    assert len(seen) == 2 and all(p is policy for p in seen), seen


#: strategic fields the view is allowed to hold differently from the applied state: none. An ending that starts to write a field the view does
#: not overlay fails the row below; name it here only if no goal pass reads it.
VIEW_MAY_DIFFER: frozenset[str] = frozenset()


@pytest.mark.parametrize("ending", ENDINGS)
def test_the_view_the_second_choice_reads_matches_what_the_authoritative_apply_stores(monkeypatch, ending):
    build, winner = ENDINGS[ending]
    hero = build()
    _winner(monkeypatch, winner)
    monkeypatch.setattr(goal_end, "choose_after_end", lambda entity, first, *_: first)
    monkeypatch.setattr("src.systems.strategic_systems.intelligence.choose_after_end", lambda entity, first, *_: first)

    first = _decide(hero)

    assert goal_end._ended_record(hero, first) is not None
    view, stored = goal_end._staged_view(hero, first).strategic, _applied(hero, first)
    differing = [f.name for f in fields(view) if getattr(view, f.name) != getattr(stored, f.name) and f.name not in VIEW_MAY_DIFFER]
    assert not differing, differing


def test_the_view_carries_the_scores_the_first_choice_set_as_apply_stores_them():
    parked = replace(_project(GoalKind.HUNGER, pid="parked"), status=ProjectStatus.SUSPENDED, suspended_since=T0 - 5)
    hero = _hero(_project("detour", position=HERE), others=[parked])
    ended = end_record(hero.strategic.projects["p1"], ProjectStatus.ABANDONED, ProjectEnd.DESTINATION_GIVEN_UP, T0)
    first = StrategicUpdate(projects_add_or_update=[ended], current_project_id_set="", current_objective_id_set="",
                            project_scores_set={"parked": 7.0, "p1": 3.0})

    view = goal_end._staged_view(hero, first).strategic

    assert view.projects == _applied(hero, first).projects
    assert view.projects["parked"].score == 7.0
    assert view.projects["p1"].score == ended.score, "an ended project stays as it ended"


@pytest.mark.parametrize("ending", ENDINGS)
def test_without_the_second_choice_the_body_is_left_with_no_goal(monkeypatch, ending):
    build, winner = ENDINGS[ending]
    hero = build()
    _winner(monkeypatch, winner)
    monkeypatch.setattr("src.systems.strategic_systems.intelligence.choose_after_end", lambda entity, first, *_: first)

    assert _applied(hero, _decide(hero)).current_project_id in (None, "")


@pytest.mark.parametrize("repeat", [
    pytest.param(_score(GoalKind.HUNGER, "elsewhere"), id="same_kind_and_target"),
    pytest.param(EAT, id="same_kind_other_target_but_the_same_id"),
])
def test_a_goal_does_not_end_and_return_in_one_pass(monkeypatch, repeat):
    """The ids are built from kind and tick, so a record made on this tick and a new choice of its kind would share one key and the ended record would be lost."""
    pid = f"proj_hunger_{T0}" if repeat is EAT else "p1"
    hero = _hero(_project(GoalKind.HUNGER, pid=pid, created=T0), hunger=5.0)
    _winner(monkeypatch, repeat)

    after = _applied(hero, _decide(hero))

    assert after.current_project_id in (None, "")
    assert after.projects[pid].status == ProjectStatus.COMPLETED


def test_the_second_choice_sees_the_timed_out_blocker_suppressed_and_the_abandoned_kind_frustrated(monkeypatch):
    seen = []

    def scores(entity, state):
        seen.append(entity.strategic)
        return (REST,)

    monkeypatch.setattr(GoalRegistry, "get_all_scores", staticmethod(scores))
    build, _ = ENDINGS["blocker_timeout"]

    update = _decide(build())

    assert seen[-1].blockers["b1"].suppression_until_tick > T0
    assert seen[-1].current_project_id in (None, "")
    assert [b.id for b in update.blockers_add_or_update] == ["b1"]
    build, _ = ENDINGS["too_many_rejections"]
    hero = build()
    _decide(hero)
    assert seen[-1].boredom[ProjectKind.EXPLORATION] >= 0.5


def test_a_reached_detour_resumes_the_suspended_project_in_the_same_pass(monkeypatch):
    parked = replace(_project(GoalKind.HUNGER, pid="parked"), status=ProjectStatus.SUSPENDED, suspended_since=T0 - 5)
    hero = _hero(_project("detour", position=HERE), others=[parked])
    _winner(monkeypatch, REST)

    after = _applied(hero, _decide(hero))

    assert after.current_project_id == "parked"
    assert after.projects["parked"].status == ProjectStatus.ACTIVE


def test_the_fused_pass_chooses_when_its_own_first_half_ended_the_goal(monkeypatch):
    """A collect step whose item is held is closed by the pass before the goal pass runs."""
    project = _project(ProjectKind.CRAFTING, objective_kind="collect", target="iron_ore")
    hero = _hero(project)
    hero = replace(hero, inventory=replace(hero.inventory, items=[ItemStack("iron_ore", 1)]))
    _winner(monkeypatch, REST)

    update = StrategicIntelligenceSystem.fused_strategic_pass(_state(hero), StateUpdate(), SystemCadence(strategic_intelligence=1))

    after = ApplyPath.apply_partial(_state(hero), update).entities[hero.id].strategic
    assert after.projects["p1"].status == ProjectStatus.COMPLETED
    assert after.projects[after.current_project_id].kind == GoalKind.FATIGUE


def _collected(kind):
    """A body whose collect step holds its item, so the first half of the fused pass closes the project."""
    hero = _hero(_project(kind, objective_kind="collect", target="iron_ore"))
    return replace(hero, inventory=replace(hero.inventory, items=[ItemStack("iron_ore", 1)]))


def _fused_strategy(hero):
    update = StrategicIntelligenceSystem.fused_strategic_pass(_state(hero), StateUpdate(), SystemCadence(strategic_intelligence=1))
    return ApplyPath.apply_partial(_state(hero), update).entities[hero.id].strategic


def test_the_fused_pass_does_not_follow_the_closed_objective_of_a_holder_that_is_its_own_source(monkeypatch):
    """The contract holder is its own source: reading the stored body it would take up the objective the first half just closed."""
    hero = _under_contract(_collected(ProjectKind.CRAFTING), _recruitment(1, 2))
    monkeypatch.setattr(GoalRegistry, "get_all_scores", staticmethod(lambda entity, state: ()))

    after = _fused_strategy(hero)

    assert after.projects["p1"].status == ProjectStatus.COMPLETED
    assert after.current_project_id in (None, "")


def test_the_fused_pass_does_not_take_up_again_what_its_first_half_ended(monkeypatch):
    _winner(monkeypatch, GoalScore(kind=GoalKind.FATIGUE, utility=60.0, target_id="iron_ore"))

    after = _fused_strategy(_collected(GoalKind.FATIGUE))

    assert after.projects["p1"].status == ProjectStatus.COMPLETED
    assert after.current_project_id in (None, "")


def test_the_fused_passes_view_drops_a_blocker_its_first_half_resolved(monkeypatch):
    blocker = BlockerState(id="b2", kind="material", subject="iron_ore", severity=0.5)
    hero = _collected(ProjectKind.CRAFTING)
    hero = replace(hero, strategic=replace(hero.strategic, blockers={blocker.id: blocker}))
    seen = []
    monkeypatch.setattr("src.systems.strategic_systems.intelligence.goal_pass_view",
                        lambda entity, staged: seen.append((staged, goal_end.goal_pass_view(entity, staged))) or seen[-1][1])
    _winner(monkeypatch, REST)

    _fused_strategy(hero)

    (staged, view), = seen
    stored = _applied(hero, staged)
    assert list(staged.blockers_remove) == ["b2"], "setup: the first half resolved the blocker"
    assert (view.strategic.blockers, view.strategic.concerns) == (stored.blockers, stored.concerns)


def test_the_fused_passes_view_drops_a_goal_the_give_up_limit_ended():
    hero = _hero(_project(GoalKind.HUNGER))
    ended = end_record(hero.strategic.projects["p1"], ProjectStatus.ABANDONED, ProjectEnd.DESTINATION_GIVEN_UP, T0)
    staged = StrategicUpdate(projects_add_or_update=[ended], current_project_id_set="", current_objective_id_set="")

    view = goal_end.goal_pass_view(hero, staged)

    assert view.strategic.current_project_id in (None, "")
    assert view.strategic.projects["p1"].status == ProjectStatus.ABANDONED


def test_the_fused_passes_view_keeps_only_the_blocker_overlay_when_nothing_ended():
    hero = _hero(_project(GoalKind.HUNGER))
    blocker = BlockerState(id="b1", kind="access", subject="congestion", severity=0.5)

    view = goal_end.goal_pass_view(hero, StrategicUpdate(blockers_add_or_update=[blocker]))

    assert view.strategic == replace(hero.strategic, blockers={"b1": blocker})
    assert goal_end.goal_pass_view(hero, StrategicUpdate()) is hero


def _fused(hero):
    """One fused strategic pass, applied: the body's strategic state and its navigation target after it."""
    update = StrategicIntelligenceSystem.fused_strategic_pass(_state(hero), StateUpdate(), SystemCadence(strategic_intelligence=1))
    return ApplyPath.apply_partial(_state(hero), update).entities[hero.id]


@pytest.mark.parametrize("ended,parked_status,winner", [
    pytest.param("detour", ProjectStatus.SUSPENDED, REST, id="resumed"),
    pytest.param("shopping", ProjectStatus.SUSPENDED, _score(GoalKind.COMBAT_ENGAGE, "99"), id="chosen"),
])
def test_the_project_of_this_pass_survives_the_capacity_trim_at_the_limit(monkeypatch, ended, parked_status, winner):
    """The trim reads the body as it was before the pass: the ended record still counts and the new one does not."""
    parked = replace(_project(ProjectKind.EXPLORATION, pid="parked"), status=parked_status, suspended_since=T0 - 5)
    current = _project(ended, position=HERE, target="shop_5", oid=f"{ended}_5")
    hero = _hero(current, others=[parked])
    hero = replace(hero, strategic=replace(hero.strategic, profile=replace(hero.strategic.profile, max_active_projects=2)))
    _winner(monkeypatch, winner)

    after = _fused(hero).strategic

    assert after.current_project_id not in (None, "", "p1")
    assert after.projects[after.current_project_id].status == ProjectStatus.ACTIVE
    assert "parked" in after.projects


def test_a_rest_chosen_as_a_walking_goal_ends_does_not_walk_the_old_target(monkeypatch):
    hero = _hero(_project("shopping", target="shop_5"))
    hero = replace(hero, navigation=replace(hero.navigation, target=(30.0, 30.0)))
    _winner(monkeypatch, REST)

    after = _fused(hero)

    assert after.strategic.projects[after.strategic.current_project_id].kind == GoalKind.FATIGUE
    assert after.navigation.target is None


def _recruitment(source: int, target: int) -> ContractState:
    return ContractState(id="c1", kind=ContractKind.RECRUITMENT, source_id=source, target_id=target, status=ContractStatus.ACTIVE, terms={})


def _under_contract(hero, contract: ContractState):
    return replace(hero, strategic=replace(hero.strategic, contracts={contract.id: contract}))


def test_a_contract_holder_that_is_its_own_source_does_not_adopt_a_copy_of_the_goal_it_just_ended(monkeypatch):
    """The holder is its own leader, so the party pass must read the body it was handed: the stored one still follows the project this pass is ending."""
    hero = _under_contract(_hero(_project("detour", position=HERE, target="30.0,30.0")), _recruitment(1, 2))
    monkeypatch.setattr(GoalRegistry, "get_all_scores", staticmethod(lambda entity, state: ()))

    after = _applied(hero, _decide(hero))

    assert after.current_project_id in (None, "")


def test_a_member_of_a_living_leader_still_takes_the_leaders_objective_in_the_second_choice(monkeypatch):
    leader = _hero(_project("exploration", pid="lead", target="40.0,40.0"))
    leader = replace(leader, id=2)
    hero = _under_contract(_hero(_project("detour", position=HERE)), _recruitment(2, 1))
    monkeypatch.setattr(GoalRegistry, "get_all_scores", staticmethod(lambda entity, state: ()))
    state = AuthoritativeState(tick=T0, seed=1, world_time=T0, entities={hero.id: hero, leader.id: leader})

    update = StrategicIntelligenceSystem.evaluate_strategic_intent_with_expiry(state, hero, force=True)
    after = ApplyPath.apply_partial(state, StateUpdate(entity_updates={hero.id: EntityUpdate(entity_id=hero.id, strategic=update)})).entities[hero.id].strategic

    chosen = after.projects[after.current_project_id]
    assert chosen.objectives[0].target == "40.0,40.0"
    assert state.entities[hero.id].strategic.current_project_id == "p1", "the state the pass read is not written"


def test_a_holder_that_is_its_own_source_is_not_offered_the_goal_that_just_expired(monkeypatch):
    """The suspension expiry ends the current project before the pass chooses; the stored body still follows it."""
    parked = replace(_project("detour", position=HERE, target="30.0,30.0"), status=ProjectStatus.SUSPENDED, suspended_since=T0 - 100_000)
    hero = _under_contract(_hero(parked), _recruitment(1, 2))
    monkeypatch.setattr(GoalRegistry, "get_all_scores", staticmethod(lambda entity, state: ()))

    after = _applied(hero, _decide(hero))

    assert after.projects["p1"].status == ProjectStatus.ABANDONED, "setup: the suspension ran out"
    assert after.current_project_id in (None, "")


class _Watched:
    """The stored body's strategic state: records every read of a field the view changes."""

    FIELDS = frozenset({"projects", "blockers", "leads", "concerns", "boredom", "turning_points", "current_project_id", "current_objective_id"})

    def __init__(self, real, reads):
        self._real, self._reads = real, reads

    def __getattr__(self, name):
        if name in self.FIELDS:
            self._reads.append(name)
        return getattr(self._real, name)


def _second_choice_over_a_watched_body(hero, *others):
    """The second choice with the real scorers, over a state whose stored subject records such reads: (the reads, the calls made)."""
    reads, calls = [], []
    ended = end_record(hero.strategic.projects["p1"], ProjectStatus.ABANDONED, ProjectEnd.DESTINATION_GIVEN_UP, T0)
    first = StrategicUpdate(projects_add_or_update=[ended], current_project_id_set="", current_objective_id_set="")
    stored = replace(hero, strategic=_Watched(hero.strategic, reads))
    state = AuthoritativeState(tick=T0, seed=1, world_time=T0, entities={e.id: e for e in (stored, *others)})

    def evaluate(world, view):
        calls.append(view)
        return StrategicIntelligenceSystem.evaluate_strategic_intent_with_expiry(world, view, force=True)

    goal_end.choose_after_end(hero, first, state, evaluate)
    return reads, len(calls)


def _wolf():
    return (V2EntityBuilder(7).kind("wolf").location(HERE[0] + 2, HERE[1]).identity(role=EntityRole.MONSTER, faction=Faction.MONSTER_HORDE)
            .combat(hp=40, max_hp=40, attack_range=1, readiness=100.0, alive=True).lifecycle(active=True).build())


@pytest.mark.parametrize("scene", ["alone", "its_own_leader", "with_a_hostile_in_sight"])
def test_the_second_choice_never_reads_the_stored_subject(scene):
    hero = _hero(_project("detour", position=HERE, target="30.0,30.0"), hunger=80.0)
    if scene == "its_own_leader":
        hero = _under_contract(hero, _recruitment(1, 2))

    reads, calls = _second_choice_over_a_watched_body(hero, *([_wolf()] if scene == "with_a_hostile_in_sight" else []))

    assert calls == 1
    assert reads == []


def test_the_watched_body_records_a_read(monkeypatch):
    """Control for the row above: a scorer that reads the stored subject is seen."""
    monkeypatch.setattr(GoalRegistry, "get_all_scores", staticmethod(lambda entity, state: state.entities[entity.id].strategic.projects and ()))

    reads, _ = _second_choice_over_a_watched_body(_hero(_project("detour", position=HERE)))

    assert "projects" in reads
