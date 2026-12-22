"""The hunger rows of one cell (owner hunger rule, #715 6999193768): per species and in-world day the living, starvation and other deaths, crossings of the starving
line and weakened body-days, and every starving-line episode until a BACKED meal. Ported from lane B's ``hunger_spy.py`` (sha256 739b23a5) Observer, so its
numbers compare with that kit's tables; ``hunger_summary.py`` writes them.

A patch spy on the apply path, not a reader of the cause record, because the record has no inventory or corpse delta on a meal (so "backed" cannot be told), no row
for a revived body, no hunger-bearing flag, and cannot tell a body alive at the start from a birth (rpg-planner, 2026-12-22). A species is the body's ``kind``;
hunger-bearing = its need rate is above 0. Apply can run twice in one tick (the grief flush): the second call adds transitions but no body-ticks.
"""
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict

NAME = "hunger"
KIND = "patch"
PATCH_TARGETS = ("src.engine.apply.ApplyPath.apply_generation",)
MIN_CALLS = 1
EXEMPT_WORLDS: Dict[str, str] = {}
DATA_FILES = ("hunger_bars.json",)


def default_cause(entity):
    """The recorded cause of a death, read as the run ledger reads it."""
    life = entity.lifecycle
    return str(getattr(getattr(life, "passive_death_cause", None), "value", None) or getattr(life, "death_reason", None) or "unknown")


def _held(inventory):
    out = {}
    for stack in inventory.items:
        out[stack.item_id] = out.get(stack.item_id, 0) + stack.quantity
    return out


def inventory_moved(before, after):
    return before.inventory.gold != after.inventory.gold or _held(before.inventory) != _held(after.inventory)


def corpse_moved(prior, current, results):
    """Whether a corpse that an accepted CORPSE or CORPSE_FOOD result named lost food."""
    def held(state, corpse_id):
        corpse = (getattr(state, "corpses", None) or {}).get(corpse_id)
        return 0 if corpse is None else sum(s.quantity for s in getattr(corpse, "items", ()))

    return any(held(prior, r.source_id) != held(current, r.source_id) for r in results
               if getattr(r, "accepted", False) and getattr(r, "source_kind", "") in ("CORPSE", "CORPSE_FOOD"))


