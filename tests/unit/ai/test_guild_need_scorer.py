"""Unit tests for GuildNeedScorer (TCK-20260807-QUEST-GUILDACTION-DEAD-WIRING)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals.scorers import GuildNeedScorer
from src.content.guild_affinity import guild_settings
from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.state import AuthoritativeState, BuildingState, RegionState
from src.core.strategic import GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus, live_projects
from src.core.treasury import treasury_key
from src.core.updates import StateUpdate
from src.engine.apply import ApplyPath
from src.engine.decision.danger_reading import read_danger
from src.engine.decision.decide import may_carry_on
from src.engine.pipeline_phases.guild_visit import GuildVisitPhase
from src.town.guild import GuildAction
from src.town.quest_offer import quest_offer_bid


def _state_with_town_hall(entities: dict, flags: dict | None = None) -> AuthoritativeState:
    building = BuildingState(id=20000, kind="town_hall", position=(50.0, 50.0), hp=500, max_hp=500, functional=True)
    region = RegionState(id="town", name="town", bounds=(0, 0, 100, 100), owner_faction_id=Faction.TOWN_COUNCIL)  # its holder can pay a quest
    return AuthoritativeState(
        tick=1, seed=42, entities=entities, buildings={20000: building}, regions={region.id: region},
        global_resources={treasury_key(Faction.TOWN_COUNCIL): 100.0}, feature_flags=flags or {},
    )


def _entity(eid: int = 1, pos: tuple = (0.0, 0.0), project_count: int = 0):
    projects = {}
    if project_count > 0:
        from src.core.strategic import ProjectState, ProjectStatus
        for i in range(project_count):
            projects[f"p{i}"] = ProjectState(id=f"p{i}", kind="harvesting", status=ProjectStatus.ACTIVE)
    return (
        V2EntityBuilder(eid)
        .kind("human")
        .location(*pos)
        .strategic(projects=projects)
        .build()
    )


class TestFlagGating:
    def test_returns_zero_utility_when_flag_off(self):
        entity = _entity()
        state = _state_with_town_hall({1: entity}, flags={"ENABLE_GUILD_QUEST_GENERATION": "OFF"})
        score = GuildNeedScorer().score(entity, state)
        assert score.utility == 0.0

    def test_returns_zero_utility_when_flag_absent(self):
        entity = _entity()
        state = _state_with_town_hall({1: entity}, flags={})
        score = GuildNeedScorer().score(entity, state)
        assert score.utility == 0.0


class TestCapacityGating:
    def test_returns_zero_utility_when_at_project_capacity(self):
        entity = _entity(project_count=10)  # default profile max_active_projects is small
        state = _state_with_town_hall({1: entity}, flags={"ENABLE_GUILD_QUEST_GENERATION": "ON"})
        score = GuildNeedScorer().score(entity, state)
        assert score.utility == 0.0

    def test_returns_real_score_when_flag_on_and_spare_capacity(self):
        entity = _entity(project_count=0)
        state = _state_with_town_hall({1: entity}, flags={"ENABLE_GUILD_QUEST_GENERATION": "ON"})
        score = GuildNeedScorer().score(entity, state)
        assert score.utility == quest_offer_bid(state, entity, 20000) > guild_settings().quest_bid_base  # the visit is worth the best quest the hall can give it
        assert score.target_id == "20000"
        assert score.target_pos == (50.0, 50.0)


class TestNoBuilding:
    def test_returns_zero_utility_when_no_town_hall_exists(self):
        entity = _entity()
        state = AuthoritativeState(
            tick=1, seed=42, entities={1: entity}, buildings={},
            feature_flags={"ENABLE_GUILD_QUEST_GENERATION": "ON"},
        )
        score = GuildNeedScorer().score(entity, state)
        assert score.utility == 0.0


    def test_returns_zero_utility_when_the_only_town_hall_is_not_functional(self):
        entity = _entity()
        hall = BuildingState(id=20000, kind="town_hall", position=(50.0, 50.0), hp=0, max_hp=500, functional=False)
        state = AuthoritativeState(
            tick=1, seed=42, entities={1: entity}, buildings={20000: hall},
            feature_flags={"ENABLE_GUILD_QUEST_GENERATION": "ON"},
        )
        assert GuildNeedScorer().score(entity, state).utility == 0.0


class TestRealRaidMobNeverScoresGuild:
    """TCK-20260913-HOTFIX-GUILDNEEDSCORER-HIJACKS-HOSTILE-ENTITY-NAVIGATION.

    End-to-end: a real RaidService.spawn_raid() mob fed directly into GuildNeedScorer must score
    zero, even with the flag ON and a real town_hall present -- the same real conditions that
    caused goblin_raider entities to have their raid-target navigation silently overwritten with
    a guild project before this fix (confirmed via tests/integration/world/
    test_camp_raid_targeting.py).
    """

    def test_real_spawned_raid_mob_scores_zero_guild_utility(self):
        from dataclasses import replace

        from src.systems.world_systems.generator import EntityGenerator

        # D70: `RaidService.spawn_raid` is retired, so the raid mob is composed the way it was: a goblin_raider with no project capacity.
        generator = EntityGenerator(seed=42)
        state = AuthoritativeState(tick=500, seed=42, maturity=0)
        mob = generator.spawn_monster(pos=(120, 120), state=state, species="goblin", occupation="goblin_raider", difficulty_tier=4)
        mob = replace(mob, navigation=replace(mob.navigation, target=(130.0, 130.0)),
                      strategic=replace(mob.strategic, profile=replace(mob.strategic.profile, max_active_projects=0)))
        update = type("U", (), {"entities_add": [mob]})()
        raider = update.entities_add[0]
        scored_state = _state_with_town_hall(
            {raider.id: raider}, flags={"ENABLE_GUILD_QUEST_GENERATION": "ON"}
        )
        score = GuildNeedScorer().score(raider, scored_state)
        assert score.utility == 0.0


class TestAVisitUnderWay:
    """Its own record fills a slot; the visit is still scored, so it may be carried on."""

    @pytest.mark.parametrize("is_current, status", [(True, ProjectStatus.ACTIVE), (False, ProjectStatus.SUSPENDED)])
    def test_at_full_capacity_its_own_visit_is_still_scored(self, is_current, status):
        entity = _entity()
        others = entity.strategic.profile.max_active_projects - 1
        visit = ProjectState(id="visit", kind=GoalKind.GUILD, status=status)
        filler = {f"p{i}": ProjectState(id=f"p{i}", kind="harvesting", status=ProjectStatus.ACTIVE) for i in range(others)}
        entity = replace(entity, strategic=replace(entity.strategic, projects={"visit": visit, **filler},
                                                   current_project_id="visit" if is_current else "p0"))
        state = _state_with_town_hall({1: entity}, flags={"ENABLE_GUILD_QUEST_GENERATION": "ON"})

        utility = GuildNeedScorer().score(entity, state).utility

        assert utility == quest_offer_bid(state, entity, 20000) > guild_settings().quest_bid_base
        if is_current:
            scored = replace(entity, strategic=replace(entity.strategic, projects={**entity.strategic.projects, "visit": replace(visit, score=utility)}))
            assert may_carry_on(scored, read_danger(scored, state))


def _full_of_projects(with_visit: bool):
    """A body by the town hall holding as many live projects as it may; ``with_visit`` makes one of them its own visit to that hall."""
    entity = _entity(pos=(50.0, 49.0))
    limit = entity.strategic.profile.max_active_projects
    projects = {f"p{i}": ProjectState(id=f"p{i}", kind="harvesting", status=ProjectStatus.ACTIVE) for i in range(limit - with_visit)}
    if with_visit:
        walk = ObjectiveState(id="walk", kind=ObjectiveKind.REACH_LOCATION, target="20000", target_position=(50.0, 50.0), status=ObjectiveStatus.ACTIVE)
        projects["visit"] = ProjectState(id="visit", kind=GoalKind.GUILD, status=ProjectStatus.ACTIVE, objectives=[walk], active_objective_id="walk")
    current = "visit" if with_visit else "p0"
    return replace(entity, strategic=replace(entity.strategic, projects=projects, current_project_id=current))


class TestTheVisitsOwnPlace:
    """The quest is added by the update that completes the visit, so the visit's place is the quest's."""

    def test_a_body_full_with_its_own_visit_is_scored_and_gets_the_quest(self):
        entity = _full_of_projects(with_visit=True)
        flags = {"ENABLE_GUILD_QUEST_GENERATION": "ON"}
        # A level 1 quest is a place drawn from the tick, and a tick whose place is closed offers none: take the first tick that offers one.
        state = next(s for s in (replace(_state_with_town_hall({1: entity}, flags=flags), tick=t) for t in range(1, 20))
                     if GuildAction.visit(entity, s, 20000) is not None)
        assert GuildNeedScorer().score(entity, state).utility > guild_settings().quest_bid_base

        after = ApplyPath.apply_generation(state, GuildVisitPhase.resolve(state, StateUpdate())).entities[1].strategic

        assert after.projects["visit"].status == ProjectStatus.COMPLETED
        live = live_projects(after.projects)
        assert len(set(live) - set(entity.strategic.projects)) == 1  # the quest
        assert len(live) <= after.profile.max_active_projects

    def test_a_body_full_without_a_visit_scores_nothing_and_gets_no_quest(self):
        entity = _full_of_projects(with_visit=False)
        state = _state_with_town_hall({1: entity}, flags={"ENABLE_GUILD_QUEST_GENERATION": "ON"})

        assert GuildNeedScorer().score(entity, state).utility == 0.0
        for tick in range(1, 20):
            assert GuildAction.visit(entity, replace(state, tick=tick), 20000) is None
