"""Guild join, leave and close-at-death phase (item 8 JOIN; ORG-05)."""
from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Dict, List, Optional

from src.content.guild_affinity import guild_affinity_of
from src.core.strategic import GoalKind, ObjectiveStatus, ProjectStatus
from src.core.update_models.world import GuildUpdate
from src.core.updates import EntityUpdate, StrategicUpdate

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.core.updates import StateUpdate

_JOIN_REACH = 1.0  # a body within this walking distance of the hall has arrived (the reach guild_visit uses)


class GuildJoinPhase:
    """Joining, leaving and closing at death for guild membership (item 8 JOIN; ORG-05). The only producer of GuildUpdates; ApplyPath is the only writer.

    Unflagged: it is not the quest visit. the flagged quest visit (``GuildVisitPhase``, ``town_hall``) is untouched, and this phase never calls it or the quest-visit action.

    - Join: a body with an ACTIVE ``guild_join`` project, within reach of a hall of a guild, stages a join and completes the project the way ``guild_visit`` does (never clears it).
    - Leave: a living member whose occupation no longer declares this guild leaves. Leaving needs no permission (ORG-05); live traffic starts when 8c lets an adventurer lose its occupation.
    - Death: every open record of a body that is dead in the state, or whose update sets ``alive_set`` False this tick, closes in the death tick (the clan's ``is_alive`` pattern).
    """

    @staticmethod
    def resolve(state: "AuthoritativeState", update: "StateUpdate") -> "StateUpdate":
        """Stage the join, leave and death-close GuildUpdates for this tick; the update is returned unchanged when the world has no guild."""
        if not state.guilds:
            return update
        joins, completions = GuildJoinPhase._arrivals(state, update)
        leaves: Dict[str, List[int]] = {}
        deaths: Dict[str, List[int]] = {}
        for guild_id, guild in state.guilds.items():
            for member_id in guild.open_member_ids():
                entity = state.entities.get(member_id)
                if entity is None or GuildJoinPhase._dies_this_tick(entity, update):
                    deaths.setdefault(guild_id, []).append(member_id)
                elif guild_affinity_of(entity.identity.occupation) != guild_id:
                    leaves.setdefault(guild_id, []).append(member_id)
        staged = [
            GuildUpdate(guild_id=gid, tick=state.tick, join_entity_ids=tuple(sorted(joins.get(gid, ()))), leave_entity_ids=tuple(sorted(leaves.get(gid, ()))), death_entity_ids=tuple(sorted(deaths.get(gid, ()))))
            for gid in sorted({*joins, *leaves, *deaths})
        ]
        if not staged and not completions:
            return update
        entity_updates = dict(update.entity_updates)
        for eid, completion in completions.items():
            existing = entity_updates.get(eid)
            entity_updates[eid] = existing.merge(completion) if existing else completion
        return replace(update, entity_updates=entity_updates, guild_updates=[*update.guild_updates, *staged])

    @staticmethod
    def _dies_this_tick(entity: "EntityState", update: "StateUpdate") -> bool:
        """True when the body is already dead in the state or this tick's update sets it dead."""
        staged = update.entity_updates.get(entity.id)
        return not entity.combat.alive or (staged is not None and staged.combat is not None and staged.combat.alive_set is False)

    @staticmethod
    def _arrivals(state: "AuthoritativeState", update: "StateUpdate") -> "tuple[Dict[str, List[int]], Dict[int, EntityUpdate]]":
        """The joins staged by bodies that reached their hall, and the update that completes each one's project."""
        joins: Dict[str, List[int]] = {}
        completions: Dict[int, EntityUpdate] = {}
        for eid, entity in state.entities.items():
            hall_kind = GuildJoinPhase._hall_reached(state, entity)
            if hall_kind is None or GuildJoinPhase._dies_this_tick(entity, update):
                continue
            project_id = entity.strategic.current_project_id
            if project_id is None:
                continue
            project = entity.strategic.projects[project_id]
            obj = next(o for o in project.objectives if o.id == project.active_objective_id)
            joins.setdefault(hall_kind, []).append(eid)
            completions[eid] = EntityUpdate(
                entity_id=eid,
                strategic=StrategicUpdate(
                    projects_add_or_update=[replace(project, objectives=[replace(obj, status=ObjectiveStatus.RESOLVED)], status=ProjectStatus.COMPLETED)],
                    current_project_id_set="",
                    current_objective_id_set="",
                ),
            )
        return joins, completions

    @staticmethod
    def _hall_reached(state: "AuthoritativeState", entity: "EntityState") -> Optional[str]:
        """The guild id of the hall a living body with an ACTIVE guild_join project stands at, or None."""
        if not entity.lifecycle.active or not entity.combat.alive:
            return None
        strat = entity.strategic
        project = strat.projects.get(strat.current_project_id) if strat.current_project_id else None
        if project is None or project.kind != GoalKind.GUILD_JOIN or project.status != ProjectStatus.ACTIVE:
            return None
        obj = next((o for o in project.objectives if o.id == project.active_objective_id), None)
        if obj is None or obj.status != ObjectiveStatus.ACTIVE or not obj.target:
            return None
        try:
            hall = state.buildings.get(int(obj.target))
        except (TypeError, ValueError):
            return None
        if hall is None or hall.id not in getattr(state.guilds.get(hall.kind), "building_ids", ()):
            return None
        reach = abs(entity.navigation.position[0] - hall.position[0]) + abs(entity.navigation.position[1] - hall.position[1])
        return hall.kind if reach <= _JOIN_REACH else None
