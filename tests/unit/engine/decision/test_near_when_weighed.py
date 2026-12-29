"""A body chosen to fight, or asked about for one, reads that opponent as near whenever in view, for the danger and the strike alike
(TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA). So a fight to start and a running one are one question, asked the same far
and near. A body neither chosen nor asked about is read as it is: only seen, it is no danger.

The rows with a stronger foe rely on the flight weight of a body with no way lost and no dread, 0.8 + 0.4 x safety pressure: between 0.8 and 1.2 a body
of bravery 0.3 or 0.5 keeps away from a foe one band stronger and a body of bravery 1.0 fights it. The head start is not in play: nothing is held."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals.live_record_route import repoint_report_to_seen
from src.ai.goals.present_threat import still_beats_keeping_away
from src.ai.goals.scorers import CombatEngageScorer
from src.config.profiles import PROD_SMALL
from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.core.decision_bids import ThreatStanding
from src.core.held_intent import HeldAction, HeldIntent, IntentSubject, SubjectKind
from src.core.species import species_of
from src.core.state import AuthoritativeState, RegionState
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
    live_projects,
)
from src.domains.combat_engagement.memory_store import opponent_subject_key
from src.domains.combat_engagement.power import true_power
from src.domains.combat_engagement.schema import OpponentModel
from src.engine import danger_reports as dr
from src.engine.decision import decide as decide_module
from src.engine.decision.danger_reading import read_as_near, read_danger
from src.engine.decision.decide import beats_keeping_away, carry_on_proposal, decide, flee_bid
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.power_judgement import PowerBasis, judge_power
from src.platform.rng import DeterministicRNG
from src.systems.strategic_systems.entity_target_objective import (
    close_entity_target_project,
)
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.held_still import neither_steps_nor_strikes
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.unit.engine.decision.helpers import FOE, ME, OTHER, fighter, scene
from tests.unit.engine.test_power_judgement import RULES, templates, world  # noqa: F401 (fixtures)


@pytest.fixture
def pinned(monkeypatch):
    """Bands set by ``atk`` alone, and a way out that does not turn on the gate world's regions."""
    for module in ("decision.danger_reading", "decision.decide", "power_judgement"):
        monkeypatch.setattr(f"src.engine.{module}.power_settings", lambda: RULES)
    monkeypatch.setattr(decide_module, "retreat_destination", lambda *a, **k: (1.0, 1.0))


def _of(body, people, **more):
    return replace(body, identity=replace(body.identity, properties={**body.identity.properties, "faction_id": people, **more}))


def _pair(templates, *, bravery, foe_band, tiles):
    """An average body at x=10 that has met the other, and the other ``tiles`` away, of peoples the catalog declares hostile."""
    me = fighter(templates, ME, 10, known=(FOE,))
    me = replace(me, identity=replace(me.identity, personality=replace(me.identity.personality, bravery=bravery)),
                 stamina=replace(me.stamina, current=me.stamina.max_stamina))
    return _of(me, "town_council"), _of(fighter(templates, FOE, 10 + tiles, band=foe_band), "goblin_warband")


def _chosen(me, state):
    reading = read_danger(me, state)
    assert [t.body.id for t in reading.threats] == [FOE], "setup: the foe is perceived and is a threat"
    assert 0.8 <= decide(me, state, read_as_near(reading, FOE)).answers.flee_weight <= 1.2, "setup: the flight weight the rows rely on"
    return CombatEngageScorer().score(me, state, reading).target_entity_id


def _walking(me):
    """``me`` on its way somewhere, so that there is something to go on with."""
    step = ObjectiveState(id="walk", kind=ObjectiveKind.REACH_LOCATION, target="there", target_position=(2.0, 10.0), status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="w", kind=GoalKind.HUNGER, score=50.0, objectives=[step], active_objective_id="walk")
    return replace(me, strategic=replace(me.strategic, projects={"w": project}, current_project_id="w", current_objective_id="walk"))


def _assert_left_alone(me, state):
    """It does not flee the foe, and what wins its turn is going on with its current project."""
    reading = read_danger(me, state)
    assert flee_bid(me, state, reading) == 0.0
    carried = carry_on_proposal(me, reading)
    assert carried is not None, "setup: there is a project to go on with"
    winner = decide(me, state, reading, [carried]).choice.winner
    assert winner is not None and winner.proposal is carried


@pytest.mark.parametrize("tiles", [1, 4, 5, 9])
@pytest.mark.parametrize("bravery, foe_band", [(0.5, 1), (1.0, 1)], ids=["half_brave", "brave"])
def test_an_equal_foe_is_picked_at_every_distance(world, templates, pinned, bravery, foe_band, tiles):
    me, foe = _pair(templates, bravery=bravery, foe_band=foe_band, tiles=tiles)
    assert _chosen(me, scene(world, me, foe)) == FOE


