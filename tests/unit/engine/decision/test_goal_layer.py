"""The goal layer reads the scored brain (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA, step 2.5): one flight bid, engagements
that are worth holding, the shift's threat test, the pass a sighting earns, and a cornered body that leaves an idle stranger alone.
The threat lists and the way out are pinned, so no case turns on a faction table or on the gate world's regions."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals.base import GoalRegistry, GoalScore
from src.ai.goals.present_threat import (
    Weighing,
    most_wanted_worth_engaging,
    sights_a_fight,
    still_beats_keeping_away,
    still_worth_engaging,
)
from src.ai.goals.scorers import CombatEngageScorer, CombatRetreatScorer
from src.core.dirty import DirtySet
from src.core.fight import FightOpponent, FightRecord
from src.core.governance import RuntimeMode
from src.core.held_intent import HeldAction, HeldIntent, IntentSubject, SubjectKind
from src.core.strategic import GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus
from src.core.updates import StateUpdate
from src.engine.apply import ApplyPath
from src.engine.cadence import SystemCadence
from src.engine.decision import danger_reading
from src.engine.decision import decide as decide_module
from src.engine.decision.danger_reading import read_danger
from src.engine.decision.decide import decide, flee_bid
from src.engine.decision.strike_candidates import chosen_target, may_start_on, pair_permitted
from src.engine.policy import GovernorPolicy
from src.engine.scheduler import DeterministicScheduler
from src.engine.work_wake import held_work_is_threatened
from src.systems.strategic_systems.entity_target_objective import (
    close_entity_target_project,
    objective_outcome,
    project_transition_pending,
)
from src.systems.strategic_systems.intelligence import StrategicIntelligenceSystem
from src.systems.strategic_systems.work_queue import StrategicWorkQueue
from tests.unit.engine.decision.helpers import DAY, FOE, ME, fighter, scene, struck
from tests.unit.engine.test_power_judgement import RULES, templates, world  # noqa: F401 (fixtures)

DUE_TICK = 100 * (DAY // 100) + 10 - ME  # an ordinary turn of ME that no sweep step of 100 lands on


@pytest.fixture(autouse=True)
def _rules(monkeypatch):
    for module in ("decision.danger_reading", "decision.decide", "power_judgement"):
        monkeypatch.setattr(f"src.engine.{module}.power_settings", lambda: RULES)
    monkeypatch.setattr(decide_module, "retreat_destination", lambda *a, **k: (1.0, 1.0))


def _listed(monkeypatch, *ids):
    monkeypatch.setattr(danger_reading, "_listed_ids", lambda *a: frozenset(ids))


def _me(templates):
    """An average body: band 1, half brave, full stamina, that has met the other."""
    me = fighter(templates, ME, 10, known=(FOE,))
    return replace(me, identity=replace(me.identity, personality=replace(me.identity.personality, bravery=0.5)),
                   stamina=replace(me.stamina, current=me.stamina.max_stamina))


def _at_war(me, foe):
    """The two as members of peoples the catalog declares hostile, so the law lets them fight however old the last blow is."""
    def of(body, people):
        return replace(body, identity=replace(body.identity, properties={**body.identity.properties, "faction_id": people}))

    return of(me, "town_council"), of(foe, "goblin_warband")


def _assert_may_fight(me, foe, state):
    assert pair_permitted(me, foe, state) and may_start_on(me, foe, state), "setup: the strike candidate must exist"


def test_a_cornered_body_does_not_walk_up_to_an_idle_stronger_stranger(world, templates, monkeypatch):
    _listed(monkeypatch, FOE)
    monkeypatch.setattr(decide_module, "retreat_destination", lambda *a, **k: None)
    me = _me(templates)
    state = scene(world, me, struck(fighter(templates, FOE, 13, band=3), ME))
    reading = read_danger(me, state)
    decision = decide(me, state, reading)
    assert reading.total > 0
    assert [s for s in decision.choice.scored if s.proposal.action is HeldAction.STRIKE] == [], "a near foe that was not chosen gets no defence strike"
    assert decision.choice.winner is None


def test_a_held_flights_bid_is_the_same_in_the_goal_layer_and_in_the_brain(world, templates):
    held = HeldIntent(HeldAction.FLEE, IntentSubject(SubjectKind.BODY, (FOE,)), DAY - 1)
    me = struck(_me(templates), FOE)
    me = replace(me, task=replace(me.task, held_intent=held))
    state = scene(world, me, fighter(templates, FOE, 11))
    reading = read_danger(me, state)
    winner = decide(me, state, reading).choice.winner
    assert winner.proposal.action is HeldAction.FLEE and winner.head_start > 0
    assert flee_bid(me, state, reading) == winner.total
    assert CombatRetreatScorer().score(me, state).utility == winner.total


@pytest.mark.parametrize("taken, worth", [(0, True), (1, False)])
def test_a_body_that_has_landed_a_blow_on_me_is_not_engaged(world, templates, monkeypatch, taken, worth):
    _listed(monkeypatch)
    me = _me(templates)
    record = FightRecord((FightOpponent(FOE, 1, None, taken=taken),), started_tick=0, last_blow_tick=0, own_level=1, own_band=None)
    me = replace(me, combat=replace(me.combat, fight_record=record))
    me, foe = _at_war(me, struck(fighter(templates, FOE, 11, band=0), ME))
    state = scene(world, me, foe)
    _assert_may_fight(me, foe, state)
    assert still_worth_engaging(me, foe, state) is worth


@pytest.mark.parametrize("struck_me, threatened", [(False, False), (True, True)])
def test_only_an_engaged_or_closing_threat_ends_a_shift(world, templates, monkeypatch, struck_me, threatened):
    _listed(monkeypatch, FOE)
    me = struck(_me(templates), FOE) if struck_me else _me(templates)
    assert held_work_is_threatened(me, scene(world, me, fighter(templates, FOE, 11))) is threatened


TURN = DAY + 10 + (-(DAY + ME)) % 10  # an ordinary brain turn of ME, too late for a hit at DAY to be "the tick after"


def _fighting(me, quarry):
    """``me`` with a live engagement it chose against ``quarry``, and the objective and project records of it."""
    objective = ObjectiveState(id="step", kind=ObjectiveKind.DEFEAT_ENEMY, target=str(quarry), target_entity_id=quarry, status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p", kind=GoalKind.COMBAT_ENGAGE, status=ProjectStatus.ACTIVE, score=100.0, objectives=[objective], active_objective_id="step")
    chosen = replace(me, strategic=replace(me.strategic, projects={"p": project}, current_project_id="p", current_objective_id="step"))
    return chosen, project, objective


def _bitten_by_foe(me):
    record = FightRecord((FightOpponent(FOE, 1, None, taken=1),), started_tick=0, last_blow_tick=0, own_level=1, own_band=None)
    return struck(replace(me, combat=replace(me.combat, fight_record=record)), FOE)


@pytest.mark.parametrize("hp, foe_band, goes_on", [(10, 0, True), (1, 3, False)], ids=["the_fight_goes_on", "too_hurt_it_ends_by_comparison"])
def test_a_chosen_target_that_lands_a_blow_ends_the_fight_only_by_comparison(world, templates, monkeypatch, hp, foe_band, goes_on):
    _listed(monkeypatch)
    me = _me(templates)
    me, project, objective = _fighting(_bitten_by_foe(replace(me, combat=replace(me.combat, hp=hp))), FOE)
    me, foe = _at_war(me, fighter(templates, FOE, 11, band=foe_band))
    state = replace(scene(world, me, foe), tick=TURN)
    _assert_may_fight(me, foe, state)
    assert still_worth_engaging(me, foe, state) is goes_on
    assert (objective_outcome(me, state, project, objective) is None) is goes_on


@pytest.mark.parametrize("tick, hit_tick, ends", [(TURN + 5, DAY, False), (TURN, DAY, True), (TURN - 1, DAY, True), (TURN + 5, TURN + 4, True)],
                         ids=["a_skipped_tick", "the_turn_tick", "the_tick_before", "the_tick_after_a_hit"])
def test_a_losing_fight_is_weighed_on_the_brain_turn_and_after_a_hit_only(world, templates, monkeypatch, tick, hit_tick, ends):
    _listed(monkeypatch)
    me = _me(templates)
    me = _bitten_by_foe(replace(me, combat=replace(me.combat, hp=1)))
    me, project, objective = _fighting(replace(me, combat=replace(me.combat, last_hit_tick=hit_tick)), FOE)
    me, foe = _at_war(me, fighter(templates, FOE, 11, band=3))
    state = replace(scene(world, me, foe), tick=tick)
    _assert_may_fight(me, foe, state)
    closed = close_entity_target_project(me, state, project)
    assert (objective_outcome(me, state, project, objective) is not None) is ends
    assert (closed is not None and closed.status is ProjectStatus.ABANDONED) is ends


def _counted_reads(monkeypatch):
    """The ids ``read_danger`` was asked for, through every binding the strategic pass uses."""
    reads = []

    def counted(entity, state):
        reads.append(entity.id)
        return read_danger(entity, state)

    for target in ("src.ai.goals.present_threat.read_danger", "src.ai.goals.scorers.read_danger"):
        monkeypatch.setattr(target, counted)
    for scorer in (CombatEngageScorer, CombatRetreatScorer):
        monkeypatch.setattr(scorer, "danger_reader", staticmethod(counted))
    return reads


def test_the_close_and_both_combat_scorers_share_one_reading_in_a_pass(world, templates, monkeypatch):
    _listed(monkeypatch)
    me, _, _ = _fighting(_me(templates), FOE)
    state = replace(scene(world, me, fighter(templates, FOE, 11, band=0)), tick=TURN)
    reads = _counted_reads(monkeypatch)
    StrategicIntelligenceSystem.evaluate_strategic_intent(state, me, force=True)
    assert reads == [ME]


@pytest.mark.parametrize("kind", [GoalKind.COMBAT_RETREAT, GoalKind.COMBAT_ENGAGE], ids=["a_retreat", "a_weighed_engagement"])
def test_the_pass_that_keeps_a_fight_or_flight_open_hands_the_scorers_its_reading_alone(world, templates, monkeypatch, kind):
    """``Weighing.scorer_args()``: the scorers take the close's danger reading after the state, never the whole ``Weighing`` (its policy is not theirs)."""
    _listed(monkeypatch, *((FOE,) if kind is GoalKind.COMBAT_RETREAT else ()))
    me, project, _ = _fighting(_bitten_by_foe(_me(templates)), FOE)
    project = replace(project, kind=kind)
    me = replace(me, strategic=replace(me.strategic, projects={project.id: project}))
    me, foe = _at_war(me, fighter(templates, FOE, 11, band=0))
    state = replace(scene(world, me, foe), tick=TURN)
    assert close_entity_target_project(me, state, project) is None, "setup: the project stays open"
    reads = _counted_reads(monkeypatch)
    real, handed = GoalRegistry.get_all_scores, []

    def seen(entity, at, *rest):
        handed.append(rest)
        return real(entity, at, *rest)

    monkeypatch.setattr(GoalRegistry, "get_all_scores", seen)
    StrategicIntelligenceSystem.evaluate_strategic_intent(state, me, force=True, policy=GovernorPolicy.from_mode(RuntimeMode.NORMAL))

    assert handed == [(read_danger(me, state),)], "goal scoring runs in the same pass, on the one reading"
    assert reads == [ME]


