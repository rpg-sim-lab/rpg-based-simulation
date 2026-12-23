"""Tests for capability-driven target-selection scoring in
TacticalDecisionSystem.target_score() (TCK-20260831-CAPABILITY-DRIVEN-TARGETING).

target_score() (src/engine/tactical.py) judges each candidate hostile once with the one power
judgement (judge_power) and folds the band edge (own band minus perceived band) into the sort
tuple as -band_edge, placed ahead of the visible hp fraction and distance but behind group
focus-fire bias and target-selection hysteresis -- so a hostile the acting entity can beat by
more bands is prioritized even over a weaker/closer hostile.

The judgement is a read-only call -- it does not go through SelfModelUpdatePhase, and
entity.self_model.capabilities.estimates remains empty in production either way.

target_score() is a private closure inside evaluate_entity_intent() with no
external readers besides the sort call itself, so every test below asserts on
the observable outcome of evaluate_entity_intent() (the chosen target_id),
never on a hardcoded tuple index.
"""

from dataclasses import replace

from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.core.state import AuthoritativeState
from src.cognition.common_knowledge import danger_fact_key
from src.core.self_model import KnowledgeFact
from src.engine.tactical import TacticalDecisionSystem
from src.engine.power_judgement import judge_power
from src.core.calendar import is_night
from tests.helpers.clock import DAY_WORLD_TIME

NIGHT_WORLD_TIME = 0  # tick 0 of the day: night (0-599)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _entity(
    eid,
    faction,
    kind="hero",
    hp=100,
    max_hp=100,
    pos=(0.0, 0.0),
    attack_range=10,
    atk=10,
    def_stat=5,
    readiness=100.0,
):
    role = EntityRole.HERO if faction == Faction.HERO_GUILD else EntityRole.MONSTER
    return (
        V2EntityBuilder(eid)
        .kind(kind)
        .location(*pos)
        .identity(role=role, faction=faction, properties={"species_id": kind})
        .combat(
            hp=hp,
            max_hp=max_hp,
            atk=atk,
            def_stat=def_stat,
            attack_range=attack_range,
            readiness=readiness,
            alive=hp > 0,
        )
        .lifecycle(active=True)
        .build()
    )


def _folk_belief(species_id, level):
    return KnowledgeFact(subject=species_id, fact_type="danger_rating", details={"danger_level": level},
                         certainty=0.3, source_id="common_knowledge")


def _attacker(atk=10, def_stat=5, attack_range=10, pos=(0.0, 0.0), believes=True):
    """The acting entity; with `believes` it holds declared folk beliefs (KNOW-04) that goblins are weak and dragons terrifying."""
    entity = _entity(
        1, Faction.HERO_GUILD, kind="hero", pos=pos, attack_range=attack_range,
        atk=atk, def_stat=def_stat,
    )
    if not believes:
        return entity
    facts = {danger_fact_key("goblin"): _folk_belief("goblin", "low"), danger_fact_key("dragon"): _folk_belief("dragon", "extreme")}
    knowledge = replace(entity.self_model.knowledge, facts=facts)
    return replace(entity, self_model=replace(entity.self_model, knowledge=knowledge))


# The attacker believes goblins are weak ("low") and dragons terrifying ("extreme") from declared common knowledge
# (KNOW-04, facts keyed by the hostile's species); hand-built hostiles are given a species_id equal to their kind, since only a species is recognised (never the hidden population role).
# The goblin is placed with worse HP/distance than the dragon so that, absent the
# capability signal, HP/distance alone would prefer the dragon -- proving any
# goblin-preferring outcome below is driven by the capability term, which sorts
# ahead of h.combat.hp and distance in the tuple.
def _goblin(attack_range=1, pos=(5.0, 0.0), hp=100, moving=False):
    """`moving`: the goblin took a step on the tick before the states below (tick 1), so it is heard (PERC-02a: a still small body five tiles off is not perceived)."""
    goblin = _entity(10, Faction.MONSTER_HORDE, kind="goblin", pos=pos, hp=hp, attack_range=attack_range)
    return replace(goblin, navigation=replace(goblin.navigation, last_moved_tick=0)) if moving else goblin


def _dragon(attack_range=1, pos=(2.0, 0.0), hp=10):  # not adjacent: CONFLICT-04 makes an adjacent hostile outrank the capability term
    return _entity(20, Faction.MONSTER_HORDE, kind="dragon", pos=pos, hp=hp, attack_range=attack_range)


# ── Test 1: differentiated enemy kinds change the sort outcome (AC1) ──────────

