"""The ``town_council_counts`` spy of the item 8 stage 8d kit: fights per class pair, coin, orc service, region owners, hunger and births, counted alike on both arms.

One wrapper on ``ApplyPath.apply_generation`` reads (prior, update, new state). Nothing here writes the kernel or the state; ``serves()`` runs on a shallow copy
of the state, because the region lookup it uses stores an index cache on the object it is given.

Classes, read from the body: ``trio`` = occupation hero; ``town`` = faction town_council and not hero; ``orc`` = orc_clan; ``lizardfolk`` = swamp_tribe; any
other body keeps its faction id.

A STRIKE is an entity update that carries ``combat.attacker_id`` (hit or miss; a REJECTED outcome is counted apart). A FIGHT is the strikes between the same two
bodies with no quiet gap of ``FIGHT_GAP`` ticks or more; its first striker is the attacker of its first tick, ``mutual`` when both struck on that tick. Distance
is Manhattan, on the positions before the tick's apply. ``target distance`` is the distance on the first tick of the unbroken run in which the first striker's
active objective already named the other body (None when it never did).

COIN is summed here, not read from ``total_coin``: purses of bodies (alive or dead), buildings, corpses, ground items, home storage, and the treasuries. The only
declared mints are the purses of added bodies and buildings; there is no declared sink, so residual = change of the sum - mints.
"""
import copy
from collections import Counter

NAME = "town_council_counts"
KIND = "patch"
PATCH_TARGETS = ("src.engine.apply.ApplyPath.apply_generation",)
MIN_CALLS = 1
EXEMPT_WORLDS = {}

FIGHT_GAP = 20
SERVE_EVERY = 100
PRESSING = 57
STARVING = 95
OLD_KEY = "faction_hero_guild_gold"
MAX_EXAMPLES = 10
_FACTION_CLASS = {"town_council": "town", "orc_clan": "orc", "swamp_tribe": "lizardfolk"}


def body_class(entity):
    from src.content_semantics.faction import get_faction_id_str

    if entity.identity.occupation == "hero":
        return "trio"
    faction = get_faction_id_str(entity)
    return _FACTION_CLASS.get(faction, faction)


def coin_places(state):
    """Every place coin can lie, by place. Pure read."""
    from src.core.treasury import treasury_keys

    keys = treasury_keys()
    return {
        "bodies": sum(e.inventory.gold for e in state.entities.values()),
        "buildings": sum(b.inventory.gold for b in state.buildings.values()),
        "corpses": sum(c.gold for c in (state.corpses or {}).values()),
        "ground": sum(g.gold for g in (state.ground_items or {}).values()),
        "home_storage": sum(i.gold for i in (state.home_storage or {}).values()),
        "treasuries": sum(v for k, v in state.global_resources.items() if k in keys),
    }


def _name(value):
    return str(getattr(value, "name", getattr(value, "value", value)))


def _distance(a, b):
    pa, pb = a.navigation.position, b.navigation.position
    return round(abs(pa[0] - pb[0]) + abs(pa[1] - pb[1]), 3)


def _target_of(entity):
    """The body the active objective names, or None."""
    strategic = entity.strategic
    project = strategic.projects.get(strategic.current_project_id)
    if project is None:
        return None
    objective_id = getattr(strategic, "current_objective_id", None) or getattr(project, "active_objective_id", None)
    for objective in project.objectives:
        if objective.id == objective_id:
            return getattr(objective, "target_entity_id", None)
    return None


