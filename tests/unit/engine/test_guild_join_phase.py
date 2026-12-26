"""GuildJoinPhase and the ApplyPath that writes its updates (item 8 JOIN/C1; ORG-05; owner Q1 = A)."""
from __future__ import annotations

from dataclasses import replace

from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, BuildingState, GuildClosedBy, GuildMembership, GuildState
from src.core.strategic import GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectEnd, ProjectState, ProjectStatus
from src.core.update_models.combat import CombatUpdate
from src.core.updates import EntityUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.pipeline_phases.guild_join import GuildJoinPhase
from src.engine.pipeline_phases.guild_visit import GuildVisitPhase

HALL = BuildingState(id=20000, kind="guild_hall", position=(50.0, 50.0), hp=800, max_hp=800, functional=True)
TOWN_HALL = BuildingState(id=20001, kind="town_hall", position=(50.0, 50.0), hp=500, max_hp=500, functional=True)


def _join_project(target: str = "20000") -> ProjectState:
    obj = ObjectiveState(id="join_obj", kind=ObjectiveKind.REACH_LOCATION, target=target, target_position=(50.0, 50.0), status=ObjectiveStatus.ACTIVE)
    return ProjectState(id="proj_join", kind=GoalKind.GUILD_JOIN, status=ProjectStatus.ACTIVE, objectives=[obj], active_objective_id="join_obj", score=25.0)


def _joiner(eid: int = 1, pos=(50.0, 50.0), occupation: str = "hero", project: ProjectState | None = None, kind: str = "human"):
    builder = V2EntityBuilder(eid).kind(kind).identity(occupation=occupation).location(*pos)
    if project is not None:
        builder = builder.strategic(projects={project.id: project}, current_project_id=project.id, current_objective_id="join_obj")
    return builder.build()


def _state(entities, *, guild: GuildState | None = None, buildings=None, flags=None, tick: int = 7) -> AuthoritativeState:
    guilds = {"guild_hall": guild or GuildState(guild_id="guild_hall", building_ids=(20000,))}
    return AuthoritativeState(tick=tick, seed=1, entities={e.id: e for e in entities}, buildings=buildings or {20000: HALL}, guilds=guilds, feature_flags=flags or {})


def _applied(state: AuthoritativeState, update: StateUpdate) -> AuthoritativeState:
    return ApplyPath.apply_generation(state, update, next_tick=state.tick + 1)


def test_join_at_the_guild_hall_opens_one_membership():
    state = _state([_joiner(project=_join_project())])
    update = GuildJoinPhase.resolve(state, StateUpdate())
    assert [(u.guild_id, u.join_entity_ids, u.tick) for u in update.guild_updates] == [("guild_hall", (1,), 7)]
    assert update.entity_updates[1].strategic.current_project_id_set == "", "the project is completed, never left orphaned"
    assert update.entity_updates[1].strategic.projects_add_or_update[0].status == ProjectStatus.COMPLETED
    records = _applied(state, update).guilds["guild_hall"].memberships
    assert records == (GuildMembership(entity_id=1, joined_tick=7),)


def test_join_needs_the_hall_not_the_town_hall():
    state = _state([_joiner(project=_join_project(target="20001"))], buildings={20000: HALL, 20001: TOWN_HALL})
    update = GuildJoinPhase.resolve(state, StateUpdate())
    assert update.guild_updates == [] and update.entity_updates == {}


def test_a_body_that_keeps_no_coin_is_refused_at_the_door():
    state = _state([_joiner(project=_join_project(), kind="hero")])  # a body kind with no species keeps no coin
    update = GuildJoinPhase.resolve(state, StateUpdate())
    ended = update.entity_updates[1].strategic.projects_add_or_update[0]
    assert update.guild_updates == []
    assert (ended.status, ended.ended_by) == (ProjectStatus.ABANDONED, ProjectEnd.WAY_CLOSED)


def test_a_body_still_walking_joins_nothing():
    state = _state([_joiner(pos=(0.0, 0.0), project=_join_project())])
    assert GuildJoinPhase.resolve(state, StateUpdate()).guild_updates == []


