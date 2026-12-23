"""Per eligible body: joins, guild_join give-ups and give-up project ends, quest visits around the join, capacity refusals of a winning join. Reads only."""
NAME = "guild_join_counts"
KIND = "patch"
_INTEL = "src.systems.strategic_systems.intelligence."
PATCH_TARGETS = (
    _INTEL + "route_live_record",
    _INTEL + "has_project_capacity",
    "src.town.guild.GuildAction.visit",
    "src.systems.strategic_systems.blocker_lifecycle.navigation_experience_update",
)
MIN_CALLS = 1
EXEMPT_WORLDS = {}


def _value(kind):
    return str(getattr(kind, "value", kind))


class _Hooks:
    def __init__(self):
        self.bodies = {}
        self.target_calls = {t.rsplit(".", 1)[1]: 0 for t in PATCH_TARGETS}
        self.visits_all = []  # [tick, eid, returned_update] of every body, eligible or not
        self.routed = None  # (eid, goal kind) of the last routed winner: the capacity gate call carries no entity
        self.giveups = []  # [tick, eid] of every give-up record a guild_join project filed
        self.refused = []  # [tick, eid] of every guild_join win the capacity gate refused
        self.ends = {}  # (eid, project id) -> [tick, kind] of a DESTINATION_GIVEN_UP end

    def on_call(self, ctx, target, args, kwargs, result):
        name = target.rsplit(".", 1)[1]
        self.target_calls[name] += 1
        tick = ctx.kernel.state.tick
        if name == "route_live_record":
            self.routed = (args[0].id, _value(args[1].kind), bool(result.existing))
        elif name == "has_project_capacity":
            if not result and self.routed and self.routed[1] == "guild_join" and not self.routed[2]:
                self.refused.append([tick, self.routed[0]])
            self.routed = None
        elif name == "visit":
            self.visits_all.append([tick, args[0].id, result is not None])
        else:
            entity, at, project_id = args[0], args[1], args[2]
            project = entity.strategic.projects.get(project_id)
            if project is not None and _value(project.kind) == "guild_join":
                self.giveups.extend([at, entity.id] for _ in entity.navigation.giveup_records)

    def on_tick(self, ctx, tick):
        from src.content.guild_affinity import guild_affinity_of

        for eid, e in ctx.kernel.state.entities.items():
            guild = guild_affinity_of(e.identity.occupation)
            body = self.bodies.get(eid)
            if body is None:
                if guild is None:
                    continue
                body = self.bodies[eid] = {"guild": guild, "first_tick": tick, "last_alive_tick": None, "last_pos": None}
            if e.combat.alive and e.lifecycle.active:
                body["last_alive_tick"] = tick
                body["last_pos"] = [int(e.navigation.position[0]), int(e.navigation.position[1])]
            for pid, project in e.strategic.projects.items():
                if project.ended_by is not None and _value(project.ended_by) == "DESTINATION_GIVEN_UP":
                    self.ends.setdefault((eid, pid), [tick, _value(project.kind)])

    def on_end(self, ctx):
        from src.core.guild_state import guild_memberships_of
        from src.engine.spatial_query import SpatialQueryService

        state = ctx.kernel.state
        rows = []
        for eid, body in sorted(self.bodies.items()):
            joins = sorted([m.joined_tick, gid] for gid, m in guild_memberships_of(state.guilds, eid, open_only=False))
            joined = joins[0][0] if joins else None
            visits = [t for t, who, _ in self.visits_all if who == eid]
            before = [t for t in visits if joined is None or t < joined]
            after = [t for t in visits if joined is not None and t >= joined]
            first, last = body["first_tick"], body["last_alive_tick"]
            alive_before = 0 if last is None else max(0, (last if joined is None else min(joined, last)) - first + 1)
            alive_after = 0 if last is None or joined is None else max(0, last - joined + 1)
            hall_distance = None
            if joined is None and body["last_pos"] is not None:
                pos = body["last_pos"]
                hall = SpatialQueryService.nearest_building(state, tuple(pos), body["guild"])
                hall_distance = None if hall is None else abs(hall.position[0] - pos[0]) + abs(hall.position[1] - pos[1])
            rows.append({
                "eid": eid, "guild": body["guild"], "first_tick": first, "last_alive_tick": last, "joins": joins,
                "giveups": [t for t, who in self.giveups if who == eid],
                "destination_given_up": sorted([t, kind] for (who, _), (t, kind) in self.ends.items() if who == eid),
                "visits_before": len(before), "visits_after": len(after),
                "per_1000_before": round(1000 * len(before) / alive_before, 3) if alive_before else None,
                "per_1000_after": round(1000 * len(after) / alive_after, 3) if alive_after else None,
                "capacity_refused_joins": [t for t, who in self.refused if who == eid],
                "final_hall_distance_if_never_joined": hall_distance,
            })
        self.rows = rows
        return rows

    def records(self):
        return {"bodies": getattr(self, "rows", []), "target_calls": self.target_calls, "visits_all_bodies": len(self.visits_all)}


def make_hooks():
    return _Hooks()
