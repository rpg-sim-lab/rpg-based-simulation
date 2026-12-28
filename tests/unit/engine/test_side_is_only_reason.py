"""The one reason, the one strength and the one motive behind standing for one's side (chapter 04, "Defending one's own side")."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals.scorers import CombatEngageScorer
from src.content.danger_settings import danger_settings
from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.core.fight import FightOpponent, FightRecord
from src.core.held_intent import HeldAction
from src.core.state import EntityState, LifeStage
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
from src.engine.danger_reports import answer_weight, reported_dangers
from src.engine.decision.danger_reading import read_danger
from src.engine.decision.decide import decide
from src.engine.decision.motive import engage_motive, engage_motive_against, fight_wish
from src.engine.hostility import side_is_only_reason
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

HOLDER, VICTIM, ATTACKER, ENEMY = 1, 2, 3, 4
TOWN, PACK = "town_council", "wild_beast_pack"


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


def test_no_report_is_no_reason():
    holder = _holder()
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


def test_prey_is_more_than_a_side_attacker(monkeypatch):
    monkeypatch.setattr(hostility, "_appraised", lambda *a, **k: hostility.Relation.PREDATION)
    assert not _only_reason(_holder(), _wolf())


def test_a_faction_enemy_is_more_than_a_side_attacker(monkeypatch):
    """Both bodies of a faction verdict are people, and only a wild pair has the reason, so the verdict is staged."""
    monkeypatch.setattr(hostility, "faction_hostile", lambda *a, **k: True)
    assert not _only_reason(_holder(), _wolf())


def _weight(archetype: str) -> float:
    return get_catalog().get_entity_archetype(archetype).defend_weight


def test_the_answer_weight_is_the_help_value_times_the_stage_factor_and_zero_without_an_archetype():
    adult = _holder()
    child = replace(adult, identity=replace(adult.identity, life_stage=LifeStage.CHILD))
    bare = replace(adult, identity=replace(adult.identity, properties={"faction_id": TOWN}))
    factors = danger_settings().life_stage_answer_factor
    assert answer_weight(adult) == _weight("village_worker") * factors[LifeStage.ADULT]
    assert answer_weight(child) == _weight("village_worker") * factors[LifeStage.CHILD]
    assert answer_weight(bare) == 0.0


def test_the_report_factor_reads_the_one_strength():
    holder = _holder("frontier_guard")
    state = _state(holder, _wolf())
    (answer,) = reported_dangers(holder, state)
    assert 0 < answer.factor <= answer_weight(holder)


@pytest.mark.parametrize("stage", list(LifeStage), ids=lambda s: s.name)
def test_the_motive_against_a_side_attacker_is_scaled_and_counts_the_stage_once(stage):
    holder = _holder()
    holder = replace(holder, identity=replace(holder.identity, life_stage=stage))
    wolf = _wolf()
    assert engage_motive_against(holder, wolf, _state(holder, wolf)) == pytest.approx(fight_wish(holder) * answer_weight(holder))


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
    wolf = _wolf(23.0)
    state = _state(holder, wolf)
    decision = decide(holder, state, read_danger(holder, state))
    (strike,) = [s for s in decision.choice.scored if s.proposal.action is HeldAction.STRIKE]
    return dict(strike.proposal.terms)


def test_the_bid_scales_the_motive_and_not_the_grudge():
    holder = _with_project(_holder(), GoalKind.COMBAT_ENGAGE)
    holder = replace(holder, social=replace(holder.social, grudge_history={ATTACKER: 0.5}))
    scaled = _strike_terms(holder)
    full = _strike_terms(replace(holder, identity=replace(holder.identity, properties={"faction_id": TOWN, "archetype_id": "frontier_guard"})))
    assert scaled["motive"] == pytest.approx(full["motive"] * _weight("village_worker") / _weight("frontier_guard"))
    assert scaled["grudge"] == full["grudge"]


def test_a_hunts_bid_is_not_scaled():
    holder = _with_project(_holder(), GoalKind.HUNGER)
    guard = replace(holder, identity=replace(holder.identity, properties={"faction_id": TOWN, "archetype_id": "frontier_guard"}))
    assert _strike_terms(holder)["motive"] == _strike_terms(guard)["motive"]
