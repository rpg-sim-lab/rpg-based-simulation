"""TCK-20261023-AN-ACTING-HOSTILE-IS-AN-ACT-NOT-A-STATE (owner decision memo row 88).

A hostile acts on a subject only by an act the subject can observe: its last step closed the distance, or it took hp from the subject by a hit inside one brain cadence
(PERC-02b: the hostile's task, target and mode are intent and are never read). Wounded, adjacent, and outmatched are AGENCY-07 reasons that flight is warranted; they are not acts. `last_hit_tick` is the typed tick
of the last hit, written with `last_attacker_id` and hashed with it.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.movement_modes import MovementMode
from src.core.state import AuthoritativeState, TaskComponent
from src.core.updates import CombatUpdate, EntityUpdate
from src.engine.apply import ApplyPath
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.scheduler import NEED_WAKE_CADENCE
from src.engine.decision.threat_reading import ThreatTerm, read_threats
from src.engine.tactical_threat import hostile_acts_on
from tests.helpers.judgement import clock

TICK = 500


def _subject(**combat):
    return V2EntityBuilder(1).kind("hero").location(0.0, 0.0).combat(hp=100, max_hp=100, alive=True, **combat).build()


def _hostile(task=None, mode=MovementMode.WANDER, at=(1.0, 0.0)):
    h = (V2EntityBuilder(2).kind("monster").location(*at).identity(faction=Faction.MONSTER_HORDE)
         .combat(hp=100, max_hp=100, alive=True, readiness=100.0).navigation(movement_mode=mode).build())
    return replace(h, task=task) if task is not None else h


def _acts(hostile, subject=None, tick=TICK):
    return hostile_acts_on(hostile, subject or _subject(), tick)


# ---- (a) what the subject can observe of the hostile's motion ----------------------------------------------------------------------------------
# PERC-02b (divergence 2.211): the hostile's task, target and movement mode are its intent and are never read. The same scenarios as the old typed-work rows now
# say: the task alone does not act; a closing step does.

def _closing(h, at_from, moved=TICK - 1):
    """``h`` whose last step began at ``at_from``; the step is dated ``moved`` (the tick before the one these tests read at), because closing is an act only while recent."""
    return replace(h, navigation=replace(h.navigation, last_position=at_from, last_moved_tick=moved))


ATTACK_TASK = TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": 1})


@pytest.mark.parametrize("action", ["ATTACK", "SKILL"])
def test_an_attack_task_aimed_at_the_subject_does_not_act_until_the_hostile_closes_or_strikes(action):
    h = _hostile(TaskComponent(work_kind="ENTITY_ACT", payload={"action": action, "target_id": 1}))
    assert not _acts(h)
    assert _acts(_closing(h, (3.0, 0.0)))  # the same hostile, its last step closed the distance


@pytest.mark.parametrize("mode", [MovementMode.PURSUE, MovementMode.INTERCEPT])
def test_a_pursuit_or_intercept_acts_by_closing_not_by_its_mode_or_task(mode):
    h = _hostile(TaskComponent(work_kind="ENTITY_MOVE", payload={"target_position": (0.0, 0.0), "target_id": 1}), mode=mode)
    assert not _acts(h)  # the mode and the task are intent: not read
    assert _acts(_closing(h, (4.0, 0.0)))


def test_bracketing_acts_by_closing_whatever_its_typed_target():
    task = lambda target: TaskComponent(work_kind="ENTITY_MOVE", payload={"target_position": (2.0, 2.0), "reason": "BRACKETING", "target_id": target})
    assert not _acts(_hostile(task(1), mode=MovementMode.REPOSITION))
    assert _acts(_closing(_hostile(task(9), mode=MovementMode.REPOSITION), (4.0, 0.0)))  # closing is observable whoever it is for; the target is not read


def test_an_attack_aimed_at_someone_else_that_has_not_closed_does_not_act_on_the_subject():
    assert not _acts(_hostile(TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": 9})))


@pytest.mark.parametrize("task,mode", [
    (TaskComponent(work_kind="ENTITY_ACT", payload={"action": "HOLD", "reason": "WATCH_HOSTILE", "target_id": 1}), MovementMode.WANDER),
    (TaskComponent(work_kind="ENTITY_ACT", payload={"action": "HOLD", "reason": "HOLD_CHOKEPOINT", "target_id": 1}), MovementMode.HOLD),
    (TaskComponent(work_kind="ENTITY_MOVE", payload={"target_position": (0.0, 0.0), "reason": "KITING", "target_id": 1}), MovementMode.RETREAT),
    (TaskComponent(work_kind="ENTITY_MOVE", payload={"target_position": (0.0, 0.0), "reason": "SEEK_COVER", "target_id": 1}), MovementMode.REPOSITION),
    (TaskComponent(work_kind="ENTITY_MOVE", payload={"target_position": (0.0, 0.0), "reason": "GUARDING_ALLY", "target_id": 1}), MovementMode.GUARD),
    (TaskComponent(work_kind="ENTITY_ACT", payload={"action": "INTERACT", "target_id": 1}), MovementMode.WANDER),
])
def test_a_bare_target_id_on_watching_guarding_kiting_cover_or_holds_is_not_an_act(task, mode):
    assert not _acts(_hostile(task, mode=mode))


def test_a_hostile_closing_from_beyond_threat_range_does_not_act():
    """Designer ruling (PERC-02b risk 1): the closing step acts only within THREAT_RANGE, the bound the CLOSING term already has; a passer-by one step closer does not make a need yield."""
    assert not _acts(_closing(_hostile(at=(6.0, 0.0)), (7.0, 0.0)))
    assert _acts(_closing(_hostile(at=(4.0, 0.0)), (5.0, 0.0)))


def test_a_hostile_that_steps_away_does_not_act():
    assert not _acts(_closing(_hostile(at=(4.0, 0.0)), (3.0, 0.0)))


# ---- the states are not acts ---------------------------------------------------------------------------------------------------------------------

def test_wounded_adjacent_closing_and_outmatched_are_threat_terms_but_not_acts():
    subject = replace(_subject(), combat=replace(_subject().combat, hp=30, max_hp=100))
    hostile = replace(_hostile(at=(1.0, 0.0)), navigation=replace(_hostile().navigation, last_position=(4.0, 0.0), last_moved_tick=TICK - 1),
                      combat=replace(_hostile().combat, atk=80, max_hp=400, hp=400))
    terms = read_threats(subject, [hostile], clock()).terms
    assert {ThreatTerm.WOUNDED, ThreatTerm.ADJACENT, ThreatTerm.CLOSING, ThreatTerm.OUTMATCHED} <= set(terms)
    assert hostile_acts_on(hostile, subject, TICK)  # PERC-02b: the closing step is observable, so it is the act (the one observable, divergence 2.211)
    still = replace(hostile, navigation=replace(hostile.navigation, last_position=None))
    assert not hostile_acts_on(still, subject, TICK)  # adjacent and strong but standing: a state, not an act (known limit)


# ---- (b) the hit window ---------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("ago,expected", [(0, True), (NEED_WAKE_CADENCE, True), (NEED_WAKE_CADENCE + 1, False)])
def test_a_hit_by_the_hostile_acts_for_one_brain_cadence(ago, expected):
    subject = _subject()
    subject = replace(subject, combat=replace(subject.combat, last_attacker_id=2, last_hit_attackers=(2,), last_hit_tick=TICK - ago))
    assert _acts(_hostile(), subject) is expected


def test_a_hit_by_another_body_does_not_make_this_hostile_act():
    subject = _subject()
    subject = replace(subject, combat=replace(subject.combat, last_attacker_id=99, last_hit_attackers=(99,), last_hit_tick=TICK))
    assert not _acts(_hostile(), subject)


def test_a_never_hit_subject_has_no_last_hit():
    assert _subject().combat.last_hit_tick is None
    assert not _acts(_hostile())


# ---- (b) past the starving line a hit acts only while its hitter can still reach the subject (TCK-20261115-PAST-THE-STARVING-LINE-...) ------------------------------------

def _hit_subject(hunger, ago=3):
    subject = _subject()
    return replace(subject, biological=replace(subject.biological, hunger=hunger),
                   combat=replace(subject.combat, last_attacker_id=2, last_hit_attackers=(2,), last_hit_tick=TICK - ago))


def _ranged(at, reach):
    hostile = _hostile(at=at)
    return replace(hostile, combat=replace(hostile.combat, range=reach))


def test_past_the_starving_line_a_hit_by_a_hitter_out_of_reach_and_not_pursuing_does_not_act():
    from src.engine.starvation import STARVING_LINE

    assert not _acts(_hostile(at=(5.0, 0.0)), _hit_subject(STARVING_LINE))


def test_past_the_starving_line_a_hit_by_an_adjacent_hitter_acts():
    assert _acts(_hostile(at=(1.0, 0.0)), _hit_subject(100.0))


def test_past_the_starving_line_a_hitter_out_of_reach_that_is_closing_on_the_subject_acts_through_its_step():
    pursuing = _closing(_hostile(TaskComponent(work_kind="ENTITY_MOVE", payload={"target_position": (0.0, 0.0), "target_id": 1}), mode=MovementMode.PURSUE, at=(4.0, 0.0)), (5.0, 0.0))
    assert _acts(pursuing, _hit_subject(100.0))
    still = _hostile(TaskComponent(work_kind="ENTITY_MOVE", payload={"target_position": (0.0, 0.0), "target_id": 1}), mode=MovementMode.PURSUE, at=(4.0, 0.0))
    assert not _acts(still, _hit_subject(100.0))  # PERC-02b: its pursue task and mode alone are intent, not read


def test_below_the_starving_line_a_hit_by_a_hitter_out_of_reach_still_acts_for_the_window():
    from src.engine.starvation import STARVING_LINE

    assert _acts(_hostile(at=(5.0, 0.0)), _hit_subject(STARVING_LINE - 0.5))


def test_past_the_starving_line_a_ranged_hitter_acts_while_the_subject_is_inside_its_range():
    assert _acts(_ranged((3.0, 0.0), 4), _hit_subject(100.0))
    assert not _acts(_ranged((5.0, 0.0), 4), _hit_subject(100.0))


def test_the_reach_is_inclusive_and_never_below_one_tile():
    zero_range = _ranged((1.0, 0.0), 0)  # a range of 0 still reaches the adjacent tile: max(1, range)
    assert _acts(zero_range, _hit_subject(100.0))
    assert _acts(_ranged((2.0, 2.0), 4), _hit_subject(100.0)) and not _acts(_ranged((3.0, 2.0), 4), _hit_subject(100.0))  # Manhattan 4 reaches, 5 does not


def test_the_window_is_unchanged_past_the_line_a_hit_inside_it_and_reach_acts_and_one_tick_after_it_does_not():
    assert _acts(_hostile(at=(1.0, 0.0)), _hit_subject(100.0, ago=NEED_WAKE_CADENCE))
    assert not _acts(_hostile(at=(1.0, 0.0)), _hit_subject(100.0, ago=NEED_WAKE_CADENCE + 1))


def test_past_the_starving_line_each_member_of_a_group_hit_is_judged_on_its_own_reach():
    from src.engine.starvation import STARVING_LINE
    from src.engine.tactical_threat import need_yields

    near, far = _hostile(at=(1.0, 0.0)), replace(_hostile(at=(5.0, 0.0)), id=3)
    group = _hit_subject(STARVING_LINE)
    group = replace(group, combat=replace(group.combat, last_hit_attackers=(2, 3)))
    assert _acts(near, group) and not _acts(far, group)
    assert need_yields(group, [near, far], TICK)  # yields through the adjacent member alone
    assert not need_yields(group, [far], TICK)  # with the adjacent member out of the set, the far one does not hold the need


# ---- last_hit_tick: written by the patch with its attacker, hashed ---------------------------------------------------------------------------

def _apply(entity, combat_update):
    return ApplyPath._apply_entity_update(entity, EntityUpdate(entity_id=entity.id, combat=combat_update))


def test_a_damaging_hit_writes_the_attacker_and_the_tick_together():
    hit = _apply(_subject(), CombatUpdate(damage_taken=5, hp_delta=-5, attacker_id=2, hit_tick_set=TICK))
    assert (hit.combat.last_attacker_id, hit.combat.last_hit_tick) == (2, TICK)


def test_a_zero_damage_or_attackerless_update_leaves_the_last_hit_alone():
    base = _apply(_subject(), CombatUpdate(damage_taken=5, hp_delta=-5, attacker_id=2, hit_tick_set=TICK))
    for update in (CombatUpdate(hp_delta=-3, hazard_damage=3), CombatUpdate(attacker_id=7, outcome_kind="REJECTED", hit_tick_set=TICK + 5)):
        after = _apply(base, update)
        assert (after.combat.last_attacker_id, after.combat.last_hit_tick) == (2, TICK)


def test_the_combat_resolution_stamps_the_tick_of_the_hit():
    from src.engine.combat import CombatResolutionSystem

    attacker = replace(_hostile(), combat=replace(_hostile().combat, atk=50))
    state = AuthoritativeState(tick=TICK, seed=1, entities={1: _subject(), 2: attacker})
    update = CombatResolutionSystem.resolve_attack(attacker, state.entities[1], state)
    assert update.damage_taken > 0 and update.attacker_id == 2 and update.hit_tick_set == TICK


def test_last_hit_tick_is_canonical_state_and_in_the_proof_digest():
    """Typed durable state, emitted in the canonical dict (None when never hit), and hashed by the v3 proof digest
    (TCK-20261024-PROOF-DIGEST-HASHES-THE-CARRIED-STATE-IT-OMITS; it was excluded under v2 by perf ruling PERF-D5 (ii))."""
    never = _subject()
    assert never.combat.to_canonical_dict()["last_hit_tick"] is None
    hit = replace(never, combat=replace(never.combat, last_hit_tick=TICK))
    assert hit.combat.to_canonical_dict()["last_hit_tick"] == TICK

    def digest(entity):
        return CanonicalStateHasher.get_hash(AuthoritativeState(tick=3, seed=1, entities={1: entity}))

    assert digest(hit) != digest(never)  # changing last_hit_tick alone changes get_hash
    assert CanonicalStateHasher.to_canonical_data(AuthoritativeState(tick=3, seed=1, entities={1: hit}))["entities"]["1"]["combat"]["last_hit_tick"] == TICK


def test_last_hit_tick_survives_a_scenario_checkpoint_round_trip():
    """The checkpoint pickles the state, so the excluded-from-digest field is still carried across save and restore."""
    import pickle

    subject = replace(_subject(), combat=replace(_subject().combat, last_attacker_id=2, last_hit_attackers=(2,), last_hit_tick=TICK))
    state = AuthoritativeState(tick=3, seed=1, entities={1: subject})
    restored = pickle.loads(pickle.dumps(state, protocol=pickle.HIGHEST_PROTOCOL))
    assert (restored.entities[1].combat.last_attacker_id, restored.entities[1].combat.last_hit_tick) == (2, TICK)