class Observer:
    """Pure per-tick analysis over duck-typed states. ``group_of(entity) -> species``; ``rate_of(entity) -> hunger rate``; ``cause_of(entity) -> str``."""

    def __init__(self, bars, group_of, rate_of, cause_of=default_cause):
        self.group_of, self.rate_of, self.cause_of = group_of, rate_of, cause_of
        self.tpd = int(bars["ticks_per_day"])
        self.weak, self.line = float(bars["weakened_line"]), float(bars["starving_line"])
        self.day_fraction = float(bars["flag_day_fraction"])
        self.species_of_id, self.rates = {}, defaultdict(set)
        self.t0 = None
        self.observed, self.last_tick = 0, None
        self.prev_alive = Counter()
        self.births, self.other_arrivals, self.revivals = Counter(), Counter(), Counter()
        self.deaths = defaultdict(Counter)  # species -> cause -> n
        self.day, self.days = None, []
        self.episodes, self.open = [], {}
        self.end_living, self.end_hunger = Counter(), {}

    def species(self, entity):
        eid = entity.id
        if eid not in self.species_of_id:
            sp = str(self.group_of(entity))
            self.species_of_id[eid] = sp
            self.rates[sp].add(float(self.rate_of(entity)))
        return self.species_of_id[eid]

    def _open(self, eid, species, tick, hunger, how, crossing=False):
        episode = {"eid": eid, "species": species, "tick": tick, "hunger_at_open": hunger, "how": how, "resolved": False, "free_meals": 0, "meal_tick": None, "end_tick": None, "outcome": None}
        self.episodes.append(episode)
        self.open[eid] = episode
        if crossing:
            self.day["cross"][species] += 1

    def _close(self, eid, tick, outcome):
        episode = self.open.pop(eid, None)
        if episode is not None:
            episode["end_tick"], episode["outcome"] = tick, outcome

    def _seed(self, prior):
        self.t0 = Counter(self.species(e) for e in prior.entities.values() if e.combat.alive)
        self.prev_alive = Counter(self.t0)
        for e in prior.entities.values():
            if e.combat.alive and float(e.biological.hunger) >= self.line:
                self._open(e.id, self.species(e), prior.tick, float(e.biological.hunger), "at_t0")  # an episode, not a crossing

    def observe(self, prior, current, update):
        if self.t0 is None:
            self._seed(prior)
        tick = current.tick
        new_tick = tick != self.last_tick
        self.observed += int(new_tick)
        self.last_tick = tick
        number = tick // self.tpd
        if self.day is None or number != self.day["day"]:
            if self.day is not None:
                self.days.append(self.day)
            self.day = {"day": number, "start": dict(self.prev_alive), "starv": Counter(), "other": Counter(), "births": Counter(), "cross": Counter(), "weak": Counter(), "ticks": 0}
        self.day["ticks"] += int(new_tick)
        before, after = prior.entities, current.entities
        updates = getattr(update, "entity_updates", None) or {}
        added = {e.id for e in (getattr(update, "entities_add", None) or [])}
        alive = Counter()
        for eid, entity in after.items():
            self._body(prior, current, eid, entity, before.get(eid), updates, added, alive, new_tick)
        for eid in before.keys() - after.keys():
            if before[eid].combat.alive:
                self._death(eid, "REMOVED", self.species(before[eid]), tick)
        self.prev_alive = alive

    def _body(self, prior, current, eid, entity, p, updates, added, alive, new_tick):
        species, tick = self.species(entity), current.tick
        now_alive = bool(entity.combat.alive)
        hunger = float(entity.biological.hunger)
        if now_alive:
            alive[species] += 1
            if hunger >= self.weak and new_tick:
                self.day["weak"][species] += 1
        if p is None:
            if now_alive:
                if eid in added:
                    self.births[species] += 1
                    self.day["births"][species] += 1
                else:
                    self.other_arrivals[species] += 1
                if hunger >= self.line:
                    self._open(eid, species, tick, hunger, "arrived_over_line")
            return
        was_alive = bool(p.combat.alive)
        if was_alive and not now_alive:
            self._death(eid, self.cause_of(entity), species, tick)
        elif not was_alive and now_alive:
            self.revivals[species] += 1
            if hunger >= self.line:
                self._open(eid, species, tick, hunger, "revived_over_line")
        elif was_alive and now_alive:
            last = float(p.biological.hunger)
            if last < self.line <= hunger:
                self._close(eid, tick, "recrossed")
                self._open(eid, species, tick, hunger, "crossed", crossing=True)
            if hunger < last:
                self._meal(prior, current, p, entity, updates.get(eid))

    def _death(self, eid, cause, species, tick):
        self.deaths[species][cause] += 1
        (self.day["starv"] if cause == "STARVATION" else self.day["other"])[species] += 1
        self._close(eid, tick, "removed" if cause == "REMOVED" else f"died_{cause}")

    def _meal(self, prior, current, p, entity, update):
        """A hunger drop. Backed = an accepted result and the eater's inventory or the named corpse moved; anything else is a free meal of the open episode."""
        results = getattr(update, "intent_results", None) or []
        backed = update is not None and (inventory_moved(p, entity) or corpse_moved(prior, current, results)) and any(getattr(r, "accepted", False) for r in results)
        episode = self.open.get(entity.id)
        if episode is None:
            return
        if backed:
            episode["resolved"], episode["meal_tick"] = True, current.tick
            self._close(entity.id, current.tick, "resolved_by_meal")
        else:
            episode["free_meals"] += 1

    def snapshot(self, state):
        """Living per species and their hunger in the committed state (plain values): what the run ends on, if this is the last tick."""
        living, hunger = Counter(), {}
        for e in state.entities.values():
            if e.combat.alive:
                living[self.species(e)] += 1
                hunger[e.id] = float(e.biological.hunger)
        self.end_living, self.end_hunger = living, hunger

    def report(self):
        """Plain rows; reads only, so it can be called again."""
        t0 = self.t0 or Counter()
        days = self.days + ([self.day] if self.day is not None else [])
        episodes = [dict(e) for e in self.episodes]
        for e in episodes:
            if e["outcome"] is None:
                e["end_tick"], e["outcome"] = self.last_tick, "alive_at_end"
        names = sorted(set(t0) | set(self.end_living) | set(self.deaths) | set(self.births) | set(self.other_arrivals) | set(self.revivals))
        groups = []
        for sp in names:
            deaths = self.deaths.get(sp, Counter())
            start, end = t0.get(sp, 0), self.end_living.get(sp, 0)
            groups.append({"species": sp, "hunger_bearing": any(r > 0 for r in self.rates.get(sp, ())), "t0": start, "births": self.births[sp], "other_arrivals": self.other_arrivals[sp],
                           "revivals": self.revivals[sp], "end_living": end, "deaths_by_cause": dict(sorted(deaths.items())), "starvation_deaths": deaths.get("STARVATION", 0),
                           "extinction": start > 0 and end == 0, "accounting_closes": end == start + self.births[sp] + self.other_arrivals[sp] + self.revivals[sp] - sum(deaths.values())})
        rows = []
        for day in days:
            for sp in names:
                start, starved = day["start"].get(sp, 0), day["starv"].get(sp, 0)
                row = {"day": day["day"], "species": sp, "ticks_observed": day["ticks"], "start_living": start, "starvation_deaths": starved, "other_deaths": day["other"].get(sp, 0),
                       "births": day["births"].get(sp, 0), "crossings": day["cross"].get(sp, 0), "weakened_body_days": day["weak"].get(sp, 0) / self.tpd,
                       "flag": bool(start > 0 and starved > self.day_fraction * start)}
                if start or starved or row["crossings"] or row["births"] or row["other_deaths"] or row["weakened_body_days"]:
                    rows.append(row)
        return {"ticks_per_day": self.tpd, "flag_day_fraction": self.day_fraction, "observed": self.observed, "days": rows, "groups": groups, "episodes": episodes}


