"""The danger reports of the town's answer to an attack (TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT, step A).

Covers the writer (seen, heard, who is excluded, merge and upgrade, the bound, the four named ends), the canonical dict, the scoring reads and the objective they give.
Numbers come from the data record; no test pins a shipped value."""
import dataclasses

import pytest

import src.core.registries  # noqa: F401
from src.ai.goals.live_record_route import repoint_report_to_seen
from src.ai.goals.report_answer import report_outcome
from src.ai.goals.scorers import CombatEngageScorer
from src.content.danger_settings import danger_settings
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.core.danger_report_objective import has_new_report
from src.core.movement_modes import MovementMode
from src.core.state import LifeStage
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.core.update_models.combat import CombatUpdate, FightBlow
from src.core.updates import EntityUpdate, StateUpdate
from src.engine import body_verdicts
from src.engine import danger_reports as dr
from src.engine.decision.motive import engage_motive
from tests.helpers.entities import make_entity, make_state

MIDDAY = 1200
BANDIT, VICTIM = 1, 2


def _body(i, faction, x, archetype=None, **extra):
    props = {"faction_id": faction}
    if archetype:
        props["archetype_id"] = archetype
    return make_entity(i, kind="human", pos=(float(x), 0.0), properties=props, **extra)


def _bandit(x=0):
    return _body(BANDIT, "bandit_company", x, "bandit_cutpurse")


def _victim(x=1, faction="town_council"):
    return _body(VICTIM, faction, x, "village_worker")


def _guard(i, x):
    return _body(i, "town_council", x, "frontier_guard")


def _state(*entities, tick=100):
    return make_state(entities=entities, tick=tick, world_time=MIDDAY)


def _hit(state, *, attacker=BANDIT, victim=VICTIM):
    combat = CombatUpdate(attacker_id=attacker, hit_tick_set=state.tick, damage_taken=5)
    return StateUpdate(entity_updates={victim: EntityUpdate(entity_id=victim, combat=combat)})


def _reports(update, entity_id):
    upd = update.entity_updates.get(entity_id)
    return () if upd is None or upd.cognition_bundle_set is None else upd.cognition_bundle_set.memory.dangers


def _with(entity, *reports):
    memory = dataclasses.replace(entity.cognition.memory, dangers=tuple(reports))
    return dataclasses.replace(entity, cognition=dataclasses.replace(entity.cognition, memory=memory))


def _report(place=(1.0, 0.0), affected=VICTIM, source=None, tick=99, sense=DangerSense.HEARD):
    return DangerReport(kind=DangerKind.ATTACK, affected_id=affected, place=place, first_tick=tick, last_tick=tick, sense=sense, source_id=source)


# --- the writer -----------------------------------------------------------------------------------------------------------------------

def test_a_body_near_the_fight_records_the_attacker_it_saw():
    state = _state(_bandit(), _victim(), _guard(3, 5))
    (report,) = _reports(dr.DangerReportPhase.apply(state, _hit(state)), 3)
    assert (report.sense, report.source_id, report.affected_id) == (DangerSense.SEEN, BANDIT, VICTIM)


def test_a_body_beyond_sight_hears_the_cry_and_one_far_off_does_not():
    state = _state(_bandit(), _victim(), _guard(3, 14), _guard(4, 1 + danger_settings().alarm_hear_radius_tiles + 1))
    update = dr.DangerReportPhase.apply(state, _hit(state))
    (report,) = _reports(update, 3)
    assert (report.sense, report.source_id, report.place) == (DangerSense.HEARD, None, (1.0, 0.0))
    assert _reports(update, 4) == ()


def test_the_victim_and_the_attacker_get_no_report():
    state = _state(_bandit(), _victim(), _guard(3, 5))
    update = dr.DangerReportPhase.apply(state, _hit(state))
    assert _reports(update, BANDIT) == () and _reports(update, VICTIM) == ()


def test_a_world_with_no_attack_and_no_report_is_returned_unchanged():
    state = _state(_bandit(), _victim(), _guard(3, 5))
    update = StateUpdate()
    assert dr.DangerReportPhase.apply(state, update) is update
    assert "dangers" not in state.entities[3].cognition.memory.to_canonical_dict()