class _Hooks:
    def __init__(self):
        self.t0 = None
        self.classes = {}  # body id -> class, kept after the body is gone
        self.strikes = []  # (tick, attacker, victim, hit, kill, distance)
        self.rejected = 0
        self.targeting = {}  # (body, target) -> (first tick of the unbroken run, distance then, last tick)
        self.target_at_strike = {}  # index into strikes -> distance when targeting began
        self.deaths = Counter()
        self.coin = {"mints": 0, "residual_ticks": 0, "residual_sum": 0, "gap_ticks": 0, "gap_sum": 0, "examples": []}
        self.old_key = {"rise": 0, "fall": 0, "ticks_in_update": 0}
        self.last_total = None
        self.last_coin = None
        self.orc_intents = Counter()
        self.orc_serves = Counter()
        self.regions = []
        self.sovereignty = []
        self.hunger = {}  # class -> [samples, pressing, starving]
        self.adds = Counter()
        self.ticks_seen = 0
        self._people = {}

    def _class(self, entity):
        found = self.classes.get(entity.id)
        if found is None:
            found = self.classes[entity.id] = body_class(entity)
        return found

    def _person(self, entity):
        found = self._people.get(entity.id)
        if found is None:
            from src.ai.goals.kind_group import is_person

            found = self._people[entity.id] = is_person(entity)
        return found

    def on_call(self, ctx, target, args, kwargs, result):
        prior = args[0] if args else kwargs["prior_state"]
        update = args[1] if len(args) > 1 else kwargs["update"]
        new = result
        if self.t0 is None:
            self._start(prior)
        self._strikes(prior, new, update)
        self._deaths(prior, new)
        self._coin(prior, new, update)
        self._orc_intents(new, update)
        self._regions(prior, new, update)
        self._adds(update)

    def _start(self, state):
        from src.core.treasury import treasury_keys

        keys = treasury_keys()
        places = coin_places(state)
        self.t0 = {
            "classes": dict(Counter(self._class(e) for e in state.entities.values())),
            "coin": places,
            "total_coin": sum(places.values()),
            "treasuries": {k: v for k, v in sorted(state.global_resources.items()) if k in keys},
            "region_owners": {rid: region.owner_faction_id for rid, region in sorted(state.regions.items())},
            "coin_item_stacks": sum(1 for e in state.entities.values() for s in e.inventory.items if s.item_id in ("gold", "gold_coin")),
        }

    def _strikes(self, prior, new, update):
        for victim_id, entity_update in (update.entity_updates or {}).items():
            combat = entity_update.combat
            attacker_id = getattr(combat, "attacker_id", None)
            if attacker_id is None:
                continue
            attacker, victim = prior.entities.get(attacker_id), prior.entities.get(victim_id)
            if attacker is None or victim is None:
                continue
            if combat.outcome_kind == "REJECTED":
                self.rejected += 1
                continue
            self._class(attacker), self._class(victim)
            seen = self.targeting.get((attacker_id, victim_id))
            if seen is not None and seen[2] >= new.tick - FIGHT_GAP:
                self.target_at_strike[len(self.strikes)] = seen[1]
            self.strikes.append((new.tick, attacker_id, victim_id, combat.hp_delta < 0, combat.outcome_kind == "KILL", _distance(attacker, victim)))

    def _deaths(self, prior, new):
        from src.observability.lifecycle_payloads import death_cause_name

        for eid, entity in new.entities.items():
            before = prior.entities.get(eid)
            if before is None or not before.combat.alive or entity.combat.alive:
                continue
            record = getattr(entity.lifecycle, "death_record", None)
            killer_id = getattr(record, "last_attacker_id", None)
            killer = prior.entities.get(killer_id) if killer_id is not None else None
            killer_class = self._class(killer) if killer is not None else self.classes.get(killer_id, "none")
            self.deaths[f"{self._class(entity)}|{entity.kind}|{death_cause_name(entity.lifecycle)}|{killer_class}"] += 1

    def _coin(self, prior, new, update):
        before = sum(coin_places(prior).values()) if prior is not self.last_coin else self.last_total
        if self.last_total is not None and before != self.last_total:
            self.coin["gap_ticks"] += 1
            self.coin["gap_sum"] += before - self.last_total
        total = sum(coin_places(new).values())
        mints = sum(e.inventory.gold for e in (update.entities_add or [])) + sum(b.inventory.gold for b in (getattr(update, "buildings_add", None) or []))
        residual = total - before - mints
        self.coin["mints"] += mints
        if abs(residual) > 1e-6:
            self.coin["residual_ticks"] += 1
            self.coin["residual_sum"] += residual
            if len(self.coin["examples"]) < MAX_EXAMPLES:
                self.coin["examples"].append([new.tick, residual])
        self.last_total, self.last_coin = total, new
        moved = new.global_resources.get(OLD_KEY, 0.0) - prior.global_resources.get(OLD_KEY, 0.0)
        self.old_key["rise" if moved > 0 else "fall"] += abs(moved)
        self.old_key["ticks_in_update"] += bool((update.resource_updates or {}).get(OLD_KEY))

    def _orc_intents(self, new, update):
        for eid, entity_update in (update.entity_updates or {}).items():
            entity = new.entities.get(eid)
            if entity is None or self._class(entity) != "orc":
                continue
            for r in entity_update.intent_results or []:
                self.orc_intents[f"{r.source_kind}|{'accepted' if r.accepted else 'rejected'}"] += 1

    def _regions(self, prior, new, update):
        for rid, region in new.regions.items():
            before = prior.regions.get(rid)
            if before is not None and before.owner_faction_id != region.owner_faction_id:
                self.regions.append([new.tick, rid, before.owner_faction_id, region.owner_faction_id])
        for event in update.world_events_add or []:
            if _name(event.category) == "SOVEREIGNTY_SHIFT":
                self.sovereignty.append([new.tick, str(getattr(event, "subject", "")), str(getattr(event, "region_id", ""))])

    def _adds(self, update):
        from src.ai.goals.kind_group import kind_group

        sources = update.entity_spawn_sources or {}
        for entity in update.entities_add or []:
            source = sources.get(entity.id)
            self.adds[f"{_name(source.kind) if source is not None else 'UNSOURCED'}|{kind_group(entity)}"] += 1

    def on_tick(self, ctx, tick):
        state = ctx.kernel.state
        self.ticks_seen += 1
        alive = [e for e in state.entities.values() if e.combat.alive]
        for entity in alive:
            if self._person(entity):
                row = self.hunger.setdefault(self._class(entity), [0, 0, 0])
                hunger = entity.biological.hunger
                row[0] += 1
                row[1] += hunger >= PRESSING
                row[2] += hunger >= STARVING
            target_id = _target_of(entity)
            other = state.entities.get(target_id) if target_id is not None else None
            if other is None:
                continue
            key = (entity.id, target_id)
            seen = self.targeting.get(key)
            if seen is None or seen[2] < tick - 1:
                seen = (tick, _distance(entity, other))
            self.targeting[key] = (seen[0], seen[1], tick)
        if tick % SERVE_EVERY == 0:
            self._serves(state, [e for e in alive if self._class(e) == "orc"])

    def _serves(self, state, orcs):
        from src.engine.serves import serves
        from src.engine.spatial_query import SpatialQueryService

        view = copy.copy(state)
        for building in view.buildings.values():
            region = SpatialQueryService.get_region_at(view, building.position)
            if not building.functional or region is None or region.owner_faction_id is None:
                continue
            for orc in orcs:
                self.orc_serves["served" if serves(view, orc, building) else "refused"] += 1

    def on_end(self, ctx):
        return []

    def fights(self):
        by_pair = {}
        for index, row in enumerate(self.strikes):
            by_pair.setdefault(tuple(sorted(row[1:3])), []).append((index, row))
        fights = []
        for rows in by_pair.values():
            last = None
            current = None
            for index, (tick, attacker, victim, _hit, _kill, distance) in rows:
                if last is None or tick - last >= FIGHT_GAP:
                    pair = "|".join(sorted((self.classes[attacker], self.classes[victim])))
                    current = {"pair": pair, "tick": tick, "first": self.classes[attacker], "first_id": attacker, "distance": distance,
                               "target_distance": self.target_at_strike.get(index)}
                    fights.append(current)
                elif tick == current["tick"] and attacker != current["first_id"]:
                    current["first"] = "mutual"
                last = tick
        for fight in fights:
            del fight["first_id"]
        return sorted(fights, key=lambda f: (f["tick"], f["pair"]))

    def records(self):
        strikes = {}
        for _tick, attacker, victim, hit, kill, _distance_then in self.strikes:
            row = strikes.setdefault(f"{self.classes[attacker]}>{self.classes[victim]}", [0, 0, 0])
            row[0] += 1
            row[1] += hit
            row[2] += kill
        return {
            "t0": self.t0, "ticks_seen": self.ticks_seen, "strikes": strikes, "rejected_strikes": self.rejected, "fights": self.fights(),
            "deaths": dict(self.deaths), "coin": {**self.coin, "end_total": self.last_total}, "old_key": self.old_key,
            "orc_intents": dict(self.orc_intents), "orc_serves": dict(self.orc_serves), "region_changes": self.regions, "sovereignty": self.sovereignty,
            "hunger": self.hunger, "adds": dict(self.adds),
        }


def make_hooks():
    return _Hooks()
