"""TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD: what a held quest is worth, the goal that walks to it, the one record it continues, and its deadline."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals.base import GoalScore
from src.ai.goals.live_record_route import pursued_record, route_live_record
from src.ai.goals.quest_scorer import QuestGoalScorer
from src.content.guild_affinity import guild_settings
from src.core.enums import Faction
from src.core.intent_result import IntentResult
from src.core.quests import QuestStatus
from src.core.state import BuildingState, RegionState
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectState,
    ProjectStatus,
    end_record,
    expire_suspended,
)
from src.core.treasury import treasury_key
from src.core.updates import EntityUpdate, StateUpdate, StrategicUpdate
from src.economy.coin_want import coin_wanted
from src.engine.apply import ApplyPath
from src.engine.pipeline_phases.quests import QuestRewardPhase
from src.engine.pipeline_phases.resources import ResourceTransactionPhase
from src.progression.leveling import LevelingService
from src.quests.generator import QuestGenerator, level_candidates
from src.quests.quest_value import QuestTerms, quest_bid
from src.systems.strategic_systems import intelligence
from src.systems.world_systems.generator import EntityGenerator
from src.town import quest_offer
from src.town.quest_offer import dares, quest_offer_bid
from tests.helpers.entities import make_entity, make_state

pytestmark = [pytest.mark.domain("quest"), pytest.mark.level("unit")]

HALL = 100
TAKEN = 7
RESERVE = 20.0


def _bid(level: int, *, gold: float = 30.0, purse: float = RESERVE, wealth: float = 0.0, danger: float = 0.0, tiles: float = 0.0) -> float:
    terms = QuestTerms(xp=33, xp_needed=LevelingService.get_xp_required(level), gold=gold, reserve=RESERVE,
                       coin_want=coin_wanted(purse, RESERVE, wealth), danger=danger, tiles=tiles)
    return quest_bid(terms, guild_settings())


@pytest.mark.parametrize("level, full_purse", [(1, 29.95), (3, 26.0), (6, 25.3), (9, 25.2)])
def test_a_full_purse_quest_is_worth_its_share_of_the_next_level(level, full_purse):
    assert _bid(level) == pytest.approx(full_purse, abs=0.05)


@pytest.mark.parametrize("wealth, bid", [(0.0, 32.5), (0.3, 34.75), (0.6, 37.0), (0.9, 39.25)])
@pytest.mark.parametrize("level", [1, 9])
def test_an_empty_purse_weighs_the_pay_by_the_wealth_drive(level, wealth, bid):
    assert _bid(level, purse=0.0, wealth=wealth) == pytest.approx(max(bid, _bid(level)))


def test_a_far_survey_still_clears_the_floor():
    assert _bid(8, tiles=40.0) == pytest.approx(22.6, abs=0.05)


@pytest.mark.parametrize("danger, bid", [(0.25, 22.2), (0.5, 19.2), (0.75, 16.2), (1.0, 13.2)])
def test_believed_danger_lowers_the_bid(danger, bid):
    assert _bid(9, danger=danger) == pytest.approx(bid, abs=0.05)


def test_a_body_with_its_coin_joins_before_it_takes_a_quest_and_a_poor_one_works_first():
    assert _bid(1, purse=0.0) > guild_settings().join_utility > _bid(1)


def _world(*, pos=(10.0, 10.0), extra=(), tick: int = 1):
    body = make_entity(1, kind="human", pos=pos, faction=Faction.TOWN_COUNCIL)
    hall = BuildingState(id=HALL, kind="town_hall", position=(10.0, 11.0), hp=500, max_hp=500, functional=True)
    region = RegionState(id="hometown", name="hometown", kind="town", bounds=(0, 0, 100, 100), owner_faction_id=Faction.TOWN_COUNCIL)
    return make_state(entities=[body, *extra], buildings=[hall], regions={region.id: region}, tick=tick,
                      global_resources={treasury_key(Faction.TOWN_COUNCIL): 100.0})


def _holding(state, *quests, current=None):
    body = state.entities[1]
    strategic = replace(body.strategic, projects={q.id: q for q in quests}, current_project_id=current,
                        current_objective_id=None if current is None else next(q.active_objective_id for q in quests if q.id == current))
    return replace(state, entities={**state.entities, 1: replace(body, strategic=strategic)})


def _survey(tick: int = TAKEN):
    return QuestGenerator.generate(tick, 1, tick, origin_pos=(10.0, 10.0)).replace(source_building_id=HALL)


def _hunt(tick: int = TAKEN):
    return QuestGenerator.generate(tick, 9, tick, origin_pos=(10.0, 10.0)).replace(source_building_id=HALL)


def _scored(state) -> GoalScore:
    return QuestGoalScorer().score(state.entities[1], state)


def test_the_goal_walks_to_the_survey_place():
    quest = _survey()
    score = _scored(_holding(_world(), quest))
    assert (score.kind, score.target_id, score.target_pos, score.project_id) == (GoalKind.QUEST, quest.id, quest.metadata["target_pos"], quest.id)
    assert score.utility > 0.0


def test_nothing_is_bid_with_no_quest_held_or_under_a_pressing_need():
    assert _scored(_world()).utility == 0.0
    state = _holding(_world(), _survey())
    body = state.entities[1]
    starving = replace(body, biological=replace(body.biological, hunger=99.0))
    assert _scored(replace(state, entities={1: starving})).utility == 0.0


def test_a_hunt_waits_until_its_species_is_seen():
    hunt = _hunt()
    assert _scored(_holding(_world(), hunt)).utility == 0.0
    wolf = make_entity(2, kind="wolf", pos=(14.0, 10.0), faction=Faction.MONSTER_HORDE)
    score = _scored(_holding(_world(extra=[wolf]), hunt))
    assert (score.target_id, score.target_pos) == (hunt.id, (14.0, 10.0))


def test_the_better_of_two_held_quests_is_bid_and_the_other_is_left_alone():
    near, far = _survey(7), _survey(8)
    far = replace(far, metadata={"target_pos": (70.0, 10.0)})
    state = _holding(_world(), near, far)
    assert _scored(state).target_id == near.id
    assert state.entities[1].strategic.projects[far.id] == far


def _candidate(quest, place=(30.0, 12.0)) -> GoalScore:
    return GoalScore(kind=GoalKind.QUEST, utility=30.0, target_id=quest.id, target_pos=place, project_id=quest.id)


@pytest.mark.parametrize("case", ["current", "suspended", "not_current"])
def test_the_held_record_is_continued_and_walks_to_the_named_place_with_no_second_record(case):
    hunt = _hunt()
    if case == "suspended":
        hunt = replace(hunt, status=ProjectStatus.SUSPENDED, suspended_since=TAKEN)
    state = _holding(_world(), hunt, current=hunt.id if case == "current" else None)

    def resume(entity, project_id):
        record = replace(entity.strategic.projects[project_id], status=ProjectStatus.ACTIVE)
        return StrategicUpdate(projects_add_or_update=[record], current_project_id_set=project_id)

    route = route_live_record(state.entities[1], _candidate(hunt), resume, state)

    assert route.target_matches and route.existing.id == hunt.id
    written = route.update.projects_add_or_update
    assert [p.id for p in written] == [hunt.id]
    assert written[0].objectives[0].target_position == (30.0, 12.0)


@pytest.mark.parametrize("current_score, wins", [(5.0, True), (95.0, False)])
def test_a_held_quest_picked_for_want_of_a_place_contests_and_walks_to_its_own_place(monkeypatch, current_score, wins):
    quest = replace(_survey(), status=ProjectStatus.SUSPENDED, suspended_since=TAKEN)
    field = ProjectState(id="field", kind=GoalKind.HARVESTING, status=ProjectStatus.ACTIVE, score=current_score, active_objective_id="o",
                         objectives=[ObjectiveState(id="o", kind=ObjectiveKind.REACH_LOCATION, target="far", target_position=(80.0, 80.0), status=ObjectiveStatus.ACTIVE)])
    state = _holding(_world(), quest, field, current=field.id)
    body = state.entities[1]
    full = replace(body.strategic, profile=replace(body.strategic.profile, max_active_projects=2))
    state = replace(state, entities={**state.entities, 1: replace(body, strategic=full)})
    place = (30.0, 12.0)
    needs_a_place = GoalScore(kind=GoalKind.SOCIAL, utility=90.0, target_id="someone", target_pos=(5.0, 5.0))
    monkeypatch.setattr(intelligence, "_rank_tier5_candidates", lambda *_: [needs_a_place, replace(_candidate(quest, place), utility=60.0)])

    update = intelligence.StrategicIntelligenceSystem.evaluate_strategic_intent(state, state.entities[1], force=True)

    assert (update.current_project_id_set == quest.id) is wins
    if wins:
        (record,) = [p for p in update.projects_add_or_update if p.id == quest.id]
        assert record.status == ProjectStatus.ACTIVE
        assert [o.target_position for o in record.objectives if o.id == record.active_objective_id] == [place]


@pytest.mark.parametrize("pursuable", [False, True], ids=["cannot_now", "control"])
@pytest.mark.parametrize("case", ["reward_pending", "quarry_unseen"])
def test_a_current_quest_that_cannot_be_pursued_now_gives_way(monkeypatch, case, pursuable):
    """Its live score is 0, not the stored 30, so a goal bidding 25 takes over; a quest that can be walked to and bids more stays."""
    quest = _survey() if case == "reward_pending" else _hunt()
    step = ObjectiveState(id="o", kind=ObjectiveKind.REACH_LOCATION, target=quest.id, status=ObjectiveStatus.ACTIVE)
    quest = replace(quest, score=30.0, objectives=[step], active_objective_id=step.id)
    if case == "reward_pending" and not pursuable:
        quest = replace(quest, quest_status=QuestStatus.REWARD_PENDING)
    wolf = make_entity(2, kind="wolf", pos=(14.0, 10.0), faction=Faction.MONSTER_HORDE)
    state = _holding(_world(extra=[wolf] if case == "quarry_unseen" and pursuable else []), quest, current=quest.id)
    other = GoalScore(kind=GoalKind.SOCIAL, utility=25.0, target_id="someone", target_pos=(5.0, 5.0))
    bid = _scored(state)
    assert bid.utility > other.utility if pursuable else (bid.utility, bid.project_id) == (0.0, None)
    monkeypatch.setattr(intelligence, "_rank_tier5_candidates",
                        lambda entity, world, _: sorted([QuestGoalScorer().score(entity, world), other], key=lambda s: -s.utility))

    update = intelligence.StrategicIntelligenceSystem.evaluate_strategic_intent(state, state.entities[1], force=True)

    taken = [p.kind for p in update.projects_add_or_update if p.id == update.current_project_id_set]
    if pursuable:
        assert update.current_project_id_set in (None, "", quest.id)
        assert GoalKind.SOCIAL not in [p.kind for p in update.projects_add_or_update]
    else:
        assert taken == [GoalKind.SOCIAL]


def test_a_held_quest_that_loses_its_place_to_a_paused_goal_keeps_its_own_clock(monkeypatch):
    quest = _survey()
    paused = ProjectState(id="talk", kind=GoalKind.SOCIAL, status=ProjectStatus.SUSPENDED, suspended_since=TAKEN, score=10.0, active_objective_id="o",
                          objectives=[ObjectiveState(id="o", kind=ObjectiveKind.REACH_LOCATION, target="someone", target_position=(5.0, 5.0), status=ObjectiveStatus.ACTIVE)])
    state = _holding(_world(), quest, paused, current=quest.id)
    goal = GoalScore(kind=GoalKind.SOCIAL, utility=90.0, target_id="someone", target_pos=(5.0, 5.0))
    monkeypatch.setattr(intelligence, "_rank_tier5_candidates", lambda *_: [goal])

    update = intelligence.StrategicIntelligenceSystem.evaluate_strategic_intent(state, state.entities[1], force=True)

    assert update.current_project_id_set == paused.id
    (left,) = [p for p in update.projects_add_or_update if p.id == quest.id]
    assert (left.status, left.suspended_since) == (ProjectStatus.SUSPENDED, state.tick)
    assert expire_suspended({left.id: left}, state.tick + 100000) == []


@pytest.mark.parametrize("running_is_named", [False, True], ids=["other_quest_named", "control"])
def test_after_a_lost_contest_only_the_running_quests_own_bid_moves_it_on(monkeypatch, running_is_named):
    running, held = _survey(7), replace(_survey(8), status=ProjectStatus.SUSPENDED, suspended_since=TAKEN)
    state = _holding(_world(), running, held, current=running.id)
    body = state.entities[1]
    sticky = replace(body.strategic, profile=replace(body.strategic.profile, max_active_projects=5, interruption_resistance=100.0, resistance_multiplier=1.0))
    state = replace(state, entities={**state.entities, 1: replace(body, strategic=sticky)})
    third = GoalScore(kind=GoalKind.SOCIAL, utility=90.0, target_id="someone", target_pos=(5.0, 5.0))
    bids = [third, replace(_candidate(held), utility=30.0)] + ([replace(_candidate(running), utility=25.0)] if running_is_named else [])
    monkeypatch.setattr(intelligence, "_rank_tier5_candidates", lambda *_: bids)

    update = intelligence.StrategicIntelligenceSystem.evaluate_strategic_intent(state, state.entities[1], force=True)

    assert update.current_project_id_set is None
    assert [p.id for p in update.projects_add_or_update] == ([running.id] if running_is_named else [])


def test_a_bid_routes_to_the_quest_it_names_and_a_bid_of_the_kind_finds_neither():
    first, second = _survey(7), _survey(8)
    body = _holding(_world(), first, second).entities[1]
    assert pursued_record(body, _candidate(first)).id == first.id
    assert pursued_record(body, replace(_candidate(first), project_id=None)) is None


@pytest.mark.parametrize("end", [ProjectEnd.EXPIRED, ProjectEnd.REJECTED_OUT])
def test_an_ended_quest_is_not_bid_and_naming_it_is_an_error(end):
    quest = _survey()
    state = _holding(_world(), end_record(quest, ProjectStatus.ABANDONED, end, TAKEN + 1))
    assert _scored(state).project_id is None
    with pytest.raises(ValueError, match=quest.id):
        pursued_record(state.entities[1], _candidate(quest))


def test_a_quest_the_pass_ends_is_not_bid_again_in_that_pass(monkeypatch):
    """The second choice of the pass reads the body with the quest already ended, so its scorer never names it."""
    quest = _survey()
    step = ObjectiveState(id="o", kind=ObjectiveKind.REACH_LOCATION, target=quest.id, target_position=quest.metadata["target_pos"], status=ObjectiveStatus.ACTIVE)
    quest = replace(quest, failure_count=19, objectives=[step], active_objective_id=step.id)
    state = _holding(_world(), quest, current=quest.id)
    body = state.entities[1]
    refused = IntentResult(transaction_id=None, accepted=False, reason="blocked", source_kind="ENTITY", source_id=body.id)
    body = replace(body, identity=replace(body.identity, latest_intent_results=[refused]))
    bids, real = [], QuestGoalScorer.score
    monkeypatch.setattr(QuestGoalScorer, "score", lambda self, entity, world: bids.append(real(self, entity, world)) or bids[-1])

    update = intelligence.StrategicIntelligenceSystem.evaluate_strategic_intent_with_expiry(state, body, force=True)

    ended = next(p for p in update.projects_add_or_update if p.id == quest.id)
    assert (ended.status, ended.ended_by) == (ProjectStatus.ABANDONED, ProjectEnd.REJECTED_OUT)
    assert bids and all(b.project_id is None for b in bids)
    assert update.current_project_id_set != quest.id


def test_a_suspended_quest_is_ended_by_its_own_clock_only():
    suspended = replace(_survey(), status=ProjectStatus.SUSPENDED, suspended_since=1)
    other = ProjectState(id="other", kind=GoalKind.HARVESTING, status=ProjectStatus.SUSPENDED, suspended_since=1)
    assert [p.id for p in expire_suspended({suspended.id: suspended, other.id: other}, 100000)] == ["other"]


def _expired_at(tick: int, *quests, current=None, update=None, pos=(10.0, 10.0)):
    state = _holding(_world(tick=tick, pos=pos), *quests, current=current)
    out = QuestRewardPhase.resolve(state, update or StateUpdate())
    return out.entity_updates.get(1)


DUE = TAKEN + 4800


@pytest.mark.parametrize("current", [True, False])
def test_an_unfinished_quest_ends_on_its_deadline(current):
    quest = _survey()
    assert _expired_at(DUE - 1, quest) is None
    strategic = _expired_at(DUE, quest, current=quest.id if current else None).strategic
    (record,) = strategic.projects_add_or_update
    assert (record.status, record.ended_by) == (ProjectStatus.ABANDONED, ProjectEnd.EXPIRED)
    assert strategic.current_project_id_set == ("" if current else None)


def test_a_goal_that_wins_on_the_deadline_tick_stays_current():
    quest = _survey()
    other = ProjectState(id="other", kind=GoalKind.HARVESTING, status=ProjectStatus.ACTIVE)
    switched = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, strategic=StrategicUpdate(projects_add_or_update=[other], current_project_id_set="other"))})
    strategic = _expired_at(DUE, quest, current=quest.id, update=switched).strategic
    assert strategic.current_project_id_set == "other"
    assert {p.id: p.status for p in strategic.projects_add_or_update} == {"other": ProjectStatus.ACTIVE, quest.id: ProjectStatus.ABANDONED}


def test_an_arrival_on_the_deadline_tick_wins():
    quest = _survey()
    update = _expired_at(DUE, quest, pos=quest.metadata["target_pos"])
    assert update.quest.quest_id == quest.id
    assert update.strategic is None or all(p.ended_by != ProjectEnd.EXPIRED for p in update.strategic.projects_add_or_update)


@pytest.mark.parametrize("believed, dared", [(1, True), (3, False)], ids=["medium", "extreme"])
def test_a_hunt_the_body_would_not_dare_is_not_offered(monkeypatch, believed, dared):
    monkeypatch.setattr(quest_offer, "believed_danger_level", lambda entity, species: believed)
    state = replace(_world(), global_resources={treasury_key(Faction.TOWN_COUNCIL): 1000.0})  # a level 9 hunt pays 195: the hall must hold it
    body = state.entities[1]
    body = replace(body, inventory=replace(body.inventory, gold=20), identity=replace(body.identity, evolution_level=9))
    (template,) = [t for t in level_candidates(9) if t.quest_kind == "HUNT"]
    assert dares(body, template) is dared
    assert (quest_offer_bid(replace(state, entities={1: body}), body, HALL) > 0.0) is dared


def _unpaid(status: ProjectStatus) -> tuple:
    """A body holding a finished quest its town could not pay, and that quest."""
    quest = replace(_survey(), status=status, suspended_since=TAKEN if status == ProjectStatus.SUSPENDED else None, quest_status=QuestStatus.REWARD_PENDING)
    state = _holding(_world(tick=TAKEN + 100), quest)
    return replace(state, global_resources={treasury_key(Faction.TOWN_COUNCIL): 0.0}), quest


def _step(state):
    """The reward phase, then the transfer phase, then apply."""
    return ApplyPath.apply_generation(state, ResourceTransactionPhase.resolve(state, QuestRewardPhase.resolve(state, StateUpdate()), generator_for_state=EntityGenerator.for_state))


@pytest.mark.parametrize("status", [ProjectStatus.ACTIVE, ProjectStatus.SUSPENDED])
def test_an_unpaid_quest_is_paid_once_when_the_town_has_the_coin(status):
    state, quest = _unpaid(status)
    purse = state.entities[1].inventory.gold

    broke = QuestRewardPhase.resolve(state, StateUpdate()).entity_updates.get(1)
    assert broke is None or (broke.quest is None and not broke.resource_transfers), "no try while it cannot be paid"

    funded = replace(state, global_resources={treasury_key(Faction.TOWN_COUNCIL): 100.0})
    paid = _step(funded)
    record = paid.entities[1].strategic.projects[quest.id]
    assert (record.quest_status, record.status) == (QuestStatus.REWARDED, ProjectStatus.COMPLETED)
    assert paid.entities[1].inventory.gold == purse + quest.reward.gold
    assert _step(paid).entities[1].inventory.gold == purse + quest.reward.gold


@pytest.mark.parametrize("status", [ProjectStatus.ACTIVE, ProjectStatus.SUSPENDED])
def test_an_unpaid_quest_of_a_town_that_never_has_the_coin_ends_at_its_deadline(status):
    state, quest = _unpaid(status)
    assert expire_suspended({quest.id: quest}, 100000) == []
    ended = _step(replace(state, tick=DUE)).entities[1].strategic.projects[quest.id]
    assert (ended.status, ended.ended_by) == (ProjectStatus.ABANDONED, ProjectEnd.EXPIRED)
