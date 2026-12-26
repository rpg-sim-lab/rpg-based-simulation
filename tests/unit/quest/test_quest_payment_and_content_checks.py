"""
TCK-20261226-QUESTS-CAN-BE-DONE-AND-ARE-PAID: two bodies holding the same quest id are each paid once, and a quest record that could never be completed
is refused when the catalog loads.
"""
from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from src.content.common_knowledge_seed import warmed_catalog
from src.content.guild_schema import GuildSettingsDefinition, QuestTemplateDefinition
from src.content.repository import QuestTemplateError, check_hunt_targets
from src.core.enums import Faction
from src.core.quests import QuestStatus
from src.core.state import BuildingState, RegionState
from src.core.strategic import StrategicComponent
from src.core.treasury import treasury_key
from src.core.updates import EntityUpdate, QuestUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.pipeline_phases.quests import QuestRewardPhase
from src.engine.pipeline_phases.resources import ResourceTransactionPhase
from src.quests.generator import QuestGenerator
from src.systems.world_systems.generator import EntityGenerator
from tests.helpers.entities import make_entity, make_state

pytestmark = [pytest.mark.domain("quest"), pytest.mark.level("unit")]

HALL, TAKEN = 100, 5


def _finish(state, entity_id: int):
    """The body finishes its quest; the reward phase, the transfer phase and apply run."""
    quest_id = next(iter(state.entities[entity_id].strategic.projects))
    update = StateUpdate(entity_updates={entity_id: EntityUpdate(entity_id=entity_id, quest=QuestUpdate(quest_id=quest_id, progress_delta=1.0))})
    resolved = ResourceTransactionPhase.resolve(state, QuestRewardPhase.resolve(state, update), generator_for_state=EntityGenerator.for_state)
    return ApplyPath.apply_generation(state, resolved)


def test_two_bodies_holding_the_same_quest_are_each_paid_once():
    quest = QuestGenerator.generate(TAKEN, 1, TAKEN, origin_pos=(10.0, 10.0)).replace(source_building_id=HALL)
    bodies = [replace(make_entity(i, kind="human", pos=(10.0, 10.0 + 20 * i), faction=Faction.TOWN_COUNCIL),
                      strategic=StrategicComponent(projects={quest.id: quest})) for i in (1, 2)]
    hall = BuildingState(id=HALL, kind="town_hall", position=(10.0, 11.0), hp=500, max_hp=500, functional=True)
    region = RegionState(id="hometown", name="hometown", kind="town", bounds=(0, 0, 100, 100), owner_faction_id=Faction.TOWN_COUNCIL)
    state = make_state(entities=bodies, buildings=[hall], regions={region.id: region}, tick=TAKEN + 10,
                       global_resources={treasury_key(Faction.TOWN_COUNCIL): 1000.0})
    purses = {i: state.entities[i].inventory.gold for i in (1, 2)}

    state = _finish(_finish(state, 1), 2)

    for i in (1, 2):
        assert state.entities[i].strategic.projects[quest.id].quest_status == QuestStatus.REWARDED
        assert state.entities[i].inventory.gold == purses[i] + quest.reward.gold


def _template(**over):
    return dict(id="t", display_name="T", description="T", quest_kind="HUNT", min_level=1, max_level=5, base_goal=1.0, base_gold=1, target_kind="wolf") | over


def test_a_level_band_and_an_explore_range_must_be_ordered():
    QuestTemplateDefinition(**_template())
    with pytest.raises(ValidationError, match="min_level"):
        QuestTemplateDefinition(**_template(min_level=6))
    shipped = warmed_catalog().guild_settings["guild_settings"].model_dump()
    settings = shipped | {"explore_min_distance": 9.0, "explore_max_distance": 5.0}
    with pytest.raises(ValidationError, match="explore_min_distance"):
        GuildSettingsDefinition(**settings)


def test_a_hunt_of_an_undeclared_species_is_refused():
    repo = SimpleNamespace(species={"wolf": None}, quest_templates={"t": QuestTemplateDefinition(**_template())})
    check_hunt_targets(repo)
    repo.quest_templates["t"] = QuestTemplateDefinition(**_template(target_kind="wolfe"))
    with pytest.raises(QuestTemplateError, match="wolfe"):
        check_hunt_targets(repo)
