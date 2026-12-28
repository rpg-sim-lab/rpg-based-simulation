"""TCK-20261109-A-FLIGHT-WEIGHS-THE-FREE-SWING-IT-WOULD-TAKE (divergence 2.202; Bible 02 section 7, CONFLICT-04 corollary).

A subject engaged with a hostile whose last felt blow is at least its remaining health does not flee into the free swing (COMB-009): it answers that hostile.
Scene: frontier_living_world s42, merchant 37 beside raider 24 (the real world the held-panic tests use), hunger below its line. As compiled the merchant judges itself
the stronger of the two; the rows about the flight make the raider its equal (``equal=True``), so that without the free-swing rule the flight would win them.
"""
from __future__ import annotations

from dataclasses import replace

from src.config.profiles import PROD_SMALL
from src.core.fight import FightOpponent, FightRecord
from src.core.movement_modes import MovementMode
from src.core.state import TaskComponent
from src.core.updates import EntityUpdate
from src.domains.combat_engagement.memory_store import opponent_subject_key
from src.domains.combat_engagement.schema import OpponentModel
from src.engine.apply import ApplyPath
from src.engine.engagement_hold import engagement_hold_ticks
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.power_judgement import judge_power
from src.engine.tactical import TacticalDecisionSystem
from src.platform.rng import DeterministicRNG
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.judgement import clock
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.helpers.scenario import DEFAULT_FLAGS, DEFAULT_SEED, compile_world

MERCHANT, HUNTER = 37, 24
HERE = (30.0, 30.0)


