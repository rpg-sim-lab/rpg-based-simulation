"""GuildJoinScorer: the want to join the guild an occupation declares (item 8 JOIN; owner Q1 = A)."""
from __future__ import annotations

from src.ai.goals import GoalRegistry
from src.ai.goals.guild_join_scorer import GuildJoinScorer
from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.core.cognition import KnownPlace, PlaceSign
from src.core.state import AuthoritativeState, BuildingState, GuildMembership, GuildState
from src.core.strategic import GoalKind
from src.engine.known_places import with_known_places

HALL = BuildingState(id=20000, kind="guild_hall", position=(50.0, 50.0), hp=800, max_hp=800, functional=True)
TOWN_HALL = BuildingState(id=20001, kind="town_hall", position=(5.0, 5.0), hp=500, max_hp=500, functional=True)


def _state(entity, guilds=None, buildings=None):
    held = {"guild_hall": GuildState(guild_id="guild_hall", building_ids=(20000,))} if guilds is None else guilds
    return AuthoritativeState(tick=3, seed=1, entities={entity.id: entity}, buildings=buildings or {20000: HALL, 20001: TOWN_HALL}, guilds=held)


def _body(occupation="hero"):
    body = V2EntityBuilder(1).kind("human").identity(occupation=occupation).location(10.0, 10.0).build()
    hall = KnownPlace(f"building:{HALL.id}", HALL.kind, HALL.position, 1, PlaceSign())
    return with_known_places(body, [hall], perception_settings().known_places_per_kind)


def test_the_scorer_is_registered_under_its_own_goal_kind():
    assert isinstance(GoalRegistry._scorers[GoalKind.GUILD_JOIN], GuildJoinScorer)


def test_an_adventurer_family_occupation_is_drawn_to_the_hall_its_role_declares():
    body = _body("hero")
    score = GuildJoinScorer().score(body, _state(body))
    assert (score.kind, score.target_id, score.target_pos) == (GoalKind.GUILD_JOIN, "20000", HALL.position) and score.utility > 0


def test_every_adventurer_family_occupation_declares_the_hall():
    for kind in ("hero", "mage", "hunter", "shaman"):
        body = _body(kind)
        assert GuildJoinScorer().score(body, _state(body)).utility > 0, kind


def test_an_occupation_that_declares_no_guild_scores_zero():
    body = _body("citizen")
    assert GuildJoinScorer().score(body, _state(body)).utility == 0.0


def test_a_world_without_a_guild_scores_zero():
    body = _body("hero")
    assert GuildJoinScorer().score(body, _state(body, guilds={})).utility == 0.0


def test_an_open_record_in_that_guild_scores_zero_and_a_closed_one_does_not():
    body = _body("hero")
    open_rec = {"guild_hall": GuildState(guild_id="guild_hall", building_ids=(20000,), memberships=(GuildMembership(entity_id=1, joined_tick=1),))}
    assert GuildJoinScorer().score(body, _state(body, guilds=open_rec)).utility == 0.0
    closed = {"guild_hall": GuildState(guild_id="guild_hall", building_ids=(20000,), memberships=(GuildMembership(entity_id=1, joined_tick=1, left_tick=2, closed_by=None),))}
    assert GuildJoinScorer().score(body, _state(body, guilds=closed)).utility > 0


def test_a_body_that_remembers_no_hall_scores_zero_although_one_stands():
    body = V2EntityBuilder(1).kind("human").identity(occupation="hero").location(10.0, 10.0).build()
    assert GuildJoinScorer().score(body, _state(body)).utility == 0.0


def test_join_decision_is_read_only():
    body = _body("hero")
    state = _state(body)
    before = state.fingerprint()
    GuildJoinScorer().score(body, state)
    assert state.fingerprint() == before