def test_target_score_reflects_capability_estimate_for_differentiated_enemy_kinds():
    attacker = _attacker(atk=10, def_stat=5)
    goblin = _goblin()
    dragon = _dragon()

    state = AuthoritativeState(tick=1, seed=42, world_time=DAY_WORLD_TIME, entities={1: attacker, 10: goblin, 20: dragon})
    update = TacticalDecisionSystem.evaluate_entity_intent(state, attacker)

    # PERC 3a calibration (divergence 2.229, TCK-20261128-AN-ORDINARY-OBSERVER-CANNOT-SEE-A-STILL-SMALL-BODY-OR-A-MEDIUM-ONE-AT-NIGHT): by day the gate now reaches a still small body five tiles
    # away (visibility, confidence 0.27), so the goblin is in the ranked set again. The dragon is nearer and has lower HP, which alone would win it (the no-belief test below picks the
    # dragon); the attacker's capability estimate of the goblin overrides that and picks the goblin: the capability-term purpose of this test (AC1) is restored.
    assert update.task.payload_set["target_id"] == goblin.id


def test_a_still_small_candidate_five_tiles_away_is_not_perceived_at_night_so_the_nearer_dragon_is_picked():
    """The night half of the calibration: at night a baseline observer does not see a still small body five tiles away (vision two levels lower), so the goblin is not in the ranked set and the capability term never sees it."""
    assert is_night(NIGHT_WORLD_TIME)
    attacker = _attacker(atk=10, def_stat=5)
    state = AuthoritativeState(tick=1, seed=42, world_time=NIGHT_WORLD_TIME, entities={1: attacker, 10: _goblin(), 20: _dragon()})
    update = TacticalDecisionSystem.evaluate_entity_intent(state, attacker)
    assert update.task.payload_set["target_id"] == 20, "a still small candidate five tiles away is unseen at night, so only the dragon is ranked"


def test_a_hostile_with_no_species_is_unrecognised_even_if_its_kind_matches_a_belief():
    attacker = _attacker(atk=10, def_stat=5)
    goblin = _goblin(moving=True)
    unrecognised = replace(goblin, identity=replace(goblin.identity, properties={}))
    dragon = _dragon()
    state = AuthoritativeState(tick=1, seed=42, world_time=DAY_WORLD_TIME, entities={1: attacker, 10: unrecognised, 20: dragon})
    update = TacticalDecisionSystem.evaluate_entity_intent(state, attacker)
    # The goblin's kind still reads "goblin" but it has no species, so no prior attaches and the estimate is neutral for it.
    # The believed-terrifying dragon is estimated lower than neutral, so the unrecognised goblin is now preferred only by that.
    assert update.task.payload_set["target_id"] == unrecognised.id


def test_target_choice_falls_back_to_hp_and_distance_when_the_attacker_holds_no_belief():
    attacker = _attacker(atk=10, def_stat=5, believes=False)
    goblin, dragon = _goblin(), _dragon()
    state = AuthoritativeState(tick=1, seed=42, world_time=DAY_WORLD_TIME, entities={1: attacker, 10: goblin, 20: dragon})
    update = TacticalDecisionSystem.evaluate_entity_intent(state, attacker)
    # Uninformed = a neutral, identical estimate for every kind: the dragon (lower HP, closer) is chosen as before the beliefs.
    assert update.task.payload_set["target_id"] == dragon.id


# ── Test 2: uniform hostile kind leaves ordering unchanged (regression guard) ──

def test_target_score_unaffected_when_all_hostiles_share_the_same_kind():
    attacker = _attacker(atk=10, def_stat=5)
    weak_close = _entity(10, Faction.MONSTER_HORDE, kind="monster", pos=(1.0, 0.0), hp=10, attack_range=1)
    strong_far = _entity(20, Faction.MONSTER_HORDE, kind="monster", pos=(5.0, 0.0), hp=100, attack_range=1)

    state = AuthoritativeState(tick=1, seed=42, world_time=1, entities={1: attacker, 10: weak_close, 20: strong_far})
    update = TacticalDecisionSystem.evaluate_entity_intent(state, attacker)

    # Same kind -> identical capability contribution for both candidates -> the
    # pre-existing HP ordering decides, exactly as before this ticket.
    assert update.task.payload_set["target_id"] == weak_close.id


# ── Test 3: the choice does not depend on the attacker's own stats (plan R5) ──

