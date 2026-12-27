"""Which of two attackers is struck (TCK-20260831-CAPABILITY-DRIVEN-TARGETING, COMB-316, as the scored brain keeps it).

The defence strike answers engaged and closing foes only, so both candidates here have struck the attacker and both are in its reach. Among them it takes the one
with the larger strike weight: the chance to win, read from the one power judgement (own band minus perceived band), so the foe judged weaker. In the same band the
tie goes to the lower visible hp, then to the nearer. Every test asserts on the chosen ``target_id`` of ``evaluate_entity_intent``.
"""

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.core.state import AuthoritativeState
from src.cognition.common_knowledge import danger_fact_key
from src.core.self_model import KnowledgeFact
from src.engine.tactical import TacticalDecisionSystem
from src.engine.decision.danger_reading import read_danger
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


def _struck(attacker, *by, tick=1):
    """``attacker`` with a blow from each of ``by`` felt on tick ``tick``, far too small to matter to its hp."""
    combat = replace(attacker.combat, last_attacker_id=by[0], last_hit_tick=tick, last_hit_damage=len(by), last_hit_attackers=tuple(by), last_hit_damages=tuple(1 for _ in by))
    return replace(attacker, combat=combat)


def _target(*bodies, world_time=DAY_WORLD_TIME):
    attacker = bodies[0]
    state = AuthoritativeState(tick=1, seed=42, world_time=world_time, entities={b.id: b for b in bodies})
    return TacticalDecisionSystem.evaluate_entity_intent(state, attacker).task.payload_set["target_id"]


def _gaps(attacker, *others):
    state = AuthoritativeState(tick=1, seed=42, world_time=DAY_WORLD_TIME, entities={b.id: b for b in (attacker, *others)})
    judged = [judge_power(attacker, other, state) for other in others]
    return [j.own_band - j.perceived_band for j in judged]


def _folk_belief(species_id, level):
    return KnowledgeFact(subject=species_id, fact_type="danger_rating", details={"danger_level": level},
                         certainty=0.3, source_id="common_knowledge")


def _attacker(atk=10, def_stat=5, attack_range=10, pos=(0.0, 0.0), believes=True, goblin="low", dragon="extreme"):
    """The acting entity; with `believes` it holds declared folk beliefs (KNOW-04) that goblins are weak and dragons terrifying."""
    entity = _entity(
        1, Faction.HERO_GUILD, kind="hero", pos=pos, attack_range=attack_range,
        atk=atk, def_stat=def_stat,
    )
    if not believes:
        return entity
    facts = {danger_fact_key("goblin"): _folk_belief("goblin", goblin), danger_fact_key("dragon"): _folk_belief("dragon", dragon)}
    knowledge = replace(entity.self_model.knowledge, facts=facts)
    return replace(entity, self_model=replace(entity.self_model, knowledge=knowledge))


# The attacker believes goblins are weak ("low") and dragons terrifying ("extreme") from declared common knowledge
# (KNOW-04, facts keyed by the hostile's species); hand-built hostiles are given a species_id equal to their kind, since only a species is recognised (never the hidden population role).
# The goblin stands farther than the dragon, so that with no difference in band the nearer (or the more hurt) dragon is taken: a goblin picked is picked by its band.
def _goblin(attack_range=1, pos=(3.0, 0.0), hp=100, moving=False):
    """`moving`: the goblin took a step on the tick before the states below (tick 1), so it is heard (PERC-02a: a still small body five tiles off is not perceived)."""
    goblin = _entity(10, Faction.MONSTER_HORDE, kind="goblin", pos=pos, hp=hp, attack_range=attack_range)
    return replace(goblin, navigation=replace(goblin.navigation, last_moved_tick=0)) if moving else goblin


def _dragon(attack_range=1, pos=(2.0, 0.0), hp=100):  # not adjacent: CONFLICT-04 makes an adjacent hostile outrank the capability term
    return _entity(20, Faction.MONSTER_HORDE, kind="dragon", pos=pos, hp=hp, attack_range=attack_range)


# ── Test 1: differentiated enemy kinds change the pick (AC1) ──────────

def test_target_score_reflects_capability_estimate_for_differentiated_enemy_kinds():
    goblin, dragon = _goblin(), _dragon()
    assert _target(_struck(_attacker(), 10, 20), goblin, dragon) == goblin.id
    assert _target(_struck(_attacker(goblin="extreme", dragon="low"), 10, 20), goblin, dragon) == dragon.id


def test_a_still_small_candidate_five_tiles_away_is_not_perceived_at_night_so_the_nearer_dragon_is_picked():
    """The night half of the calibration: at night a baseline observer does not see a still small body five tiles away (vision two levels lower); by day it does."""
    assert is_night(NIGHT_WORLD_TIME)
    attacker, goblin, dragon = _struck(_attacker(), 20), _goblin(pos=(5.0, 0.0)), _dragon()
    entities = {1: attacker, 10: goblin, 20: dragon}

    def seen(world_time):
        state = AuthoritativeState(tick=1, seed=42, world_time=world_time, entities=entities)
        return {body.id for body in read_danger(attacker, state).perceived}

    assert seen(DAY_WORLD_TIME) == {10, 20} and seen(NIGHT_WORLD_TIME) == {20}
    assert _target(attacker, goblin, dragon, world_time=NIGHT_WORLD_TIME) == dragon.id


