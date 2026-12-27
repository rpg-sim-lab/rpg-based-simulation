"""TCK-20261226-A-REFUSED-WAY-DOES-NOT-REST-THE-PLACE-AND-A-BACKOFF-END-IS-TYPED: the rejection backoff (STRAT-234) ends a held quest and frees the body."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.enums import Faction
from src.core.state import BuildingState, IntentResult, RegionState
from src.core.strategic import ProjectEnd, ProjectStatus
from src.core.treasury import treasury_key
from src.core.updates import EntityUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.systems.strategic_systems.intelligence import _MAX_CONSECUTIVE_REJECTIONS, StrategicIntelligenceSystem
from src.town.guild import GuildAction
from src.town.quest_offer import quest_budget
from tests.helpers.entities import make_entity, make_state

pytestmark = [pytest.mark.domain("quest"), pytest.mark.level("unit")]

HALL = 100


def _offer(state):
    """The quests a hall visit writes for the body."""
    update = GuildAction.visit(state.entities[1], state, HALL)
    return [] if update is None else list(update.entity_updates[1].strategic.projects_add_or_update)


def _holding_a_quest():
    """A body whose current project is the quest its town hall offered it."""
    body = make_entity(1, kind="human", pos=(10.0, 10.0), faction=Faction.TOWN_COUNCIL)
    hall = BuildingState(id=HALL, kind="town_hall", position=(10.0, 11.0), hp=500, max_hp=500, functional=True)
    region = RegionState(id="hometown", name="hometown", kind="town", bounds=(0, 0, 100, 100), owner_faction_id=Faction.TOWN_COUNCIL)
    state = make_state(entities=[body], buildings=[hall], regions={region.id: region}, tick=1,
                       global_resources={treasury_key(Faction.TOWN_COUNCIL): 100.0})
    (quest,) = _offer(state)
    body = state.entities[1]
    strategic = replace(body.strategic, projects={quest.id: quest}, current_project_id=quest.id, current_objective_id=quest.active_objective_id)
    return replace(state, entities={1: replace(body, strategic=strategic)}), quest


def _passes(state, accepted: list[bool]):
    """One strategic pass and its apply per entry, each on the next tick, with one intent result of that outcome."""
    for ok in accepted:
        body = state.entities[1]
        result = IntentResult(transaction_id=None, accepted=ok, reason=None if ok else "INTERACTION_RESET", source_kind="NODE", source_id=1)
        body = replace(body, identity=replace(body.identity, latest_intent_results=(result,)))
        state = replace(state, tick=state.tick + 1, entities={1: body})
        update = StrategicIntelligenceSystem.evaluate_strategic_intent(state, body, force=True)
        state = ApplyPath.apply_generation(state, StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, strategic=update)}))
    return state


def test_a_held_quest_refused_to_the_backoff_limit_ends_rejected_out_and_frees_the_body():
    state, quest = _holding_a_quest()
    assert quest_budget(state, state.entities[1], HALL) is None

    state = _passes(state, [False] * (_MAX_CONSECUTIVE_REJECTIONS - 1))
    assert state.entities[1].strategic.current_project_id == quest.id
    last_tick = state.tick + 1
    state = _passes(state, [False])

    strategic = state.entities[1].strategic
    record = strategic.projects[quest.id]
    assert (record.status, record.ended_by, record.ended_tick) == (ProjectStatus.ABANDONED, ProjectEnd.REJECTED_OUT, last_tick)
    assert not strategic.current_project_id and not strategic.current_objective_id
    assert quest_budget(state, state.entities[1], HALL) is not None  # the hall no longer counts it as held
    # The hall's one level 1 quest is an EXPLORE place drawn from the tick; a tick whose place lies outside the world offers nothing, so ask on from here.
    (next_quest,) = next(filter(None, (_offer(replace(state, tick=tick)) for tick in range(state.tick, state.tick + 10))), [])
    assert next_quest.id != quest.id


def test_one_accepted_intent_in_between_keeps_the_quest():
    state, quest = _holding_a_quest()
    refused = [False] * (_MAX_CONSECUTIVE_REJECTIONS - 1)

    state = _passes(state, [*refused, True, *refused])

    strategic = state.entities[1].strategic
    record = strategic.projects[quest.id]
    assert (record.status, record.ended_by) == (ProjectStatus.ACTIVE, None)
    assert strategic.current_project_id == quest.id
    assert quest_budget(state, state.entities[1], HALL) is None
    assert _offer(state) == []