def test_a_report_is_part_of_the_canonical_dict():
    memory = _with(_guard(3, 5), _report()).cognition.memory
    assert memory.to_canonical_dict()["dangers"] == [_report().to_canonical_dict()]


def test_seeing_the_attacker_upgrades_the_heard_report_in_place():
    state = _state(_bandit(), _victim(), _with(_guard(3, 5), _report(tick=90)))
    (report,) = _reports(dr.DangerReportPhase.apply(state, _hit(state)), 3)
    assert (report.first_tick, report.last_tick, report.source_id, report.sense) == (90, state.tick, BANDIT, DangerSense.SEEN)


def test_the_bound_evicts_the_oldest_and_counts_it():
    limit = danger_settings().danger_reports_max
    held = [_report(affected=100 + i, place=(50.0 + 10 * i, 0.0), tick=50 + i) for i in range(limit)]
    state = _state(_bandit(), _victim(), _with(_guard(3, 5), *held))
    update = dr.DangerReportPhase.apply(state, _hit(state))
    kept = {r.affected_id for r in _reports(update, 3)}
    assert len(kept) == limit and 100 not in kept and VICTIM in kept
    assert update.metric_counters["danger_report_end_evicted"] == 1


def test_the_bound_never_evicts_the_report_being_answered():
    limit = danger_settings().danger_reports_max
    answered, *others = [_report(affected=100 + i, place=(50.0 + 10 * i, 0.0), tick=50 + i) for i in range(limit)]
    guard = _with(_answering(_guard(3, 5), answered)[0], answered, *others)
    state = _state(_bandit(), _victim(), guard)
    kept = {r.affected_id for r in _reports(dr.DangerReportPhase.apply(state, _hit(state)), 3)}
    assert len(kept) == limit and {100, VICTIM} <= kept and 101 not in kept  # the oldest of the others goes


def test_with_room_for_one_the_answered_report_stays_and_the_eviction_is_counted(monkeypatch):
    monkeypatch.setattr(dr, "danger_settings", lambda one=dataclasses.replace(danger_settings(), danger_reports_max=1): one)
    answered = _report(affected=100, place=(50.0, 0.0), tick=50)
    guard = _with(_answering(_guard(3, 5), answered)[0], answered)
    state = _state(_bandit(), _victim(), guard)
    update = dr.DangerReportPhase.apply(state, _hit(state))
    assert _reports(update, 3) == ()  # no write: the body keeps the report it holds
    assert update.metric_counters["danger_report_end_evicted"] == 1