@pytest.mark.parametrize("tiles", [1, 4, 5, 9])
def test_a_half_brave_body_never_picks_a_stronger_foe(world, templates, pinned, tiles):
    me, foe = _pair(templates, bravery=0.5, foe_band=2, tiles=tiles)
    assert _chosen(me, scene(world, me, foe)) is None


@pytest.mark.parametrize("tiles", [1, 4, 5, 9])
def test_a_brave_body_picks_a_stronger_foe_at_every_distance(world, templates, pinned, tiles):
    me, foe = _pair(templates, bravery=1.0, foe_band=2, tiles=tiles)
    assert _chosen(me, scene(world, me, foe)) == FOE


@pytest.mark.parametrize("foe_band", [0, 1, 2, 3], ids=["weaker", "equal", "one_stronger", "two_stronger"])
@pytest.mark.parametrize("bravery", [0.3, 0.5, 1.0])
def test_the_answer_is_the_same_in_view_and_near_with_no_head_start(world, templates, pinned, bravery, foe_band):
    """At the start a weaker or equal foe is always taken, one stronger only by the brave, two stronger by nobody."""
    answers = []
    for tiles, standing in ((1, ThreatStanding.NEAR), (9, ThreatStanding.IN_VIEW)):
        me, foe = _pair(templates, bravery=bravery, foe_band=foe_band, tiles=tiles)
        assert me.task.held_intent is None, "setup: nothing held, so no head start"
        state = scene(world, me, foe)
        reading = read_danger(me, state)
        assert [t.standing for t in reading.threats] == [standing], "setup: how the foe stands before it is asked about"
        answers.append(beats_keeping_away(me, foe, state, reading))
    assert answers == [foe_band <= 1 or (foe_band == 2 and bravery == 1.0)] * 2