def test_a_weighing_hands_the_scorers_the_reading_it_holds_or_nothing(world, templates, monkeypatch):
    _listed(monkeypatch)
    me = _me(templates)
    reading = read_danger(me, scene(world, me))
    policy = GovernorPolicy.from_mode(RuntimeMode.NORMAL)
    assert Weighing().scorer_args() == () and Weighing(policy).scorer_args() == ()
    assert Weighing(policy, reading).scorer_args() == (reading,)


def test_the_work_queues_test_of_a_retreat_reads_danger_once(world, templates, monkeypatch):
    _listed(monkeypatch, FOE)
    me, project, objective = _fighting(_me(templates), FOE)
    project = replace(project, kind=GoalKind.COMBAT_RETREAT)
    state = replace(scene(world, me, fighter(templates, FOE, 11)), tick=TURN)
    reads = _counted_reads(monkeypatch)
    project_transition_pending(me, state, project, objective)
    assert reads == [ME]


def test_a_bitten_body_that_chose_nothing_starts_no_engagement(world, templates, monkeypatch):
    _listed(monkeypatch)
    me, foe = _at_war(_bitten_by_foe(_me(templates)), fighter(templates, FOE, 11, band=0))
    state = scene(world, me, foe)
    _assert_may_fight(me, foe, state)
    assert still_beats_keeping_away(me, foe, state) is True
    assert still_worth_engaging(me, foe, state) is False
    assert most_wanted_worth_engaging(me, [foe], state) is None