def test_a_hostile_with_no_species_is_unrecognised_even_if_its_kind_matches_a_belief():
    goblin, dragon = _goblin(), _dragon()
    unrecognised = replace(goblin, identity=replace(goblin.identity, properties={}))
    # With no species no belief attaches to it, so it reads as a middling foe: weaker than a terrifying dragon, stronger than a dragon believed weak.
    assert _target(_struck(_attacker(), 10, 20), unrecognised, dragon) == unrecognised.id
    assert _target(_struck(_attacker(dragon="low"), 10, 20), unrecognised, dragon) == dragon.id


def test_target_choice_falls_back_to_hp_and_distance_when_the_attacker_holds_no_belief():
    attacker, goblin, dragon = _struck(_attacker(believes=False), 10, 20), _goblin(), _dragon()
    assert _gaps(attacker, goblin, dragon)[0] == _gaps(attacker, goblin, dragon)[1], "setup: the two must read as the same band"
    assert _target(attacker, goblin, dragon) == dragon.id  # same band and hp: the nearer
    assert _target(attacker, _goblin(hp=60), dragon) == goblin.id  # same band: the lower hp before the nearer


# ── Test 2: uniform hostile kind: hp, then distance (regression guard) ──

def _monster(eid, pos, hp):
    return _entity(eid, Faction.MONSTER_HORDE, kind="monster", pos=pos, hp=hp, attack_range=1)


@pytest.mark.parametrize(
    "near_at, near_hp, far_hp, picked",
    [(2.0, 60, 100, 10), (2.0, 100, 60, 20), (2.0, 100, 100, 10), (1.0, 100, 60, 10)],
    ids=["near_more_hurt", "far_more_hurt", "equal_hp", "adjacent_over_more_hurt"],
)
def test_target_score_unaffected_when_all_hostiles_share_the_same_kind(near_at, near_hp, far_hp, picked):
    """Hp then distance, between two bodies neither of which is adjacent; an adjacent one outranks a more hurt one farther off (CONFLICT-04)."""
    assert _target(_struck(_attacker(), 10, 20), _monster(10, (near_at, 0.0), near_hp), _monster(20, (3.0, 0.0), far_hp)) == picked


# ── Test 3: the choice follows the gap between the bands, not the attacker's own band ──

def test_target_choice_follows_the_band_gap():
    """The same goblin, believed weak, and dragon, believed middling. An attacker one band over the goblin only is surer against the goblin; one over both is as
    sure against either, and the nearer dragon is taken."""
    goblin, dragon = _goblin(), _dragon()
    middling = _struck(_attacker(atk=10, def_stat=5, dragon="medium"), 10, 20)
    mighty = _struck(_attacker(atk=100, def_stat=50, dragon="medium"), 10, 20)
    low_gaps, high_gaps = _gaps(middling, goblin, dragon), _gaps(mighty, goblin, dragon)
    assert low_gaps[0] > 0 >= low_gaps[1] and min(high_gaps) > 0, (low_gaps, high_gaps)

    assert _target(middling, goblin, dragon) == goblin.id
    assert _target(mighty, goblin, dragon) == dragon.id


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
    # A melee attacker (range 1): the goblin it would rather strike is out of its reach, the dragon is adjacent.
    attacker = _struck(_attacker(attack_range=1), 10, 20)
    goblin, dragon = _goblin(), _dragon(pos=(1.0, 0.0))
    assert _target(attacker, goblin, dragon) == dragon.id


# ── Test 6: reads only entity-owned fields and the hostile's kind ─────────────

def test_target_score_reads_only_entity_owned_and_hostile_kind_data():
    attacker = _struck(_attacker(), 10, 20)
    goblin, dragon = _goblin(), _dragon()
    # What the attacker believes about the species decides, not the hostile's own stats: a dragon that hits for 999 changes nothing.
    stronger = replace(dragon, combat=replace(dragon.combat, atk=999, def_stat=999))
    assert _target(attacker, goblin, dragon) == _target(attacker, goblin, stronger) == goblin.id


# ── Test 7: deterministic ──────────────────────────────────────────────────────

def test_target_score_capability_signal_is_deterministic():
    attacker = _struck(_attacker(), 10, 20)
    state = AuthoritativeState(tick=1, seed=42, world_time=DAY_WORLD_TIME, entities={1: attacker, 10: _goblin(), 20: _dragon()})

    update_1 = TacticalDecisionSystem.evaluate_entity_intent(state, attacker)
    update_2 = TacticalDecisionSystem.evaluate_entity_intent(state, attacker)

    assert update_1.task.payload_set["target_id"] == update_2.task.payload_set["target_id"]
    assert update_1.task.payload_set == update_2.task.payload_set
