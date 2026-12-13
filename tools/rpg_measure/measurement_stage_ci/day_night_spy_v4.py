"""Day/night signals (TCK-20261109-M1-ACTIVITY-PERIOD; rpg-implementer; NOT RUN by its author). v2 adds, report only, one row per human death (tick, world hour, typed cause, killer kind, asleep and current project on the last living tick) and the number of living humans at the end of each day. v3 adds, report only: per death row the death position and its distance to state.town_center, the victim's faction, and of the killer (as it stood before the death tick) its faction,
current project, position, distance to town_center, spawn region (the region it first stood in) and distance to that region's centroid, and its recover/town-return objective's target position; and per species the living body-ticks on
day 0 hours 00-08, with those within 10 tiles of town_center and those inside a town region. All distances are Manhattan tiles. Runs the hunger kit spy (739b23a5, hunger rows, deaths by cause, final hash) UNCHANGED and adds
read-only counts from each applied tick, PER WORLD DAY (world_time // 2400), written to <out>.dn.json. A body's kind is read with species_of() (M1 rule). Sleep is read from the body's TASK (is_asleep), never its project. Per species: sleep ticks, those inside the fixed clock window
(night kinds 08-18h, the others 20-06h), body-ticks, sleep episodes (longest; main sleep start per day), collapses (and by hour of day), deaths while asleep by cause, WORK ticks 22-04h, ticks by
current project kind, wolf hunts that end without a meal, collapses within 20 ticks of a hit taken asleep. Also the length of every sleep during which the body was at hunger 95+ on any tick (report only, to see a nap loop); a sleep still open at
the end of the run is counted apart.
Usage (same argv as hunger_spy.py): PYTHONPATH=<tree> python -B day_night_spy_v1.py <world> <seed> <ticks> <out.json> <PLAIN|full_hash>"""
import importlib.util
import json
import os
import sys
from collections import Counter

K = os.environ["MEASURE_KIT_DIR"]  # v4: the only change from v3 (5781acbf); the directory that holds hunger_spy.py and its config
NIGHT_KINDS = frozenset({"goblin", "wolf", "spider", "undead", "troll"})  # a measurement constant: the base tree has no active_peak_hour to read
AFTER_HIT, FED_AFTER = 20, 50
N = {}          # "species/day" -> Counter
HOURS = {}      # "species/day" -> Counter(collapse hour)
STARTS = {}     # "eid/day" -> [length, start tod, species]: the longest sleep that began that day
BODIES = {}     # "eid/day" -> [species, sleep ticks, in the window, ever starving]
OPEN, HIT_ASLEEP, HUNTS, CLOSED_HUNTS = {}, {}, {}, []
ERR = {"errors": 0, "texts": []}
STARVING_OPEN, STARVING_SLEEPS, OPEN_AT_END = set(), {}, Counter()
LAST_TICK = [-1]
PRIOR_AT_DEATH = {}   # human eid -> the state before the tick it died on
PENDING = {}          # human eid -> death row waiting for its DeathRecord (the lifecycle resolver may write it a tick later)
HUMAN_DEATHS = []
HUMANS_LIVING = {}    # day -> living humans after the day's last applied tick
SPAWN_REGION = {}     # eid -> region id it first stood in (None outside every region)
NEAR_TOWN = {}        # species -> Counter: body_ticks, within_10, in_town_region, on day 0 hours 00-08
TOWN = {}             # town_center of the world, as read
NEAR_TILES, EARLY_END = 10, 800


def counts(species, day):
    return N.setdefault(f"{species}/{day}", Counter())