def _fighting(guard, target_id):
    """The guard on a step to defeat ``target_id``."""
    step = ObjectiveState(id="step", kind=ObjectiveKind.DEFEAT_ENEMY, target=str(target_id), target_entity_id=target_id, status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p", kind=GoalKind.COMBAT_ENGAGE, score=10.0, objectives=[step], active_objective_id="step")
    return dataclasses.replace(guard, strategic=dataclasses.replace(guard.strategic, projects={"p": project}, current_project_id="p", current_objective_id="step"))


def _on_task(body, target_id, work_kind, mode=MovementMode.HOLD, **payload):
    """The body with no project, on a task of ``work_kind`` that names ``target_id``."""
    return dataclasses.replace(body, task=dataclasses.replace(body.task, work_kind=work_kind, payload={"target_id": target_id, **payload}),
                               navigation=dataclasses.replace(body.navigation, movement_mode=mode))


def _after_one_more_hit(guard, *others):
    """The reports the guard holds, as (victim, attacker), after it sees one more attack than its list has room for."""
    state = _state(_bandit(), _victim(), guard, *others)
    return [(r.affected_id, r.source_id) for r in _reports(dr.DangerReportPhase.apply(state, _hit(state)), 3)]


OTHER_ATTACKER = 77  # the body being fought; it attacks nobody this tick


def _held(sources):
    return [_report(affected=100 + i, place=(50.0 + 10 * i, 0.0), tick=50 + i, source=source, sense=DangerSense.SEEN) for i, source in enumerate(sources)]


@pytest.mark.parametrize("attacker", [_body(OTHER_ATTACKER, "bandit_company", 7, "bandit_cutpurse"),
                                      make_entity(OTHER_ATTACKER, kind="wolf", pos=(7.0, 0.0), properties={"faction_id": "wild_beast_pack", "archetype_id": "hungry_wolf"})], ids=["person", "wolf_attacker"])
@pytest.mark.parametrize("holder", [_guard(3, 5), make_entity(3, kind="wolf", pos=(5.0, 0.0), properties={"faction_id": "wild_beast_pack", "archetype_id": "hungry_wolf"})], ids=["guard", "wolf"])
@pytest.mark.parametrize("fighting", [lambda b, target: _fighting(b, target), lambda b, target: _on_task(b, target, "ENTITY_ACT", action="ATTACK"), lambda b, target: _on_task(b, target, "ENTITY_MOVE", MovementMode.PURSUE)],
                         ids=["by_its_step", "by_a_blow", "by_a_chase"])
def test_the_report_that_names_the_body_being_fought_outlives_newer_reports(holder, attacker, fighting):
    others = [None] * (danger_settings().danger_reports_max - 1)
    held = _held([OTHER_ATTACKER, *others])
    kept = _after_one_more_hit(fighting(_with(holder, *held), OTHER_ATTACKER), attacker)
    assert (100, OTHER_ATTACKER) in kept and (101, None) not in kept and (VICTIM, BANDIT) in kept
    assert (100, OTHER_ATTACKER) not in _after_one_more_hit(_with(holder, *held), attacker)  # control: in no fight it is the oldest and goes
    assert (100, OTHER_ATTACKER) not in _after_one_more_hit(fighting(_with(holder, *held), OTHER_ATTACKER + 1), attacker)  # or when it fights another body


@pytest.mark.parametrize("task", [("ENTITY_MOVE", MovementMode.GUARD, {}), ("ENTITY_MOVE", MovementMode.RETREAT, {}), ("ENTITY_ACT", MovementMode.HOLD, {"action": "HOLD"}),
                                  ("ENTITY_ACT", MovementMode.HOLD, {"action": "TRADE"})], ids=["guarding", "fleeing", "watching", "trading"])
def test_a_task_that_names_a_body_without_fighting_it_protects_no_report(task):
    work_kind, mode, payload = task
    held = _held([OTHER_ATTACKER] + [None] * (danger_settings().danger_reports_max - 1))
    holder = _on_task(_with(_guard(3, 5), *held), OTHER_ATTACKER, work_kind, mode, **payload)
    assert (100, OTHER_ATTACKER) not in _after_one_more_hit(holder)


def test_when_every_report_names_the_body_being_fought_only_the_oldest_goes():
    limit = danger_settings().danger_reports_max
    kept = _after_one_more_hit(_fighting(_with(_guard(3, 5), *_held([BANDIT] * limit)), BANDIT))
    assert sorted(victim for victim, _ in kept) == sorted([VICTIM, *range(101, 100 + limit)])


def test_two_equally_new_reports_about_the_body_being_fought_keep_the_same_one_in_any_order():
    guard = _fighting(_guard(3, 5), BANDIT)
    pair = [_report(affected=i, source=BANDIT, tick=50) for i in (100, 101)]
    assert dr._acted_on(pair, guard) is dr._acted_on(pair[::-1], guard) is pair[1]


def _two_hits(state, first, last):
    """The victim's update after two hits in one tick, merged as the pipeline merges them: the last one replaces the attacker set, the blows add up."""
    def hit(attacker):
        blow = FightBlow(attacker_id=attacker, defender_id=VICTIM, damage=5, tick=state.tick, attacker_level=1, attacker_band=None, defender_level=1, defender_band=None)
        return CombatUpdate(attacker_id=attacker, hit_tick_set=state.tick, damage_taken=5, fight_blows=(blow,))
    return StateUpdate(entity_updates={VICTIM: EntityUpdate(entity_id=VICTIM, combat=hit(first).merge(hit(last)))})


def test_nobody_who_struck_the_victim_this_tick_gets_a_report():
    other = _body(9, "bandit_company", 2, "bandit_cutpurse")
    state = _state(_bandit(), other, _victim(), _guard(3, 5))
    update = dr.DangerReportPhase.apply(state, _two_hits(state, BANDIT, other.id))
    assert _reports(update, BANDIT) == () and _reports(update, other.id) == ()
    assert len(_reports(update, 3)) == 1


@pytest.mark.parametrize("first,last", [(BANDIT, 9), (9, BANDIT)])
def test_a_witness_names_the_last_hits_attacker_first(first, last):
    state = _state(_bandit(), _body(9, "bandit_company", 2, "bandit_cutpurse"), _victim(), _guard(3, 5))
    (report,) = _reports(dr.DangerReportPhase.apply(state, _two_hits(state, first, last)), 3)
    assert report.source_id == last


def test_a_witness_that_sees_only_an_earlier_attacker_names_it():
    state = _state(_bandit(), _body(9, "bandit_company", 60, "bandit_cutpurse"), _victim(), _guard(3, 5))
    (report,) = _reports(dr.DangerReportPhase.apply(state, _two_hits(state, BANDIT, 9)), 3)
    assert (report.source_id, report.sense) == (BANDIT, DangerSense.SEEN)


def test_the_relation_to_the_victim_is_asked_at_the_reports_place(monkeypatch):
    """A check of the read, not of an outcome: no faction pair's verdict depends on the distance here today."""
    asked = []
    monkeypatch.setattr(dr, "are_entities_hostile", lambda holder, other, context: asked.append(context.distance) or False)
    guard = _with(_guard(3, 15), _report(place=(1.0, 0.0)))
    dr.reported_dangers(guard, _state(_victim(90, "merchant_league"), guard))
    assert asked == [14.0]


@pytest.mark.parametrize(
    "guard_x,report,cause",
    [
        (5, "old", "forgotten"),
        (30, "dead_source", "source_dead_seen"),
        (1, "empty_place", "place_reached_empty"),
    ],
)
def test_a_report_ends_for_a_named_cause(guard_x, report, cause):
    bandit = _bandit(32 if report == "dead_source" else 200)
    if report == "dead_source":
        bandit = dataclasses.replace(bandit, combat=dataclasses.replace(bandit.combat, alive=False))
    held = {
        "old": _report(tick=1),
        "dead_source": _report(source=BANDIT),
        "empty_place": _report(),
    }[report]
    tick = held.last_tick + danger_settings().danger_report_forget_ticks + 1 if report == "old" else 100
    state = _state(bandit, _with(_guard(3, guard_x), held), tick=tick)
    update = dr.DangerReportPhase.apply(state, StateUpdate())
    assert _reports(update, 3) == ()
    assert update.metric_counters[f"danger_report_end_{cause}"] == 1


# --- renewal: a landed hit between the holder and the named source ---------------------------------------------------------------------

HOLDER = 3


def _asleep(body):
    return dataclasses.replace(body, task=dataclasses.replace(body.task, work_kind="ENTITY_ACT", payload={"action": "SLEEP"}))


def _after_tick(update_of, *, report, holder=None, tick=100):
    """The holder's report about the far victim after one tick with ``update_of(state)``, or None when it is gone."""
    guard = _with(holder or _guard(HOLDER, 5), report)
    state = _state(_bandit(), _victim(), guard, _body(9, "bandit_company", 6, "bandit_cutpurse"), tick=tick)
    update = dr.DangerReportPhase.apply(state, update_of(state))
    bundle = update.entity_updates.get(HOLDER)
    reports = state.entities[HOLDER].cognition.memory.dangers if bundle is None or bundle.cognition_bundle_set is None else bundle.cognition_bundle_set.memory.dangers
    return next((r for r in reports if r.first_tick == report.first_tick and r.affected_id == report.affected_id), None)


GONE_VICTIM = 50  # nobody hits it this tick, so only renewal can touch its report


def _old_report(source=BANDIT, tick=90):
    return _report(affected=GONE_VICTIM, place=(40.0, 0.0), source=source, tick=tick, sense=DangerSense.SEEN)


@pytest.mark.parametrize("attacker,victim", [(HOLDER, BANDIT), (BANDIT, HOLDER)], ids=["own_hit", "felt_hit"])
@pytest.mark.parametrize("holder", [None, _asleep(_guard(HOLDER, 5))], ids=["awake", "asleep"])
def test_a_landed_hit_between_the_holder_and_the_source_renews_the_report(attacker, victim, holder):
    held = _old_report()
    renewed = _after_tick(lambda s: _hit(s, attacker=attacker, victim=victim), report=held, holder=holder)
    assert renewed == dataclasses.replace(held, last_tick=100)


@pytest.mark.parametrize("combat", [CombatUpdate(attacker_id=HOLDER, outcome_kind="REJECTED"), CombatUpdate(attacker_id=HOLDER)], ids=["refused", "no_hit"])
def test_a_miss_renews_nothing(combat):
    held = _old_report()
    assert _after_tick(lambda s: StateUpdate(entity_updates={BANDIT: EntityUpdate(entity_id=BANDIT, combat=combat)}), report=held) == held


@pytest.mark.parametrize("attacker,victim", [(9, BANDIT), (HOLDER, 9), (9, HOLDER)], ids=["another_hits_the_source", "holder_hits_another", "another_hits_the_holder"])
def test_a_hit_with_another_body_renews_nothing(attacker, victim):
    held = _old_report()
    assert _after_tick(lambda s: _hit(s, attacker=attacker, victim=victim), report=held) == held


def test_a_report_with_no_source_is_not_renewed():
    held = _old_report(source=None)
    assert _after_tick(lambda s: _hit(s, attacker=HOLDER, victim=BANDIT), report=held) == held


def test_a_hit_on_the_tick_a_report_would_be_forgotten_keeps_it():
    held = _old_report(tick=1)
    tick = 1 + danger_settings().danger_report_forget_ticks + 1
    assert _after_tick(lambda s: StateUpdate(), report=held, tick=tick) is None
    assert _after_tick(lambda s: _hit(s, attacker=HOLDER, victim=BANDIT), report=held, tick=tick) == dataclasses.replace(held, last_tick=tick)


@pytest.mark.parametrize("attacker,victim", [(HOLDER, BANDIT), (BANDIT, HOLDER), (None, None)], ids=["own_hit", "felt_hit", "no_hit"])
def test_the_memory_counts_from_the_last_hit(attacker, victim):
    forget, hit_at = danger_settings().danger_report_forget_ticks, 250
    held = _old_report(tick=1)
    update_of = (lambda s: StateUpdate()) if attacker is None else (lambda s: _hit(s, attacker=attacker, victim=victim))
    after_hit = _after_tick(update_of, report=held, tick=hit_at)
    last = 1 if attacker is None else hit_at
    assert after_hit == dataclasses.replace(held, last_tick=last)
    assert _after_tick(lambda s: StateUpdate(), report=after_hit, tick=last + forget) == after_hit
    assert _after_tick(lambda s: StateUpdate(), report=after_hit, tick=last + forget + 1) is None


# --- the scoring reads ------------------------------------------------------------------------------------------------------------------

def test_a_guard_that_heard_proposes_an_engage_step_to_the_place():
    guard = _with(_guard(3, 15), _report())
    score = CombatEngageScorer().score(guard, _state(_victim(), guard))
    assert score.kind == GoalKind.COMBAT_ENGAGE and score.utility > 0.0
    assert score.target_id == dr.report_target_id(_report()) and score.target_entity_id is None
    assert score.target_pos == (1.0, 0.0) and score.metadata["obj_kind"] == ObjectiveKind.REACH_LOCATION


def test_the_answer_follows_the_archetype_weight_and_the_relation_to_the_victim():
    victim = _victim()

    def factor(entity):
        answers = dr.reported_dangers(_with(entity, _report()), _state(victim, entity))
        return answers[0].factor if answers else 0.0

    guard, worker = _guard(3, 15), _body(3, "town_council", 15, "village_worker")
    assert factor(guard) > factor(worker) > 0.0
    assert factor(guard) > factor(_body(3, "forest_wardens", 15, "frontier_guard")) > factor(_body(3, "merchant_league", 15, "frontier_guard")) > 0.0
    assert factor(_body(3, "hero_guild", 15, "frontier_guard")) == 0.0  # no relationship row to the town
    assert factor(_body(3, "bandit_company", 15, "frontier_guard")) == 0.0
    assert factor(_body(3, "town_council", 15)) == 0.0
    assert factor(_guard(3, 5)) > factor(_guard(3, 15))


def test_a_child_does_not_answer_a_report_and_an_elder_answers_as_an_adult(monkeypatch):
    victim = _victim()

    def factors(stage):
        guard = _guard(3, 15)
        guard = _with(dataclasses.replace(guard, identity=dataclasses.replace(guard.identity, life_stage=stage)), _report())
        return [a.factor for a in dr.reported_dangers(guard, _state(victim, guard))]

    assert factors(LifeStage.CHILD) == []
    assert factors(LifeStage.ADULT) == factors(LifeStage.ELDER) != []
    open_to_children = dataclasses.replace(danger_settings(), life_stage_answer_factor={"CHILD": 1.0, "ADULT": 1.0, "ELDER": 1.0})
    monkeypatch.setattr(body_verdicts, "danger_settings", lambda: open_to_children)
    assert factors(LifeStage.CHILD) == factors(LifeStage.ADULT)  # the rule is the data's


def test_an_elders_reported_answer_scores_as_an_adults_and_a_child_answers_no_report():
    victim = _victim()

    def answer(stage):
        guard = _guard(3, 15)
        guard = _with(dataclasses.replace(guard, identity=dataclasses.replace(guard.identity, life_stage=stage)), _report())
        state = _state(victim, guard)
        return guard, state, CombatEngageScorer().score(guard, state).utility

    guard, state, adult = answer(LifeStage.ADULT)
    (reported,) = dr.reported_dangers(guard, state)
    assert adult == pytest.approx(engage_motive(guard) * reported.factor) and adult > 0  # an adult's score is what it was
    assert answer(LifeStage.ELDER)[2] == pytest.approx(adult)  # the engage motive's own stage factor is not applied a second time
    assert answer(LifeStage.CHILD)[2] == 0.0


@pytest.mark.parametrize("holder_faction, victim_faction, expected", [
    ("town_council", "merchant_league", 0.3),        # hostility none, trust medium
    ("town_council", "wild_fauna", 0.0),             # no relationship row
    ("undead_remnants", "wild_beast_pack", 0.0),     # hostility none, trust none
])
def test_another_faction_is_answered_only_through_a_row_with_no_hostility_and_some_trust(holder_faction, victim_faction, expected):
    holder, victim = _body(3, holder_faction, 15, "frontier_guard"), _victim(faction=victim_faction)
    relation, ally, _ = dr._relation(holder, victim, victim.navigation.position, danger_settings())
    assert relation == expected and not ally


def test_a_killed_victim_of_the_same_faction_is_still_answered():
    victim = _victim()
    dead = dataclasses.replace(victim, combat=dataclasses.replace(victim.combat, hp=0, alive=False))
    guard = _with(_guard(3, 15), _report())
    answers = dr.reported_dangers(guard, _state(dead, guard))
    assert answers and answers[0].factor > 0.0


def test_a_known_attacker_the_holder_is_not_hostile_to_gets_no_answer_and_ends_the_walk():
    hunter = _body(BANDIT, "hero_guild", 0, "adventurer_hero")
    known = _report(source=BANDIT)
    guard, _, step = _answering(_guard(3, 15), known)
    assert dr.reported_dangers(guard, _state(hunter, _victim(), guard)) == ()
    assert report_outcome(guard, _state(hunter, _victim(), guard), step) == (ObjectiveStatus.FAILED, ProjectStatus.ABANDONED)
    assert dr.reported_dangers(guard, _state(_bandit(), _victim(), guard))
    assert dr.reported_dangers(_with(_guard(3, 15), _report()), _state(hunter, _victim(), _guard(3, 15)))  # an unknown attacker is still answered


def test_a_reported_score_never_exceeds_the_seen_one_and_a_tie_goes_to_the_seen_target():
    guard = _with(_guard(3, 2), _report())
    score = CombatEngageScorer().score(guard, _state(_bandit(), _victim(), guard))
    assert score.target_entity_id == BANDIT


def test_the_known_attacker_of_an_ally_is_named_for_target_order():
    guard = _with(_guard(3, 5), _report(source=BANDIT))
    assert dr.reported_ally_attackers(guard, _state(_bandit(), _victim(), guard)) == frozenset({BANDIT})


# --- the objective ---------------------------------------------------------------------------------------------------------------------

def _answering(guard, report, score=10.0):
    step = ObjectiveState(id="step", kind=ObjectiveKind.REACH_LOCATION, target=dr.report_target_id(report), target_position=report.place, status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p", kind=GoalKind.COMBAT_ENGAGE, score=score, objectives=[step], active_objective_id="step")
    strategic = dataclasses.replace(guard.strategic, projects={"p": project}, current_project_id="p", current_objective_id="step")
    return dataclasses.replace(_with(guard, report), strategic=strategic), project, step


def test_the_target_id_survives_an_upgrade():
    heard = _report()
    assert dr.report_target_id(heard) == dr.report_target_id(dataclasses.replace(heard, source_id=BANDIT, sense=DangerSense.SEEN, last_tick=150, place=(3.0, 0.0)))


def test_an_answer_whose_report_is_gone_closes_the_project():
    guard, project, step = _answering(_guard(3, 15), _report())
    assert report_outcome(guard, _state(_victim(), guard), step) is None
    assert report_outcome(_with(guard), _state(_victim(), guard), step) == (ObjectiveStatus.FAILED, ProjectStatus.ABANDONED)


def test_seeing_the_attacker_re_points_the_same_project_with_the_candidate_score():
    guard, project, _ = _answering(_guard(3, 5), _report())
    candidate = CombatEngageScorer().score(guard, _state(_bandit(), _victim(), guard))
    update = repoint_report_to_seen(guard, project, candidate)
    (repointed,) = update.projects_add_or_update
    active = next(o for o in repointed.objectives if o.id == repointed.active_objective_id)
    assert repointed.id == project.id and repointed.score == candidate.utility
    assert (active.kind, active.target_entity_id) == (ObjectiveKind.DEFEAT_ENEMY, BANDIT)


def test_a_new_report_is_weighed_on_the_next_tick_only():
    guard = _with(_guard(3, 15), _report(tick=99))
    assert has_new_report(guard, 100)
    assert not has_new_report(guard, 101)


def test_a_body_at_work_is_woken_and_asked_to_stop():
    guard, project, step = _answering(_guard(3, 15), _report())
    record = ActionRecord("paid_shift", ActionTarget(TargetSort.BUILDING, 1), 1, 200)
    guard = dataclasses.replace(guard, action=record, task=dataclasses.replace(guard.task, work_kind="ENTITY_ACT", payload={}))
    assert dr.report_wants_brain(guard) is True
    released = dr.release_held_task(guard, project, step, EntityUpdate(entity_id=guard.id))
    assert released.task.payload_set == {"stop_action": True}


@pytest.mark.parametrize("action,wanted", [("WORK", True), ("INTERACT", True), ("SLEEP", False), ("ATTACK", False)])
def test_only_releasable_work_is_woken_and_dropped(action, wanted):
    guard, project, step = _answering(_guard(3, 15), _report())
    guard = dataclasses.replace(guard, task=dataclasses.replace(guard.task, work_kind="ENTITY_ACT", payload={"action": action}))
    assert dr.report_wants_brain(guard) is wanted
    released = dr.release_held_task(guard, project, step, EntityUpdate(entity_id=guard.id))
    assert (released.task is not None) is wanted


def test_a_body_whose_report_did_not_become_its_project_keeps_working():
    guard = _with(_guard(3, 15), _report())
    guard = dataclasses.replace(guard, task=dataclasses.replace(guard.task, work_kind="ENTITY_ACT", payload={"action": "WORK"}))
    assert dr.report_wants_brain(guard) is False