def test_target_choice_does_not_depend_on_the_attackers_own_band():
    # Plan R5: the order is own_band - perceived_band, and the own band is the same for every hostile one actor ranks,
    # so it cancels: two attackers in different own bands, facing the same goblin and dragon, choose the same target
    # (the band-weaker goblin). Was a dragon/goblin flip on the attacker's own stats before R5 (q203).
    goblin = _goblin(moving=True)
    dragon = _dragon()

    weak_attacker = _attacker(atk=0, def_stat=0)
    strong_attacker = _attacker(atk=100, def_stat=50)
    state_weak = AuthoritativeState(
        tick=1, seed=42, world_time=DAY_WORLD_TIME, entities={1: weak_attacker, 10: goblin, 20: dragon}
    )
    state_strong = AuthoritativeState(
        tick=1, seed=42, world_time=DAY_WORLD_TIME, entities={1: strong_attacker, 10: goblin, 20: dragon}
    )

    # The two attackers really sit in different own bands, so the equal choice below is the cancellation, not a shared band.
    assert judge_power(weak_attacker, goblin, state_weak).own_band != judge_power(strong_attacker, goblin, state_strong).own_band

    update_weak = TacticalDecisionSystem.evaluate_entity_intent(state_weak, weak_attacker)
    update_strong = TacticalDecisionSystem.evaluate_entity_intent(state_strong, strong_attacker)

    assert update_weak.task.payload_set["target_id"] == goblin.id
    assert update_strong.task.payload_set["target_id"] == goblin.id


# ── Test 4: no write-back to entity.self_model (AC3 / durable-state rule) ─────

def test_target_score_does_not_mutate_entity_self_model():
    attacker = _attacker(atk=10, def_stat=5)
    goblin = _goblin()
    dragon = _dragon()
    self_model_before = attacker.self_model

    state = AuthoritativeState(tick=1, seed=42, world_time=1, entities={1: attacker, 10: goblin, 20: dragon})
    TacticalDecisionSystem.evaluate_entity_intent(state, attacker)

    assert attacker.self_model is self_model_before
    assert attacker.self_model.capabilities.estimates == {}


# ── Test 5: COMB-254 legality filter still runs after the re-scored sort (AC4) ─

def test_comb254_legality_filter_still_runs_after_capability_scored_sort():
    # Melee-range attacker (range 1): the capability-preferred goblin is placed
    # out of range (illegal), while the less-preferred dragon is adjacent
    # (legal). If the legality filter were bypassed by the new sort key, the
    # (illegal, out-of-range) goblin would be attacked; the filter must still
    # force the legal dragon.
    attacker = _attacker(atk=10, def_stat=5, attack_range=1)
    goblin = _goblin(attack_range=1, pos=(5.0, 0.0))
    dragon = _dragon(attack_range=1, pos=(1.0, 0.0))

    state = AuthoritativeState(tick=1, seed=42, world_time=1, entities={1: attacker, 10: goblin, 20: dragon})
    update = TacticalDecisionSystem.evaluate_entity_intent(state, attacker)

    assert update.task.payload_set["target_id"] == dragon.id


# ── Test 6: reads only entity-owned fields and the hostile's kind ─────────────

def test_target_score_reads_only_entity_owned_and_hostile_kind_data():
    attacker = _attacker(atk=10, def_stat=5)
    goblin = _goblin()
    dragon = _dragon()
    state = AuthoritativeState(tick=1, seed=42, world_time=DAY_WORLD_TIME, entities={1: attacker, 10: goblin, 20: dragon})
    baseline = TacticalDecisionSystem.evaluate_entity_intent(state, attacker)

    # The hostile's own combat stats (other than kind/hp/position, which feed
    # separate, pre-existing tuple fields) are not read by the capability
    # formula at all -- changing the dragon's atk/def_stat must not change the
    # outcome.
    dragon_diff_stats = replace(
        dragon, combat=replace(dragon.combat, atk=999, def_stat=999)
    )
    state_diff = AuthoritativeState(
        tick=1, seed=42, world_time=DAY_WORLD_TIME, entities={1: attacker, 10: goblin, 20: dragon_diff_stats}
    )
    update_diff = TacticalDecisionSystem.evaluate_entity_intent(state_diff, attacker)

    assert update_diff.task.payload_set["target_id"] == baseline.task.payload_set["target_id"]


# ── Test 7: deterministic ──────────────────────────────────────────────────────

def test_target_score_capability_signal_is_deterministic():
    attacker = _attacker(atk=10, def_stat=5)
    goblin = _goblin()
    dragon = _dragon()
    state = AuthoritativeState(tick=1, seed=42, world_time=DAY_WORLD_TIME, entities={1: attacker, 10: goblin, 20: dragon})

    update_1 = TacticalDecisionSystem.evaluate_entity_intent(state, attacker)
    update_2 = TacticalDecisionSystem.evaluate_entity_intent(state, attacker)

    assert update_1.task.payload_set["target_id"] == update_2.task.payload_set["target_id"]
    assert update_1.task.payload_set == update_2.task.payload_set