def close_episode(eid, tick, at_end=False):
    start, start_wt, species = OPEN.pop(eid)  # an episode is counted on the day it began
    length = tick - start
    if eid in STARVING_OPEN:
        STARVING_OPEN.discard(eid)
        if at_end:
            OPEN_AT_END[species] += 1
        else:
            STARVING_SLEEPS.setdefault(species, []).append(length)
    c = counts(species, start_wt // 2400)
    c["episodes"] += 1
    c["longest_sleep"] = max(c["longest_sleep"], length)
    key = f"{eid}/{start_wt // 2400}"
    if key not in STARTS or length > STARTS[key][0]:
        STARTS[key] = [length, start_wt % 2400, species]


def project_kind(ent):
    strat = ent.strategic
    project = strat.projects.get(strat.current_project_id) if strat.current_project_id else None
    return "none" if project is None else str(getattr(project.kind, "value", project.kind)).lower()


def tiles(a, b):
    return round(abs(a[0] - b[0]) + abs(a[1] - b[1]), 1)


def region_of(state, pos):
    for rid, region in state.regions.items():  # resolved list order is the precedence order
        x0, y0, x1, y1 = region.bounds
        if x0 <= pos[0] <= x1 and y0 <= pos[1] <= y1:
            return rid
    return None


def killer_fields(prior, aid):
    from src.content_semantics.faction import get_faction_id_str

    killer = None if aid is None else prior.entities.get(aid)
    if killer is None:
        return {}
    pos = killer.navigation.position
    spawn = SPAWN_REGION.get(aid)
    centroid = None
    if spawn is not None:
        x0, y0, x1, y1 = prior.regions[spawn].bounds
        centroid = ((x0 + x1) / 2.0, (y0 + y1) / 2.0)
    strat = killer.strategic
    project = strat.projects.get(strat.current_project_id) if strat.current_project_id else None
    target = None
    if project is not None and project_kind(killer) in ("recover", "town_return"):
        obj = next((o for o in project.objectives if o.id == project.active_objective_id), None)
        tp = None if obj is None else getattr(obj, "target_position", None)
        target = None if tp is None else [float(tp[0]), float(tp[1])]
    return {"killer_eid": str(aid), "killer_faction": str(get_faction_id_str(killer)), "killer_project": project_kind(killer), "killer_pos": [float(pos[0]), float(pos[1])],
            "killer_to_town": tiles(pos, prior.town_center), "killer_spawn_region": spawn, "killer_to_spawn_centroid": None if centroid is None else tiles(pos, centroid),
            "killer_target": target, "killer_target_to_town": None if target is None else tiles(target, prior.town_center)}


def note_places(prior, new, fresh):
    from src.core.species import species_of

    if not TOWN:
        TOWN["center"] = [float(prior.town_center[0]), float(prior.town_center[1])]
    for eid, ent in prior.entities.items():
        if eid not in SPAWN_REGION:
            SPAWN_REGION[eid] = region_of(prior, ent.navigation.position)
    if not fresh or int(new.world_time) >= EARLY_END:
        return
    for ent in new.entities.values():
        if not ent.combat.alive:
            continue
        pos = ent.navigation.position
        c = NEAR_TOWN.setdefault(species_of(ent), Counter())
        c["body_ticks"] += 1
        c["within_10"] += int(tiles(pos, new.town_center) <= NEAR_TILES)
        rid = region_of(new, pos)
        c["in_town_region"] += int(rid is not None and str(new.regions[rid].kind).upper() == "TOWN")


def note_deaths(prior, new):
    from src.content_semantics.faction import get_faction_id_str
    from src.core.species import species_of
    from src.engine.sleep_debt import is_asleep

    tick, world_time = int(new.tick), int(new.world_time)
    for eid, before in prior.entities.items():
        if species_of(before) != "human" or not before.combat.alive:
            continue
        after = new.entities.get(eid)
        if after is None or not after.combat.alive:
            PENDING[eid] = {"eid": str(eid), "tick": tick, "day": world_time // 2400, "hour": (world_time % 2400) // 100, "asleep": bool(is_asleep(before)), "project": project_kind(before), "cause": None, "killer": None,
                            "faction": str(get_faction_id_str(before)), "pos": [float(before.navigation.position[0]), float(before.navigation.position[1])], "to_town": tiles(before.navigation.position, prior.town_center)}
            PRIOR_AT_DEATH[eid] = prior
    for eid in list(PENDING):
        ent = new.entities.get(eid)
        record = None if ent is None else ent.lifecycle.death_record
        if record is None:
            continue
        row = PENDING.pop(eid)
        row["cause"] = str(getattr(record.cause, "value", record.cause))
        aid = record.last_attacker_id
        killer = None if aid is None else (new.entities.get(aid) or prior.entities.get(aid))
        row["killer"] = "none" if aid is None else ("gone" if killer is None else str(species_of(killer)))
        row.update(killer_fields(PRIOR_AT_DEATH.pop(eid), aid))
        HUMAN_DEATHS.append(row)
    HUMANS_LIVING[world_time // 2400] = sum(1 for e in new.entities.values() if e.combat.alive and species_of(e) == "human")


def observe(prior, new):
    from src.core.species import species_of
    from src.engine.sleep_debt import is_asleep

    tick, tod, day = int(new.tick), int(new.world_time) % 2400, int(new.world_time) // 2400
    fresh = tick != LAST_TICK[0]
    LAST_TICK[0] = tick
    note_places(prior, new, fresh)
    note_deaths(prior, new)
    for eid, before in prior.entities.items():
        if before.combat.alive:
            after = new.entities.get(eid)
            if (after is None or not after.combat.alive) and is_asleep(before):
                species = species_of(before)
                if after is not None and after.combat.last_hit_tick == prior.tick:
                    cause = "hit"
                elif before.biological.hunger >= 95.0:
                    cause = "starvation"
                else:
                    cause = "other"
                counts(species, day)[f"died_asleep_{cause}"] += 1
    for eid, ent in new.entities.items():
        species = species_of(ent)
        c = counts(species, day)
        if not ent.combat.alive:
            if eid in OPEN:
                close_episode(eid, tick)
            continue
        before = prior.entities.get(eid)
        asleep = is_asleep(ent)
        was = before is not None and is_asleep(before)
        if before is not None and ent.combat.last_hit_tick != before.combat.last_hit_tick and was:
            HIT_ASLEEP[eid] = tick
        if asleep and ent.task.payload.get("collapse") and not (was and before.task.payload.get("collapse")):
            c["collapses"] += 1
            HOURS.setdefault(f"{species}/{day}", Counter())[tod // 100] += 1
            if tick - HIT_ASLEEP.get(eid, -10 ** 9) <= AFTER_HIT:
                c["collapses_after_hit"] += 1
        if before is not None and ent.biological.hunger < before.biological.hunger:
            if eid in HUNTS:
                HUNTS[eid]["fed"] = True
            for hunt in CLOSED_HUNTS:
                if hunt["eid"] == eid and tick - hunt["closed"] <= FED_AFTER:
                    hunt["fed"] = True
        strat = ent.strategic
        project = strat.projects.get(strat.current_project_id) if strat.current_project_id else None
        kind = "none" if project is None else str(getattr(project.kind, "value", project.kind)).lower()
        if species == "wolf":
            obj = None if project is None else next((o for o in project.objectives if o.id == project.active_objective_id), None)
            hunting = kind == "hunger" and obj is not None and obj.target_entity_id is not None
            held = HUNTS.get(eid)
            if held is not None and (not hunting or held["pid"] != project.id):
                CLOSED_HUNTS.append({**HUNTS.pop(eid), "eid": eid, "closed": tick, "day": day})
            if hunting and eid not in HUNTS:
                HUNTS[eid] = {"pid": project.id, "fed": False}
        if asleep and eid not in OPEN:
            OPEN[eid] = (tick, int(new.world_time), species)
        elif not asleep and eid in OPEN:
            close_episode(eid, tick)
        if asleep and ent.biological.hunger >= 95.0:
            STARVING_OPEN.add(eid)
        if fresh:
            c["body_ticks"] += 1
            c[f"project_{kind}"] += 1
            body = BODIES.setdefault(f"{eid}/{day}", [species, 0, 0, False])  # species, sleep ticks, of them in the window, ever at hunger 95+ that day
            body[3] = body[3] or ent.biological.hunger >= 95.0
            if asleep:
                in_window = (800 <= tod < 1800) if species in NIGHT_KINDS else (tod >= 2000 or tod < 600)
                c["sleep_ticks"] += 1
                c["sleep_ticks_in_window"] += int(in_window)
                body[1] += 1
                body[2] += int(in_window)
            if ent.task.payload.get("action") == "WORK" and (tod >= 2200 or tod < 400):
                c["work_ticks_22_04"] += 1


def install():
    from src.engine.apply import ApplyPath

    original = ApplyPath.__dict__["apply_generation"].__func__

    def apply_generation(prior_state, update, *args, **kwargs):
        new_state = original(prior_state, update, *args, **kwargs)
        try:
            observe(prior_state, new_state)
        except Exception as exc:
            ERR["errors"] += 1
            if len(ERR["texts"]) < 3:
                ERR["texts"].append((type(exc).__name__ + ": " + str(exc))[:300])
        return new_state

    ApplyPath.apply_generation = staticmethod(apply_generation)


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("hunger_spy", f"{K}/hunger_spy.py")
    hs = importlib.util.module_from_spec(spec)
    sys.modules["hunger_spy"] = hs
    spec.loader.exec_module(hs)
    argv = sys.argv[1:]
    plain = len(argv) > 4 and argv[4] == "PLAIN"
    if not plain:
        install()
    code = hs.main(argv)
    if not plain:
        for eid in list(OPEN):
            close_episode(eid, LAST_TICK[0], at_end=True)
        for hunt in CLOSED_HUNTS:
            c = counts("wolf", hunt["day"])
            c["hunts"] += 1
            c["hunts_without_a_meal"] += int(not hunt["fed"])
        doc = {"world": argv[0], "seed": int(argv[1]), "ticks": int(argv[2]), "per_day": {k: dict(sorted(v.items())) for k, v in sorted(N.items())},
               "kinds_seen": sorted({k.split("/")[0] for k in N}),
               "collapse_hours": {k: {str(h): n for h, n in sorted(v.items())} for k, v in sorted(HOURS.items())}, "main_sleeps": STARTS, "body_days": BODIES, "starving_sleeps": STARVING_SLEEPS, "starving_sleeps_open_at_end": dict(OPEN_AT_END), "human_deaths": HUMAN_DEATHS + [{**r, "cause": "no record", "killer": "unknown"} for r in PENDING.values()], "humans_living_by_day": {str(k): v for k, v in sorted(HUMANS_LIVING.items())}, "near_town_day0_early": {k: dict(v) for k, v in sorted(NEAR_TOWN.items())}, "town_center": TOWN.get("center"), **ERR}
        with open(argv[3] + ".dn.json", "w") as f:
            json.dump(doc, f, sort_keys=True)
    sys.exit(code)
