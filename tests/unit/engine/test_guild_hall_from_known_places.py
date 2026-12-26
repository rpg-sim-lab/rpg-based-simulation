"""A body joins a guild only through a hall it remembers, and a hall that does not serve it takes no join
(TCK-20261226-GUILD-TARGETS-COME-FROM-KNOWN-HALLS)."""
from __future__ import annotations

import pytest

from src.ai.goals.guild_join_scorer import GuildJoinScorer
from src.core.builder import V2EntityBuilder
from src.core.cognition import KnownPlace, PlaceRefusal, PlaceSign, RefusalPurpose
from src.core.enums import Faction
from src.core.state import AuthoritativeState, BuildingState, GuildState, RegionState
from src.core.strategic import GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectEnd, ProjectState, ProjectStatus
from src.core.updates import StateUpdate
from src.engine.known_places import arrival_refusals, with_known_places, with_refusals
from src.engine.pipeline_phases.guild_join import GuildJoinPhase
from src.engine.serves import sign_serves


def _body(kind: str = "human"):
    return V2EntityBuilder(1).kind(kind).identity(occupation="hero", faction=Faction.HERO_GUILD).location(50.0, 50.0).build()


@pytest.mark.parametrize("holder, expected", [(None, True), ("hero_guild", True), ("monster_horde", False)])
def test_a_sign_serves_unless_its_holder_is_hostile(holder, expected):
    assert sign_serves(_body(), PlaceSign(holder=holder)) is expected


def test_the_same_sign_serves_a_person_and_not_a_wolf():
    sign = PlaceSign(holder=None)
    assert sign_serves(_body("human"), sign)
    assert not sign_serves(_body("wolf"), sign)


HALL = BuildingState(id=20000, kind="guild_hall", position=(50.0, 50.0), hp=800, max_hp=800, functional=True)


def _join_project() -> ProjectState:
    objective = ObjectiveState(id="join_obj", kind=ObjectiveKind.REACH_LOCATION, target="20000", target_position=HALL.position, status=ObjectiveStatus.ACTIVE)
    return ProjectState(id="proj_join", kind=GoalKind.GUILD_JOIN, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id="join_obj", score=25.0)


def _state(body, holder: Faction):
    region = RegionState(id="r", name="r", bounds=(0, 0, 100, 100), owner_faction_id=int(holder))
    guilds = {"guild_hall": GuildState(guild_id="guild_hall", building_ids=(HALL.id,))}
    return AuthoritativeState(tick=7, seed=1, entities={body.id: body}, buildings={HALL.id: HALL}, regions={region.id: region}, guilds=guilds)


def _arrived():
    project = _join_project()
    body = V2EntityBuilder(1).kind("human").identity(occupation="hero", faction=Faction.HERO_GUILD).location(50.0, 50.0).strategic(
        projects={project.id: project}, current_project_id=project.id, current_objective_id="join_obj").build()
    return body


def test_arriving_at_a_hall_that_does_not_serve_the_body_is_a_membership_refusal():
    body = _arrived()
    assert arrival_refusals(_state(body, Faction.MONSTER_HORDE), body) == {("building:20000", RefusalPurpose.MEMBERSHIP): 7}


def test_the_door_refuses_and_the_project_ends_in_the_tick_the_refusal_is_written():
    body = _arrived()
    state = _state(body, Faction.MONSTER_HORDE)
    update = GuildJoinPhase.resolve(state, StateUpdate())
    ended = update.entity_updates[1].strategic.projects_add_or_update[0]
    assert update.guild_updates == []
    assert (ended.status, ended.ended_by, ended.ended_tick) == (ProjectStatus.ABANDONED, ProjectEnd.WAY_CLOSED, 7)
    assert arrival_refusals(state, body)[("building:20000", RefusalPurpose.MEMBERSHIP)] == 7


def _scored(*places: KnownPlace):
    body = with_known_places(_body(), list(places), 8)
    return GuildJoinScorer().score(body, _state(body, Faction.HERO_GUILD))


def _known(**sign):
    return KnownPlace("building:20000", "guild_hall", (60.0, 50.0), 1, PlaceSign(**sign))


def test_the_scorer_sets_out_for_the_remembered_hall_and_position():
    score = _scored(_known(holder="hero_guild"))
    assert (score.target_id, score.target_pos) == ("20000", (60.0, 50.0)) and score.utility > 0


@pytest.mark.parametrize("places", [(), (_known(holder="monster_horde"),), (_known().with_refusal(RefusalPurpose.MEMBERSHIP, 6),)])
def test_no_known_hall_that_would_take_the_body_scores_zero(places):
    assert _scored(*places).utility == 0.0


def test_a_served_arrival_clears_the_membership_refusal_and_keeps_the_other_purposes():
    body = _arrived()
    state = _state(body, Faction.HERO_GUILD)
    place = KnownPlace("building:20000", "guild_hall", HALL.position, 1, PlaceSign(), refusals=(
        PlaceRefusal(RefusalPurpose.BED, 3), PlaceRefusal(RefusalPurpose.MEMBERSHIP, 4), PlaceRefusal(RefusalPurpose.TRADE_OR_WORK, 5)))
    known = with_known_places(body, [place], 8)
    after = with_refusals(known.cognition.memory.spatial, arrival_refusals(state, body)).known_places["building:20000"]
    assert [(r.purpose, r.tick) for r in after.refusals] == [(RefusalPurpose.BED, 3), (RefusalPurpose.TRADE_OR_WORK, 5)]
