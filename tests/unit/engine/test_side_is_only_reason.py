"""The one reason, the one strength and the one motive behind standing for one's side (chapter 04, "Defending one's own side")."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals.scorers import CombatEngageScorer
from src.content.danger_settings import danger_settings
from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.core.fight import FightOpponent, FightRecord
from src.core.held_intent import HeldAction
from src.core.models.social import CreatureCard
from src.core.species import species_of
from src.core.state import EntityState, LifeStage, RegionState
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.engine import hostility
from src.engine.behavior_consumers import get_catalog
from src.engine.danger_reports import own_side_help_weight, reported_dangers
from src.engine.decision.danger_reading import read_danger
from src.engine.decision.decide import decide
from src.engine.decision.motive import engage_motive, engage_motive_against, fight_wish
from src.engine.engagement_hold import engagement_hold_ticks
from src.engine.hostility import Relation, relation, side_is_only_reason
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state, with_social
from tests.helpers.scenario import compile_world

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

HOLDER, VICTIM, ATTACKER, ENEMY = 1, 2, 3, 4
TOWN, PACK = "town_council", "wild_beast_pack"
OPEN_GROUND = RegionState(id="open_ground", name="Open ground", bounds=(0, -20, 60, 20))


def _body(body_id: int, x: float, kind: str, faction: str, archetype: str, **stats) -> EntityState:
    stats = {"hp": 100, "max_hp": 100, "atk": 20, "def_stat": 5, **stats}
    return make_entity(body_id, kind=kind, pos=(x, 0.0), readiness=100, attack_range=1,
                       properties={"faction_id": faction, "archetype_id": archetype}, **stats)


def _holder(archetype: str = "village_worker", **stats) -> EntityState:
    body = _body(HOLDER, 25.0, "human", TOWN, archetype, **{"hp": 300, "max_hp": 300, "atk": 60, "def_stat": 15, **stats})
    report = DangerReport(kind=DangerKind.ATTACK, affected_id=VICTIM, place=(20.0, 0.0), first_tick=1, last_tick=1, sense=DangerSense.SEEN, source_id=ATTACKER)
    return replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, dangers=(report,))))


def _wolf(x: float = 22.0) -> EntityState:
    return _body(ATTACKER, x, "wolf", PACK, "hungry_wolf", hp=45, max_hp=45, atk=12, def_stat=2)


VICTIM_BODY = _body(VICTIM, 20.0, "human", TOWN, "village_worker")


def _state(*bodies: EntityState):
    return make_state(entities=(VICTIM_BODY, *bodies), tick=1, seed=42, world_time=DAY_WORLD_TIME)


def _only_reason(holder: EntityState, other: EntityState) -> bool:
    return side_is_only_reason(holder, other, _state(holder, other))


@pytest.mark.parametrize("stats", [{"atk": 200}, {}, {"atk": 1, "def_stat": 0, "hp": 10, "max_hp": 10}], ids=["stronger", "as_built", "weaker"])
def test_the_plain_case_is_the_only_reason_at_any_strength(stats):
    assert _only_reason(_holder(**stats), _wolf())


def test_no_report_is_no_reason_and_asks_nothing_further(monkeypatch):
    holder = _holder()
    monkeypatch.setattr(hostility, "appraise", lambda *a, **k: pytest.fail("a body with no report asks nothing further"))
    assert not _only_reason(replace(holder, cognition=replace(holder.cognition, memory=replace(holder.cognition.memory, dangers=()))), _wolf())


def test_an_attacker_it_does_not_perceive_is_no_reason():
    assert not _only_reason(_holder(), _wolf(x=500.0))


def test_one_that_hit_the_holder_in_the_open_fight_is_more_than_a_side_attacker():
    holder = _holder()
    record = FightRecord((FightOpponent(ATTACKER, 1, None, taken=3),), started_tick=0, last_blow_tick=0, own_level=1, own_band=None)
    assert not _only_reason(replace(holder, combat=replace(holder.combat, fight_record=record)), _wolf())


def test_one_that_hit_the_holder_within_the_hold_is_more_than_a_side_attacker():
    holder = _holder()
    hit = replace(holder.combat, last_hit_attackers=(ATTACKER,), last_hit_damages=(1,), last_hit_tick=1)
    assert not _only_reason(replace(holder, combat=hit), _wolf())


def test_prey_is_more_than_a_side_attacker():
    """The compiled wolf and plant-eater: hungry, the wolf appraises the attacker of its pack as prey; sated, the side reason is the only one."""
    compiled = compile_world("frontier_living_world", 42)
    wolf = next(e for e in compiled.entities.values() if species_of(e) == "wolf")
    eater = next(e for e in compiled.entities.values() if species_of(e) == "small_plant_eater")
    x, y = wolf.navigation.position
    eater = replace(eater, navigation=replace(eater.navigation, position=(x + 2.0, y)))
    packmate = replace(wolf, id=max(compiled.entities) + 1)
    report = DangerReport(kind=DangerKind.ATTACK, affected_id=packmate.id, place=(x, y), first_tick=1, last_tick=1, sense=DangerSense.SEEN, source_id=eater.id)
    wolf = replace(wolf, cognition=replace(wolf.cognition, memory=replace(wolf.cognition.memory, dangers=(report,))))

    for hunger, only_reason in ((99.0, False), (0.0, True)):
        hunter = replace(wolf, biological=replace(wolf.biological, hunger=hunger))
        state = make_state(entities=(hunter, packmate, eater), tick=1, seed=42, world_time=DAY_WORLD_TIME)
        assert (relation(hunter, eater, state=state) is Relation.PREDATION) is not only_reason
        assert side_is_only_reason(hunter, eater, state) is only_reason


def test_a_faction_enemy_is_fought_at_the_full_motive():
    holder = _holder()
    goblin = _enemy(22.0)
    goblin_report = replace(holder.cognition.memory.dangers[0], source_id=ENEMY)
    holder = replace(holder, cognition=replace(holder.cognition, memory=replace(holder.cognition.memory, dangers=(goblin_report,))))
    state = _state(holder, goblin)
    assert relation(holder, goblin, state=state) is Relation.FACTION_HOSTILE
    assert not side_is_only_reason(holder, goblin, state)
    assert engage_motive_against(holder, goblin, state) == engage_motive(holder)


def _weight(archetype: str) -> float:
    return get_catalog().get_entity_archetype(archetype).defend_weight


def test_the_own_side_help_weight_is_the_help_value_times_the_stage_factor_and_zero_without_an_archetype():
    adult = _holder()
    child = replace(adult, identity=replace(adult.identity, life_stage=LifeStage.CHILD))
    bare = replace(adult, identity=replace(adult.identity, properties={"faction_id": TOWN}))
    factors = danger_settings().life_stage_answer_factor
    assert own_side_help_weight(adult) == _weight("village_worker") * factors[LifeStage.ADULT]
    assert own_side_help_weight(child) == _weight("village_worker") * factors[LifeStage.CHILD]
    assert own_side_help_weight(bare) == 0.0


def test_the_report_factor_reads_the_one_strength():
    holder = _holder("frontier_guard")
    state = _state(holder, _wolf())
    settings = danger_settings()
    closeness = 1.0 - (1.0 - settings.defend_far_factor) * (5 / settings.alarm_hear_radius_tiles)  # the place is 5 tiles off
    (answer,) = reported_dangers(holder, state)
    assert answer.factor == own_side_help_weight(holder) * closeness * settings.same_faction_factor


def _aged(holder: EntityState, stage: LifeStage) -> EntityState:
    return replace(holder, identity=replace(holder.identity, life_stage=stage))


@pytest.mark.parametrize("archetype, stage, share", [
    ("village_worker", LifeStage.ADULT, 0.1),
    ("village_worker", LifeStage.ELDER, 0.1),
    ("forest_ranger", LifeStage.ADULT, 0.8),
    ("forest_ranger", LifeStage.ELDER, 0.5),  # the halved engage motive, not raised to the 0.8 help value
    ("forest_ranger", LifeStage.CHILD, 0.0),
], ids=["adult_0.1", "elder_0.1", "adult_0.8", "elder_0.8", "child"])
def test_the_motive_against_a_side_attacker_is_only_turned_down(archetype, stage, share):
    holder = _aged(_holder(archetype), stage)
    wolf = _wolf()
    assert engage_motive_against(holder, wolf, _state(holder, wolf)) == pytest.approx(share * fight_wish(holder))


def test_a_running_engagement_falls_to_the_scaled_motive_when_the_hit_record_and_the_hold_end():
    holder, wolf = _with_project(_holder(), GoalKind.COMBAT_ENGAGE), _wolf()
    record = FightRecord((FightOpponent(ATTACKER, 1, None, taken=3),), started_tick=0, last_blow_tick=1, own_level=1, own_band=None)
    struck = replace(holder, combat=replace(holder.combat, fight_record=record, last_hit_attackers=(ATTACKER,), last_hit_damages=(1,), last_hit_tick=1))
    assert engage_motive_against(struck, wolf, _state(struck, wolf)) == engage_motive(struck)

    over = replace(struck, combat=replace(struck.combat, fight_record=None))
    later = make_state(entities=(VICTIM_BODY, over, wolf), tick=2 + engagement_hold_ticks(), seed=42, world_time=DAY_WORLD_TIME)
    assert engage_motive_against(over, wolf, later) == pytest.approx(fight_wish(over) * own_side_help_weight(over))


def test_the_motive_against_any_other_body_is_not_scaled():
    holder = _holder()
    goblin = _body(ENEMY, 27.0, "goblin", "goblin_warband", "goblin_scout")
    assert engage_motive_against(holder, goblin, _state(holder, goblin)) == engage_motive(holder)


def _picked(holder: EntityState, *others: EntityState):
    score = CombatEngageScorer().score(holder, _state(holder, *others))
    return score.target_entity_id, score.utility


def _set_help(monkeypatch, value: float) -> None:
    archetypes = get_catalog().entity_archetypes
    monkeypatch.setitem(archetypes, "village_worker", archetypes["village_worker"].model_copy(update={"defend_weight": value}))


def _enemy(x: float) -> EntityState:
    return _body(ENEMY, x, "goblin", "goblin_warband", "goblin_scout", hp=45, max_hp=45, atk=12, def_stat=2)


def test_the_goal_takes_the_enemy_over_a_nearer_body_whose_motive_is_scaled(monkeypatch):
    holder, near, far = _holder(), _wolf(23.0), _enemy(28.0)
    assert _picked(holder, near, far) == (ENEMY, engage_motive(holder))
    _set_help(monkeypatch, 1.0)
    assert _picked(holder, near, far) == (ATTACKER, engage_motive(holder))


def test_the_goal_offers_no_body_whose_motive_is_zero(monkeypatch):
    _set_help(monkeypatch, 0.0)
    score = CombatEngageScorer().score(_holder(), _state(_holder(), _wolf(23.0)))
    assert score.target_entity_id is None and score.utility == 0.0


@pytest.mark.parametrize("near, far", [(ATTACKER, ENEMY), (ENEMY, ATTACKER)], ids=["wolf_near", "goblin_near"])
def test_between_equal_motives_the_goal_takes_the_nearest(monkeypatch, near, far):
    _set_help(monkeypatch, 1.0)
    place = {near: 23.0, far: 28.0}
    assert _picked(_holder(), _wolf(place[ATTACKER]), _enemy(place[ENEMY])) == (near, engage_motive(_holder()))


def _with_project(holder: EntityState, kind: GoalKind) -> EntityState:
    objective = ObjectiveState(id="step", kind=ObjectiveKind.DEFEAT_ENEMY, target=str(ATTACKER), target_entity_id=ATTACKER, status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p", kind=kind, status=ProjectStatus.ACTIVE, score=33.0, objectives=[objective], active_objective_id="step")
    return replace(holder, strategic=replace(holder.strategic, projects={"p": project}, current_project_id="p", current_objective_id="step"))


def _strike_terms(holder: EntityState) -> dict:
    """The terms of the strike against a wolf whose last step closed in, on open ground to flee over: only such a target gives the bid a share of the danger and a grudge,
    and a body with no way out turns only on a threat already on it."""
    wolf = _wolf(23.0)
    wolf = replace(wolf, navigation=replace(wolf.navigation, last_position=(22.0, 0.0), last_moved_tick=1))
    state = replace(_state(holder, wolf), regions={OPEN_GROUND.id: OPEN_GROUND})
    decision = decide(holder, state, read_danger(holder, state))
    (strike,) = [s for s in decision.choice.scored if s.proposal.action is HeldAction.STRIKE]
    terms = dict(strike.proposal.terms)
    terms["danger_share"] = strike.proposal.bid - terms["motive"] - terms["grudge"]
    return terms


def test_the_bid_scales_the_motive_and_neither_the_danger_share_nor_the_grudge():
    holder = _with_project(_holder(), GoalKind.COMBAT_ENGAGE)
    holder = with_social(holder, cards=[CreatureCard(subject_id=ATTACKER, grudge=0.5)])
    scaled = _strike_terms(holder)
    full = _strike_terms(replace(holder, identity=replace(holder.identity, properties={"faction_id": TOWN, "archetype_id": "frontier_guard"})))
    assert scaled["motive"] == pytest.approx(full["motive"] * _weight("village_worker") / _weight("frontier_guard"))
    assert scaled["grudge"] == full["grudge"] and scaled["grudge"] > 0
    assert scaled["danger_share"] == pytest.approx(full["danger_share"]) and scaled["danger_share"] > 0


def test_a_hunts_bid_is_not_scaled():
    holder = _with_project(_holder(), GoalKind.HUNGER)
    guard = replace(holder, identity=replace(holder.identity, properties={"faction_id": TOWN, "archetype_id": "frontier_guard"}))
    assert _strike_terms(holder)["motive"] == _strike_terms(guard)["motive"]