@pytest.mark.parametrize("bravery, foe_band, fights", [(0.5, 2, False), (1.0, 3, False), (1.0, 2, True), (0.5, 1, True)])
def test_an_answer_to_a_report_takes_up_a_seen_foe_by_the_same_question(world, templates, pinned, bravery, foe_band, fights):
    me, foe = _pair(templates, bravery=bravery, foe_band=foe_band, tiles=7)
    victim = _of(fighter(templates, OTHER, 8), "town_council")
    victim = replace(victim, combat=replace(victim.combat, hp=0, alive=False))  # a killed ally is still answered, and is nobody's company
    report = DangerReport(kind=DangerKind.ATTACK, affected_id=OTHER, place=(8.0, 10.0), first_tick=1, last_tick=1, sense=DangerSense.SEEN, source_id=FOE)
    step = ObjectiveState(id="step", kind=ObjectiveKind.REACH_LOCATION, target=dr.report_target_id(report), target_position=report.place,
                          status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p", kind=GoalKind.COMBAT_ENGAGE, score=10.0, objectives=[step], active_objective_id="step")
    me = _of(me, "town_council", archetype_id="frontier_guard")
    me = replace(me, strategic=replace(me.strategic, projects={"p": project}, current_project_id="p", current_objective_id="step"),
                 cognition=replace(me.cognition, memory=replace(me.cognition.memory, dangers=(report,))))
    state = scene(world, me, foe, victim)
    assert dr.reported_dangers(me, state), "setup: the report is one this body answers"
    update = repoint_report_to_seen(me, project, CombatEngageScorer().score(me, state))
    if not fights:
        assert update is None
        _assert_left_alone(me, state)
        return
    (repointed,) = update.projects_add_or_update
    active = next(o for o in repointed.objectives if o.id == repointed.active_objective_id)
    assert (active.kind, active.target_entity_id) == (ObjectiveKind.DEFEAT_ENEMY, FOE)


START = 117  # just before the bodies' goal pass, as in the border-dispute scenario
TICKS = 25   # more than one goal pass
GOBLIN_ID, FOE_ID = 2, 1


def test_on_compiled_bodies_a_goblin_starts_a_fight_with_an_equal_foe_seven_tiles_away(world):
    """Real kernel ticks on the shipped numbers. Both bodies are under the first power cut, so the two bands are equal."""
    cut = 16.0
    goblin = next(e for e in world.entities.values() if species_of(e) == "goblin" and true_power(e) < cut)
    person = next(e for e in world.entities.values() if species_of(e) == "human" and e.combat.alive and true_power(e) < cut)
    met = OpponentModel(subject_key=opponent_subject_key(FOE_ID), estimated_power=1.0, uncertainty=0.5, confidence=0.5, outcomes=())
    memory = goblin.cognition.memory
    goblin = replace(goblin, id=GOBLIN_ID, navigation=replace(goblin.navigation, position=(20.0, 20.0), last_position=None),
                     cognition=replace(goblin.cognition, memory=replace(memory, combat=replace(memory.combat, opponent_stats={met.subject_key: met}))))
    person = _of(replace(person, id=FOE_ID, navigation=replace(person.navigation, position=(27.0, 20.0), last_position=None)), "town_council")
    state = AuthoritativeState(tick=START, seed=42, entities={FOE_ID: person, GOBLIN_ID: goblin}, world_time=DAY_WORLD_TIME,
                               regions={"field": RegionState(id="field", name="Field", bounds=(0, 0, 60, 60))})
    (threat,) = read_danger(goblin, state).threats
    assert (threat.body.id, threat.band_gap) == (FOE_ID, 0), "setup: the tie"
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(42), flags={"no_frame_pacing": True, "no_replay": True},
                    executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    held_at = None
    try:
        for _ in range(TICKS):
            kernel.tick_once()
            bodies = kernel._state.entities
            if any(p.kind == "combat_engage" for p in bodies[GOBLIN_ID].strategic.projects.values()):
                (ax, ay), (bx, by) = bodies[GOBLIN_ID].navigation.position, bodies[FOE_ID].navigation.position
                held_at = abs(ax - bx) + abs(ay - by)
                break
    finally:
        kernel.shutdown()
    assert held_at is not None and held_at > 4, f"the tie is taken up from a distance: {held_at}"


@pytest.mark.parametrize("second", [False, True], ids=["alone", "a_stronger_body_near"])
@pytest.mark.parametrize("tiles", [1, 9], ids=["near", "in_view"])
@pytest.mark.parametrize("foe_band", [0, 1, 2, 3])
@pytest.mark.parametrize("bravery", [0.3, 0.5, 1.0])
def test_whatever_is_newly_picked_passes_the_ending_test(world, templates, pinned, bravery, foe_band, tiles, second):
    me, foe = _pair(templates, bravery=bravery, foe_band=foe_band, tiles=tiles)
    others = [_of(fighter(templates, OTHER, 7, band=3), "goblin_warband")] if second else []
    state = scene(world, me, foe, *others)
    picked = CombatEngageScorer().score(me, state).target_entity_id
    assert picked is None or still_beats_keeping_away(me, state.entities[picked], state)


def _first_sight(world, templates, *, foe_atk):
    """A half-hearted human one band above what it believes of a goblin, and has not met the one nine tiles away. The goblin neither steps nor strikes."""
    goblin = next(e for e in world.entities.values() if species_of(e) == "goblin")
    me = fighter(templates, ME, 20, band=2)
    me = replace(me, identity=replace(me.identity, personality=replace(me.identity.personality, bravery=0.3)),
                 stamina=replace(me.stamina, current=me.stamina.max_stamina))
    foe = fighter(templates, FOE, 29)
    foe = replace(foe, identity=goblin.identity, combat=replace(foe.combat, atk=foe_atk))
    foe = neither_steps_nor_strikes(foe)
    me, foe = _of(me, "town_council"), _of(foe, "goblin_warband")
    # the scene asks what the belief does, so it gives no other reason to walk east
    memory = me.cognition.memory
    me = replace(me, cognition=replace(me.cognition, memory=replace(memory, spatial=replace(memory.spatial, known_places={}))))
    state = AuthoritativeState(tick=START, seed=42, entities={ME: me, FOE: foe}, world_time=DAY_WORLD_TIME,
                               regions={"field": RegionState(id="field", name="Field", bounds=(0, 0, 60, 60))})
    judged = judge_power(me, foe, state)
    assert judged.basis is PowerBasis.KIND_BELIEF and judged.can_overcome, "setup: before it has met it, it believes the goblin weaker"
    return state


def _engaged_on(body, foe_id):
    return any(p.kind == GoalKind.COMBAT_ENGAGE and any(o.target_entity_id == foe_id for o in p.objectives)
               for p in live_projects(body.strategic.projects).values())


def _run(state, ticks):
    """The two bodies and the tick, after each of ``ticks`` real kernel ticks."""
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(42), flags={"no_frame_pacing": True, "no_replay": True},
                    executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    try:
        for _ in range(ticks):
            kernel.tick_once()
            yield kernel._state.tick, kernel._state.entities[ME], kernel._state.entities[FOE]
    finally:
        kernel.shutdown()


def test_a_body_that_sees_the_real_strength_before_it_chooses_never_takes_the_fight_up(world, templates):
    """The first tick writes the memory that shows the real strength before the goal pass weighs the foe, so the kind belief takes up nothing. The
    foe stands where it is put; "never walks up" is read on the body's own positions: it is never east of where it stood, towards the foe."""
    state = _first_sight(world, templates, foe_atk=80)  # truly one band above it
    taken, stood, judged = [], [], []
    for tick, me, foe in _run(state, 80):
        judged.append(judge_power(me, foe, replace(state, tick=tick, entities={ME: me, FOE: foe})))
        stood.append(me.navigation.position[0])
        if _engaged_on(me, FOE):
            taken.append(tick)
    assert any(j.basis is PowerBasis.OBSERVED and not j.can_overcome for j in judged), "it knows the real strength"
    assert not taken, f"the fight is never taken up: {taken}"
    assert max(stood) <= state.entities[ME].navigation.position[0], f"it never walks up: {max(stood)}"


def test_a_begun_fight_is_given_up_once_the_real_strength_is_seen(world, templates):
    """The fight is taken up on the kind belief and no blow is held yet; the same body with the memory of the foe weighs it again on its turn and ends it."""
    state = _first_sight(world, templates, foe_atk=80)  # truly one band above it
    me, foe = state.entities[ME], state.entities[FOE]
    foe = replace(foe, navigation=replace(foe.navigation, position=(21.0, 10.0), last_position=None))
    step = ObjectiveState(id="step", kind=ObjectiveKind.DEFEAT_ENEMY, target=str(FOE), target_entity_id=FOE, status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p", kind=GoalKind.COMBAT_ENGAGE, status=ProjectStatus.ACTIVE, score=100.0, objectives=[step], active_objective_id="step")
    me = replace(me, strategic=replace(me.strategic, projects={"p": project}, current_project_id="p", current_objective_id="step"))
    state = replace(state, tick=state.tick + 10 + (-(state.tick + ME)) % 10, entities={ME: me, FOE: foe})  # an ordinary brain turn of ME
    assert close_entity_target_project(me, state, project) is None, "setup: on the belief the fight is kept"

    met = OpponentModel(subject_key=opponent_subject_key(FOE), estimated_power=1.0, uncertainty=0.5, confidence=0.5, outcomes=())
    memory = me.cognition.memory
    stats = {**memory.combat.opponent_stats, met.subject_key: met}
    seen = replace(me, cognition=replace(me.cognition, memory=replace(memory, combat=replace(memory.combat, opponent_stats=stats))))
    state = replace(state, entities={ME: seen, FOE: foe})
    judged = judge_power(seen, foe, state)
    assert judged.basis is PowerBasis.OBSERVED and not judged.can_overcome, "setup: it now knows the real strength"
    closed = close_entity_target_project(seen, state, project)
    assert closed is not None and closed.status != ProjectStatus.ACTIVE, "the begun fight is given up"


def test_a_truly_weaker_foe_first_sighted_far_off_is_walked_to_and_struck(world, templates):
    state = _first_sight(world, templates, foe_atk=20)  # truly one band below it
    assert any(foe.combat.hp < foe.combat.max_hp for _, _, foe in _run(state, 200)), "the body goes on and strikes"


def test_a_brave_bodys_begun_fight_survives_the_foe_stepping_back_and_returning(world, templates, pinned):
    me, foe = _pair(templates, bravery=1.0, foe_band=2, tiles=1)
    step = ObjectiveState(id="step", kind=ObjectiveKind.DEFEAT_ENEMY, target=str(FOE), target_entity_id=FOE, status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p", kind=GoalKind.COMBAT_ENGAGE, status=ProjectStatus.ACTIVE, score=100.0, objectives=[step], active_objective_id="step")
    me = replace(me, strategic=replace(me.strategic, projects={"p": project}, current_project_id="p", current_objective_id="step"),
                 task=replace(me.task, held_intent=HeldIntent(HeldAction.STRIKE, IntentSubject(SubjectKind.BODY, (FOE,)), 0)))
    for tiles in (1, 5, 1):
        stood = replace(foe, navigation=replace(foe.navigation, position=(10.0 + tiles, 10.0), last_position=None))
        state = scene(world, me, stood)
        state = replace(state, tick=state.tick + 10 + (-(state.tick + ME)) % 10)  # an ordinary brain turn of ME
        assert close_entity_target_project(me, state, project) is None, f"the fight is kept with the foe {tiles} tiles away"