def _equalise(state, merchant, hunter, *, worn):
    """The hunter given the merchant's numbers, and remembered by it (so its true band is read). ``worn`` puts it under half health, as a hurt merchant is."""
    key = opponent_subject_key(hunter.id)
    memory = merchant.cognition.memory
    entry = OpponentModel(subject_key=key, estimated_power=1.0, uncertainty=0.5, confidence=0.5, outcomes=())
    combat_memory = replace(memory.combat, opponent_stats={**memory.combat.opponent_stats, key: entry})
    merchant = replace(merchant, cognition=replace(merchant.cognition, memory=replace(memory, combat=combat_memory)))
    max_hp = merchant.combat.max_hp
    stats = replace(hunter.combat, atk=merchant.combat.atk, def_stat=merchant.combat.def_stat, max_hp=max_hp, hp=max_hp // 3 if worn else max_hp)
    hunter = replace(hunter, combat=stats)
    object.__setattr__(state, "entities", {**state.entities, merchant.id: merchant, hunter.id: hunter})
    judged = judge_power(merchant, hunter, state)
    assert judged.own_band == judged.perceived_band, "setup: the two must be equals as the merchant judges them"
    return state, merchant


def _scene(hp=15, damage=17, attacker=HUNTER, readiness=100.0, hunter_at=(30.0, 29.0), style=1, hostile=HUNTER, extra=None, equal=False):
    state = compile_world("frontier_living_world", 42)
    m, h = state.entities[MERCHANT], state.entities[hostile]
    attacker = hostile if attacker == HUNTER else attacker
    combat = replace(m.combat, hp=hp, max_hp=300, readiness=readiness, last_attacker_id=attacker, last_hit_tick=state.tick, last_hit_damage=damage, last_hit_attackers=(attacker,), last_hit_damages=(damage,))
    if style is not None:
        combat = replace(combat, action_style=style)
    m = replace(m, navigation=replace(m.navigation, position=HERE, movement_mode=MovementMode.REGROUP), combat=combat,
                biological=replace(m.biological, hunger=80.0))
    h = replace(h, navigation=replace(h.navigation, position=hunter_at))
    entities = {MERCHANT: m, hostile: h}
    if extra is not None:  # a second engaged hostile that has never hit the subject
        other_id, other_at = extra
        o = state.entities[other_id]
        entities[other_id] = replace(o, navigation=replace(o.navigation, position=other_at))
    object.__setattr__(state, "entities", entities)
    if equal:
        return _equalise(state, m, h, worn=True)
    return state, m


def _decide(state, entity):
    return TacticalDecisionSystem.evaluate_entity_intent(state, entity)


def _payload(update):
    return (update.task.payload_set or {}) if update.task else {}


def _flees(update):
    return _payload(update).get("reason") == "FLEE_THREAT"


def test_1_a_lethal_felt_blow_withholds_the_flight_and_attacks_at_full_readiness():
    state, m = _scene(hp=15, damage=17, equal=True)
    up = _decide(state, m)
    assert not _flees(up) and _payload(up)["action"] == "ATTACK" and _payload(up)["target_id"] == HUNTER


def test_2_below_full_readiness_the_subject_holds_between_blows():
    state, m = _scene(hp=15, damage=17, readiness=60.0, equal=True)
    up = _decide(state, m)
    assert _payload(up).get("reason") == "HOLD_BETWEEN_BLOWS" and _payload(up)["target_id"] == HUNTER


def test_3_a_blow_that_would_not_zero_it_still_flees():
    state, m = _scene(hp=18, damage=17, equal=True)
    assert _flees(_decide(state, m))


def test_4_a_swing_equal_to_hp_is_lethal():
    state, m = _scene(hp=17, damage=17, equal=True)
    assert not _flees(_decide(state, m))


def test_5_an_unfelt_hostile_is_not_assumed_lethal():
    """No blow of its own has landed, so it is near and not engaged: the merchant keeps away, and strikes nobody."""
    for attacker in (None, 9999):
        state, m = _scene(hp=1, damage=17, attacker=attacker, equal=True)
        up = _decide(state, m)
        assert _payload(up).get("reason") == "KEEP_DISTANCE" and _payload(up).get("action") != "ATTACK", attacker


def test_7_an_evasive_flight_is_unaffected_because_the_free_swing_cannot_reach_it():
    state, m = _scene(hp=5, damage=17, style=2, equal=True)
    assert _flees(_decide(state, m))


def test_8_a_felt_attacker_no_longer_engaged_does_not_hold_the_subject():
    state, m = _scene(hp=5, damage=17, hunter_at=(30.0, 27.0))
    object.__setattr__(state, "world_time", DAY_WORLD_TIME)  # by night the raider three tiles off is not seen, so it cannot be judged an equal
    state, m = _equalise(state, m, state.entities[HUNTER], worn=True)
    assert _flees(_decide(state, m))


def test_6_only_the_felt_hostile_counts_among_several_engaged():
    for hp, flees in ((9, False), (11, True)):
        state, m = _scene(hp=hp, damage=10, extra=(25, (29.0, 30.0)), equal=True)
        assert _flees(_decide(state, m)) is flees, hp


def test_9_when_the_attack_is_illegal_for_another_reason_the_subject_holds_its_tile():
    """An attacker whose hit is older than the engagement hold, and that neither party hunts, may not be struck (FRIENDLY_FIRE_ILLEGAL). The merchant, on a
    walk it had stored away from the wolf, stays on its tile through the kernel: the step guard refuses the step into the lethal free swing, and it loses health only
    to the wolf's own blows. This pins today's behaviour; TCK-20261122-AN-ATTACKED-SUBJECT-CHOOSES-TO-FIGHT-BACK-WHEN-FLIGHT-FAILS-OR-IT-CAN-WIN changes it."""
    from src.core.enums import ReasonCode
    from src.engine.hostility import Relation, relation
    from src.engine.legality import LegalityServiceV2

    state, m = _scene(hp=15, damage=17, hostile=45)
    m = replace(m, combat=replace(m.combat, last_hit_tick=state.tick - engagement_hold_ticks() - 1), task=TaskComponent(work_kind="ENTITY_ACT", payload={}),
                navigation=replace(m.navigation, target=(30.0, 36.0), movement_mode=MovementMode.PURSUE))
    object.__setattr__(state, "entities", {**state.entities, MERCHANT: m})
    wolf = state.entities[45]
    assert LegalityServiceV2.verify_attack_legality(m, wolf, state)[1] is ReasonCode.FRIENDLY_FIRE_ILLEGAL
    assert relation(m, wolf, state=clock(False, state.tick)) is not Relation.PREDATION and relation(wolf, m, state=clock(False, state.tick)) is not Relation.PREDATION  # the wolf is fed

    kernel = Kernel(profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=state, rng=DeterministicRNG(DEFAULT_SEED),
                    flags={**DEFAULT_FLAGS, "no_replay": True, "audit_mode": True}, executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    hp = m.combat.hp
    try:
        for _ in range(12):
            kernel.tick_once()
            me = kernel._state.entities[MERCHANT]
            assert me.combat.alive and me.navigation.position == HERE, kernel._state.tick
            if me.combat.hp < hp:
                assert me.combat.last_hit_attackers == (45,) and me.combat.last_hit_tick >= kernel._state.tick - 1, kernel._state.tick
            hp = me.combat.hp
    finally:
        kernel.shutdown()


def test_9b_a_hit_merchant_strikes_back_at_the_wild_attacker_that_just_hit_it():
    """CONFLICT-03: the wolf hit the merchant this tick, so the pair is permitted both ways (a recent hit). At full readiness and adjacent, the merchant answers with an ATTACK naming the
    wolf (ATTACK when legal). Before the symmetric-permission fix it held its tile instead, refused FRIENDLY_FIRE_ILLEGAL."""
    from src.core.enums import ReasonCode
    from src.engine.legality import LegalityServiceV2

    state, m = _scene(hp=15, damage=17, hostile=45)
    record = FightRecord((FightOpponent(45, m.identity.evolution_level, None, taken=17),), started_tick=state.tick, last_blow_tick=state.tick, own_level=m.identity.evolution_level, own_band=None)
    m = replace(m, combat=replace(m.combat, fight_record=record))
    object.__setattr__(state, "entities", {**state.entities, MERCHANT: m})
    assert LegalityServiceV2.verify_attack_legality(m, state.entities[45], state)[1] is ReasonCode.LEGAL
    up = _decide(state, m)
    assert _payload(up).get("action") == "ATTACK" and _payload(up).get("target_id") == 45


def test_a_two_attacker_free_swing_credits_the_first_attacker_with_the_total():
    """Designer ruling (a): the felt blow after a multi-attacker free swing is the swing's total, credited to attackers[0]."""
    from src.engine.combat import CombatResolutionSystem
    from src.core.updates import EntityUpdate

    state, m = _scene(hp=35, damage=None, attacker=None)
    a1, a2 = state.entities[HUNTER], replace(state.entities[HUNTER], id=25)
    object.__setattr__(state, "entities", {**state.entities, 25: a2})
    up = CombatResolutionSystem.resolve_multi_attack([a1, a2], m, state, is_opportunity_attack=True)
    hit = ApplyPath._apply_entity_update(m, EntityUpdate(entity_id=m.id, combat=up))
    assert hit.combat.last_attacker_id == HUNTER and hit.combat.last_hit_damage == up.damage_taken > 0
    # then, with only attackers[0] engaged and hp 15 against that total, there is no flight
    total = hit.combat.last_hit_damage
    state2, m2 = _scene(hp=min(15, total), damage=total, equal=True)
    assert not _flees(_decide(state2, m2))


def test_a_body_that_judges_itself_the_stronger_strikes_rather_than_flees_a_blow_that_would_not_zero_it():
    state, m = _scene(hp=18, damage=17)
    up = _decide(state, m)
    assert _payload(up).get("action") == "ATTACK" and _payload(up)["target_id"] == HUNTER


def test_the_guard_reads_state_and_writes_nothing():
    state, m = _scene(hp=15, damage=17)
    before = (m.combat, m.navigation, m.task)
    _decide(state, m)
    assert (state.entities[MERCHANT].combat, state.entities[MERCHANT].navigation, state.entities[MERCHANT].task) == before


def test_a_held_subject_has_no_mutual_swap_step_and_a_swap_never_provokes_a_free_swing():
    """Item 5: the held subject stays in RETREAT mode on its own tile. It has no desired next step (so no mutual-intent swap), and a contract swap is built
    from position/step-time updates only: it never reaches the opportunity-attack trigger in `MovementSystem.resolve_move`."""
    from src.core.updates import StateUpdate
    from src.engine.pipeline_phases.movement import MovementPhase

    state, m = _scene(hp=15, damage=17, hostile=45)
    held = _decide(state, m)
    assert MovementPhase._desired_next_step_for_swap(state, StateUpdate(entity_updates={m.id: held}), m) is None
    other = state.entities[45]
    mine, theirs = MovementPhase._swap_updates(state, m, other, held, EntityUpdate(entity_id=other.id))
    assert mine.combat is None and theirs.combat is None