def test_join_works_with_the_quest_flag_off():
    flags = {"ENABLE_GUILD_QUEST_GENERATION": "OFF"}
    state = _state([_joiner(project=_join_project())], flags=flags)
    assert GuildJoinPhase.resolve(state, StateUpdate()).guild_updates[0].join_entity_ids == (1,)
    assert GuildVisitPhase.resolve(state, StateUpdate()).entity_updates == {}, "the quest visit stays dormant"


def test_a_world_without_a_guild_does_nothing():
    state = replace(_state([_joiner(project=_join_project())]), guilds={})
    update = StateUpdate()
    assert GuildJoinPhase.resolve(state, update) is update


def test_second_join_while_open_is_refused():
    held = GuildState(guild_id="guild_hall", building_ids=(20000,), memberships=(GuildMembership(entity_id=1, joined_tick=3),))
    state = _state([_joiner(project=_join_project())], guild=held)
    after = _applied(state, GuildJoinPhase.resolve(state, StateUpdate())).guilds["guild_hall"]
    assert [m.joined_tick for m in after.memberships] == [3], "still one open record, the first"


def test_a_join_by_a_body_that_dies_this_tick_is_refused():
    state = _state([_joiner(project=_join_project())])
    dying = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, combat=CombatUpdate(alive_set=False))})
    update = GuildJoinPhase.resolve(state, dying)
    assert update.guild_updates == []


def test_leave_closes_with_left():
    held = GuildState(guild_id="guild_hall", building_ids=(20000,), memberships=(GuildMembership(entity_id=1, joined_tick=3),))
    state = _state([_joiner(occupation="citizen")], guild=held)  # its occupation no longer declares this guild
    update = GuildJoinPhase.resolve(state, StateUpdate())
    assert update.guild_updates[0].leave_entity_ids == (1,)
    closed = _applied(state, update).guilds["guild_hall"].memberships[0]
    assert (closed.left_tick, closed.closed_by) == (7, GuildClosedBy.LEFT)


def test_a_later_join_after_a_leave_is_a_new_record():
    held = GuildState(guild_id="guild_hall", building_ids=(20000,), memberships=(GuildMembership(entity_id=1, joined_tick=3, left_tick=5, closed_by=GuildClosedBy.LEFT),))
    state = _state([_joiner(project=_join_project())], guild=held)
    records = _applied(state, GuildJoinPhase.resolve(state, StateUpdate())).guilds["guild_hall"].memberships
    assert [(m.joined_tick, m.closed_by) for m in records] == [(3, GuildClosedBy.LEFT), (7, None)]


def test_death_closes_in_the_death_tick():
    held = GuildState(guild_id="guild_hall", building_ids=(20000,), memberships=(GuildMembership(entity_id=1, joined_tick=3),))
    state = _state([_joiner()], guild=held)
    dying = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, combat=CombatUpdate(alive_set=False))})
    update = GuildJoinPhase.resolve(state, dying)
    assert update.guild_updates[0].death_entity_ids == (1,)
    closed = _applied(state, update).guilds["guild_hall"].memberships[0]
    assert (closed.left_tick, closed.closed_by) == (7, GuildClosedBy.DEATH)


def test_a_member_dead_in_the_state_is_closed_even_without_a_typed_death_update():
    held = GuildState(guild_id="guild_hall", building_ids=(20000,), memberships=(GuildMembership(entity_id=1, joined_tick=3),))
    body = _joiner()
    state = _state([replace(body, combat=replace(body.combat, alive=False, hp=0))], guild=held)
    assert GuildJoinPhase.resolve(state, StateUpdate()).guild_updates[0].death_entity_ids == (1,)


def test_the_same_tick_order_is_joins_then_leaves_then_deaths():
    held = GuildState(guild_id="guild_hall", building_ids=(20000,), memberships=(GuildMembership(entity_id=1, joined_tick=3),))
    state = _state([_joiner()], guild=held)
    from src.core.update_models.world import GuildUpdate
    both = StateUpdate(guild_updates=[GuildUpdate(guild_id="guild_hall", tick=7, join_entity_ids=(1,), leave_entity_ids=(1,))])
    records = _applied(state, both).guilds["guild_hall"].memberships
    assert [(m.joined_tick, m.closed_by) for m in records] == [(3, GuildClosedBy.LEFT)], "the join is refused (open record), then the leave closes it"