def load_bars():
    return json.loads((Path(__file__).resolve().parent / DATA_FILES[0]).read_text(encoding="utf-8"))


def engine_observer(bars):
    """An Observer reading the tree under test; a bar that differs from the engine's own line is an error, never a silent re-measure."""
    from src.core.calendar import TICKS_PER_DAY
    from src.core.species import species_of
    from src.engine.biological_needs import need_rates
    from src.engine.starvation import STARVING_LINE, WEAKENED_LINE

    for key, engine in (("ticks_per_day", TICKS_PER_DAY), ("starving_line", STARVING_LINE), ("weakened_line", WEAKENED_LINE)):
        if float(bars[key]) != float(engine):
            raise ValueError(f"hunger_bars.json {key} {bars[key]} differs from the engine's {engine}")
    return Observer(bars, species_of, lambda e: need_rates(e)[0])


class _Hooks:
    def __init__(self):
        self.observer = None
        self.ticks = 0

    def on_call(self, ctx, target, args, kwargs, result):
        if self.observer is None:
            self.observer = engine_observer(load_bars())
        prior = args[0] if args else kwargs["prior_state"]
        update = args[1] if len(args) > 1 else kwargs["update"]
        self.observer.observe(prior, result, update)

    def on_tick(self, ctx, tick):
        self.ticks = tick
        if self.observer is not None and tick == ctx.ticks:
            self.observer.snapshot(ctx.kernel.state)

    def on_end(self, ctx):
        return None

    def records(self):
        return {} if self.observer is None else {"ticks": self.ticks, **self.observer.report()}


def make_hooks():
    return _Hooks()