@pytest.mark.parametrize("tick, sighted", [(DUE_TICK - 1, True), (DUE_TICK, False)])
def test_a_body_in_sight_it_may_fight_earns_a_pass_on_the_tick_before_its_brain_turn(world, templates, tick, sighted):
    me = _me(templates)
    state = replace(scene(world, me, struck(fighter(templates, FOE, 13, band=0), ME)), tick=tick)
    assert sights_a_fight(me, state) is sighted
    queue = StrategicWorkQueue.build(state, StateUpdate(), DirtySet(), budget=10, sweep_interval=100, due_cadence=20)
    assert (ME in queue) is sighted


def test_nobody_in_sight_earns_no_pass(world, templates):
    me = _me(templates)
    assert sights_a_fight(me, replace(scene(world, me), tick=DUE_TICK - 1)) is False


def test_the_brain_runs_on_the_next_tick_with_the_project_the_sighting_pass_wrote(world, templates, monkeypatch):
    """A cadence of 20, so the pass must read the scheduler's cadence and not the need wake's 10."""
    _listed(monkeypatch)
    monkeypatch.setattr(CombatEngageScorer, "score", lambda self, *a: GoalScore(
        kind=GoalKind.COMBAT_ENGAGE, utility=500.0, target_id=str(FOE), target_pos=(11.0, 10.0), metadata={"obj_kind": ObjectiveKind.DEFEAT_ENEMY}))
    policy = GovernorPolicy.from_mode(RuntimeMode.CONSTRAINED)
    turn = next(t for t in range(DAY + 2, DAY + 42) if (t + ME) % 20 == 0)
    me, foe = _at_war(_me(templates), fighter(templates, FOE, 11, band=0))
    state = replace(scene(world, me, foe), tick=turn - 1)
    _assert_may_fight(me, foe, state)
    assert sights_a_fight(me, state, policy) is True and sights_a_fight(me, replace(state, tick=turn - 11), policy) is False
    update = StrategicIntelligenceSystem.fused_strategic_pass(state, StateUpdate(current_policy_set=policy), cadence=SystemCadence(strategic_intelligence=20))
    after = ApplyPath.apply_generation(state, update)
    body = after.entities[ME]
    assert after.tick == turn and chosen_target(body) == FOE
    item = DeterministicScheduler()._critical_item(body, after, replace(policy, lod_enabled=False), [], {})
    assert item is not None and item.work_kind == "ENTITY_BRAIN"
