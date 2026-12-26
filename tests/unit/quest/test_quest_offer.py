"""TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD, PR 1: a hall offers only a quest the body can complete and the hall's holder can pay."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.enums import Faction
from src.core.state import BuildingState, RegionState
from src.core.strategic import ObjectiveKind
from src.core.treasury import treasury_key
from src.core.updates import EntityUpdate, StateUpdate
from src.engine.pipeline_phases.quests import QuestRewardPhase
from src.quests.generator import QuestGenerator, level_candidates
from src.town.guild import GuildAction
from src.town.quest_offer import has_quest_to_offer
from tests.helpers.entities import make_entity, make_state

pytestmark = [pytest.mark.domain("quest"), pytest.mark.level("unit")]

HALL = 100


def _world(*, gold: float = 100.0, holder=Faction.TOWN_COUNCIL, kind: str = "human"):
    body = make_entity(1, kind=kind, pos=(10.0, 10.0), faction=Faction.TOWN_COUNCIL)
    hall = BuildingState(id=HALL, kind="town_hall", position=(10.0, 11.0), hp=500, max_hp=500, functional=True)
    region = RegionState(id="hometown", name="hometown", kind="town", bounds=(0, 0, 100, 100), owner_faction_id=holder)
    state = make_state(entities=[body], buildings=[hall], regions={region.id: region},
                       global_resources={treasury_key(Faction.TOWN_COUNCIL): gold})
    return state, state.entities[1]


def _offered(state, body, building_id=HALL):
    update = GuildAction.visit(body, state, building_id)
    return [] if update is None else list(update.entity_updates[body.id].strategic.projects_add_or_update)


def test_each_offered_quest_carries_an_objective():
    explore = QuestGenerator.generate(7, 1, 100, origin_pos=(10.0, 10.0))
    hunt = QuestGenerator.generate(7, 9, 100, origin_pos=(10.0, 10.0))
    for quest, kind in ((explore, ObjectiveKind.REACH_LOCATION), (hunt, ObjectiveKind.REACH_LOCATION)):
        (objective,) = quest.objectives
        assert (objective.kind, quest.active_objective_id) == (kind, objective.id)
    assert explore.objectives[0].target_position == explore.metadata["target_pos"]
    assert hunt.metadata["target_kind"] == "wolf" and hunt.objectives[0].target_position is None  # the quest goal sets the place


@pytest.mark.parametrize("level, ids", [(1, ["q_wood_survey"]), (6, ["q_wood_survey", "q_wolf_hunt"]), (9, ["q_wolf_hunt"]), (13, [])])
def test_only_templates_with_a_progress_rule_are_candidates(level, ids):
    assert [t.id for t in level_candidates(level)] == ids


def test_a_quest_pays_one_plain_experience_number_at_every_level():
    assert QuestGenerator.generate(7, 1, 100).reward.xp == QuestGenerator.generate(7, 9, 100).reward.xp == 33


def test_the_quest_is_posted_at_the_hall_it_was_taken_at():
    state, body = _world()
    (quest,) = _offered(state, body)
    assert (quest.source_building_id, quest.reward.gold) == (HALL, 30)
    assert has_quest_to_offer(state, body, HALL)


@pytest.mark.parametrize("world", [{"gold": 29.0}, {"holder": None}, {"kind": "wolf"}], ids=["short_treasury", "no_holder", "keeps_no_coin"])
def test_nothing_is_offered(world):
    state, body = _world(**world)
    assert _offered(state, body) == []
    assert not has_quest_to_offer(state, body, HALL)
    assert not GuildAction.has_leads_for(body, state)


def test_a_body_holding_a_quest_is_offered_no_second_one():
    state, body = _world()
    (quest,) = _offered(state, body)
    holding = replace(body, strategic=replace(body.strategic, projects={quest.id: quest}))
    assert _offered(state, holding) == []
    assert not has_quest_to_offer(state, holding, HALL)


def test_a_blocked_explore_target_moves_to_an_open_tile_or_is_not_offered():
    aimed = QuestGenerator.generate(7, 1, 100, origin_pos=(10.0, 10.0), is_open=lambda tile: True).metadata["target_pos"]
    blocked = (int(aimed[0]), int(aimed[1]))
    moved = QuestGenerator.generate(7, 1, 100, origin_pos=(10.0, 10.0), is_open=lambda tile: tile != blocked).metadata["target_pos"]
    assert moved != aimed and abs(moved[0] - aimed[0]) + abs(moved[1] - aimed[1]) == 1
    assert QuestGenerator.generate(7, 1, 100, origin_pos=(10.0, 10.0), is_open=lambda tile: False) is None


def test_the_same_visit_offers_the_same_quest():
    state, body = _world()
    assert _offered(state, body) == _offered(state, body)


def _arrivals(state):
    update = QuestRewardPhase.resolve(state, StateUpdate())
    ent = update.entity_updates.get(1)
    return None if ent is None else ent.quest


def _on_the_place(*, off: float = 0.0, alive: bool = True):
    state, body = _world()
    (quest,) = _offered(state, body)
    x, y = quest.metadata["target_pos"]
    body = replace(body, navigation=replace(body.navigation, position=(x + off, y)), combat=replace(body.combat, alive=alive),
                   strategic=replace(body.strategic, projects={quest.id: quest}))
    return replace(state, entities={1: body}), quest


def test_a_body_already_standing_on_the_place_completes_the_survey():
    state, quest = _on_the_place()
    assert _arrivals(state).quest_id == quest.id


@pytest.mark.parametrize("where", [{"off": 3.0}, {"alive": False}], ids=["three_tiles_off", "dead"])
def test_no_arrival_is_read(where):
    state, _ = _on_the_place(**where)
    assert _arrivals(state) is None


def test_the_tile_the_body_moves_to_this_tick_counts():
    state, quest = _on_the_place(off=3.0)
    x, y = quest.metadata["target_pos"]
    moved = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, new_position=(x, y))})
    assert QuestRewardPhase.resolve(state, moved).entity_updates[1].quest.quest_id == quest.id


def test_no_explore_place_off_the_map_is_offered():
    state, body = _world()
    corner = replace(body, navigation=replace(body.navigation, position=(1.0, 1.0)))
    places = []
    for tick in range(60):
        places += [q.metadata["target_pos"] for q in _offered(replace(state, tick=tick), corner)]
    assert places, "no survey offered from the corner in 60 ticks"
    assert all(0 <= x <= 100 and 0 <= y <= 100 for x, y in places)
