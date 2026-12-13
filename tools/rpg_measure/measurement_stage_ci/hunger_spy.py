"""Starvation / population own-job spy (rpg-implementer, DRAFT for rpg-designer sha approval; NOT run). Serves the owner's hunger rule (#715 6999218200); used first by #781 (D73 free meal).
Runs ONE (world, seed) cell through the gate's kernel (tools.test_architecture.rpg_gate_run.build_kernel) with a plain twin per cell. READ-ONLY. v3 tap (MUST-FIX 1): the run is under SIM_OBS_MODE=OFF and RPG_OBS_MODE=OFF
(the spy refuses to start otherwise, exit 2, "NOT_OFF"), the kernel flag `no_replay` is injected (also in PLAIN mode, so the twin runs under the same conditions), and the spy wraps ApplyPath.apply_generation like the approved births counter
(coin_boss_spy at rpg-ubuntu-wild-births-impl 1f2ac1a7d): in its OWN process it resets and configures RunLedger once after the build, calls the REAL RunLedger.observe on each apply with the events DISCARDED, re-asserts the mode is OFF on
every apply, and returns the new state untouched. The ledger is read only through the public tally_event().payload ("hunger_drops", "deaths"). Distinct ticks must equal ticks; apply_calls is reported apart (the grief flush can apply twice in one tick).

Usage: python hunger_spy.py <world> <seed> <ticks> <out.json> [PLAIN | <expected final_hash>]   (hash given = exit 3 on mismatch, JSON still written; PLAIN = no wrapper, no scan).
cwd = the tree under test (PYTHONPATH = tree). Bar values are read from hunger_kit_config.json beside this file (its sha is recorded in the output); nothing numeric is tuned here.

The analysis is a pure class (`Observer`) over duck-typed states, so hunger_controls.py feeds it planted scenarios with no kernel. v2 (designer ruling, relayed by rpg-planner):
GROUP = SPECIES (`species_of(entity)` = entity.kind); `kind_group` is a REPORTED column. HUNGER-BEARING = the species' need profile hunger rate > 0 (`need_rates(entity)[0]`, src/engine/biological_needs.py), not "has a diet";
a species is ASSESSED when hunger-bearing and t0 >= min_group_size; EVERY species is listed. Per cell it records:
  1. per species: t0 living count, births (entities_add), other arrivals, revivals, end living, deaths by recorded cause, starvation share of its deaths, the flags below; plain extinction is reported apart and unflagged.
       COLLAPSE   = end living <= collapse_fraction * t0 (births counted) AND STARVATION >= starvation_share of the species' deaths in the window.
       EXTINCTION = extinct in the window AND STARVATION >= starvation_share of its deaths (a plain extinction is `extinction` on the species row, never a flag).
       NEAR       = end living < near_fraction * t0 AND STARVATION >= starvation_share of its deaths (drives the s43/s44 escalation).
     (c), "the base arm does not show the same", is the SUMMARIZER's base-vs-fix compare.
  2. per in-world day (ticks_per_day): per species start-of-day living, starvation deaths, other deaths, births, starving-line crossings, weakened body-days (body-ticks at hunger >= weakened_line / ticks_per_day), starvation
     deaths / start-of-day living, and a day FLAG when starvation deaths are strictly more than flag_day_fraction of the start-of-day count (REPORTED, not a bar). The last day may be partial (`ticks_observed`).
  3. per crossing of the starving line (also a body already at or over the line at t0, or arriving over it): resolved when it takes a BACKED meal (an accepted transfer and the eater's inventory or the named corpse moved,
     exactly the run ledger's `with_accepted_transfer`) before death or the end; every episode is listed with its outcome (resolved_by_meal, died_<cause>, removed, recrossed, alive_at_end), its free meals and `last_backed_tick`
     (the entity's last backed meal before the crossing, or None): the summarizer's P2 join reads it.
  4. free-meal users: every hunger drop by an entity with an update that is NOT backed (the ledger's `without_transfer`, V1): tick, entity, species, hunger before and after, the intent results' source kinds and accepted flags,
     `ways_in_reach` on the prior state (src.ai.goals.ways; THE TRUE MAP, world-offered, not perception) and `alt_in_reach`; per-user totals with the fate. Hunger drops by an entity with NO update are counted apart
     (`drops_without_update`, rows kept) and treated as unbacked for crossings; any in a real cell is a FINDING.
  4e. v3.5: `logging_errors` EXEMPTS only records with logger == src.observability.alerts.sinks AND a message starting '[ALERT] type=WatchdogTrip', counted apart as `watchdog_trips`, and only when the kernel's wall-clock reading is pinned (`governor_pin`: governor, signals_zeroed, audit_mode, pinned; printed per cell); every other ERROR+ is a logging error. New report-only column `townreturn_held_at_target` (subject-ticks holding an ACTIVE town_return at its reached target).
  4d. v3.4 (REPORT-ONLY, no bar): `nostep_*` (escalated-hunger subject-ticks with no open way and no open opening step, split non_coin / at_centre / leash / elsewhere: non_coin = not keeps_coin, checked first, so `elsewhere` is only a coin-keeper away from the centre inside its leash with nothing open), `seek_started` (hunger projects whose objective target is the town centre),
     `seek_ended_removed` (the project gone with no end recorded, or its subject died / was removed), `seek_open_at_end`, with the accounting `started == way_closed + by_meal + other + removed + open_at_end`; `seek_ended_way_closed` / `seek_ended_by_meal` (a backed meal while the project is live) / `seek_ended_other`, `seek_subjects_fed` (first backed meal after a start) and `seek_subjects_died_unfed`.
  4c. v3.3 (REPORT-ONLY, no bar): `refused_eat_*` (EATs a serving inn refused for the price: the task's typed failure_reason INSUFFICIENT_GOLD; total, subjects, (subject, tile) pairs refused 2+ times, max repeats).
  4b. v3.2: `drops_unbacked` (= the ledger-view unbacked hunger drops with an update, the V1 free meals; the summarizer's HARD fix-arm bar, expected 0), `no_payee_refusals` (TOWN_SERVICE intent results refused with reason
     PAYEE_MISSING; expected 0) and `ledger_payee_missing` (the sum of the ledger payload's public `payee_missing` counts, the services committed without a charge; None on trees that lack it; expected 0).
  5. final_hash, the id -> species map of every entity seen (the cross-arm join), plus the plain twin mode.
VALIDITY bars (hard in the summarizer): observed ticks == ticks == extract calls; every species' population accounting closes (end = t0 + births + other arrivals + revivals - deaths of every cause, removals counted);
  the cross-check against RunLedger (hunger drops backed/unbacked and STARVATION deaths) agrees; the config lines equal the engine's (STARVING_LINE, WEAKENED_LINE, TICKS_PER_DAY); at least one species assessed.
Rows are capped at row_cap per kind (episodes, free-meal users and the id map are NOT capped: the join needs them whole); counts are uncapped. A failure in the spy's own bookkeeping is recorded per hook and swallowed (exceptions bar).
"""
from __future__ import annotations

import hashlib
import json
import logging
import math
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG_PATH = HERE / "hunger_kit_config.json"


def load_config(path=CONFIG_PATH):
    raw = Path(path).read_bytes()
    cfg = json.loads(raw.decode("utf-8"))
    cfg["_sha256"] = hashlib.sha256(raw).hexdigest()
    return cfg


def default_cause(ent):
    """The recorded cause of a death, read exactly as the run ledger reads it (RunLedger._count_deaths)."""
    life = ent.lifecycle
    return str(getattr(getattr(life, "passive_death_cause", None), "value", None) or getattr(life, "death_reason", None) or "unknown")


def inventory_moved(prior_ent, ent):
    """Whether the eater's inventory changed (gold or any stack): the quantity applied, as RunLedger._inventory_moved."""
    before, after = prior_ent.inventory, ent.inventory
    if before.gold != after.gold:
        return True

    def held(inv):
        out = {}
        for st in inv.items:
            out[st.item_id] = out.get(st.item_id, 0) + st.quantity
        return out

    return held(before) != held(after)


def corpse_moved(prior, current, results):
    """Whether a corpse an accepted CORPSE / CORPSE_FOOD result named lost food (RunLedger._corpse_moved)."""
    def held(state, cid):
        c = (getattr(state, "corpses", None) or {}).get(cid)
        return 0 if c is None else sum(st.quantity for st in getattr(c, "items", ()))

    return any(held(prior, r.source_id) != held(current, r.source_id) for r in results
               if getattr(r, "accepted", False) and getattr(r, "source_kind", "") in ("CORPSE", "CORPSE_FOOD"))


class Observer:
    """Pure per-tick analysis. `group_of(entity) -> species id`; `rate_of(entity) -> hunger rate per biological tick`; `kind_group_of(entity) -> str` (reported column only);
    `ways_of(entity, state) -> iterable of way names` (None = no alternative-path read); `cause_of(entity) -> str`."""

    def __init__(self, cfg, group_of, rate_of, kind_group_of=None, ways_of=None, cause_of=default_cause, step_probe=None, arrival_radius=1.0):
        self.cfg, self.group_of, self.rate_of, self.kind_group_of, self.ways_of, self.cause_of = cfg, group_of, rate_of, kind_group_of, ways_of, cause_of
        self.arrival_radius = float(arrival_radius)   # v3.5: the 'arrived' line (RETREAT_ARRIVAL_RADIUS in main) for the town_return hold column
        self.step_probe = step_probe                 # v3.4, report-only: (entity, state) -> None | "at_centre" | "leash" | "elsewhere" for an escalated-hunger subject with no open way and no open opening step
        self.nostep, self.seek_open, self.seek_subjects = Counter(), {}, {}   # nostep: class -> subject-ticks; seek_open: eid -> {project id: start tick}; seek_subjects: eid -> {start, fed}
        self.seek = Counter()                        # seek_started, seek_ended_way_closed, seek_ended_by_meal, seek_ended_other, seek_subjects_fed, seek_subjects_died_unfed, step_probe_errors
        self.species_rates, self.species_kg = defaultdict(set), defaultdict(set)
        self.last_backed, self.dwu_rows = {}, []
        self.climb_by_id, self.species_climb = {}, defaultdict(set)
        self.apply_calls = 0
        self.tpd = int(cfg["ticks_per_day"])
        self.weak, self.line = float(cfg["weakened_line"]), float(cfg["starving_line"])
        self.cap = int(cfg["row_cap"])
        self.t0 = None
        self.observed = 0
        self.gcache = {}
        self.prev_alive = Counter()
        self.births, self.other_arrivals, self.revivals = Counter(), Counter(), Counter()
        self.deaths = defaultdict(Counter)           # group -> cause -> n
        self.cross_n = Counter()
        self.cur_day, self.day, self.days = None, None, []
        self.eps, self.open = [], {}
        self.backed_by, self.free_by = Counter(), Counter()
        self.free_rows, self.death_rows = [], []
        self.free_users = {}
        self.c = Counter()
        self.refused_by = Counter()                  # v3.3: (subject, tile) -> EATs refused by a serving inn for want of gold (typed INSUFFICIENT_GOLD on the task); report-only
        self.last_tick = None

    # -- helpers -----------------------------------------------------------------------------------------------------------------------------
    def g(self, ent):
        eid = ent.id
        if eid not in self.gcache:
            sp = str(self.group_of(ent))
            self.gcache[eid] = sp
            r = float(self.rate_of(ent))
            self.species_rates[sp].add(r)
            climb = math.ceil(round(self.line / r, 9)) if r > 0 else None  # ticks for this body's hunger to climb from 0 to the starving line at its own rate
            self.climb_by_id[eid] = climb
            self.species_climb[sp].add(climb)
            if self.kind_group_of is not None:
                self.species_kg[sp].add(str(self.kind_group_of(ent)))
        return self.gcache[eid]

    def _open_episode(self, eid, group, tick, hunger, how, crossing=True):
        ep = {"eid": eid, "species": group, "tick": tick, "hunger_at_open": hunger, "how": how, "climb": self.climb_by_id.get(eid), "last_backed_tick": self.last_backed.get(eid), "resolved": False, "free_meals": 0, "meal_tick": None, "end_tick": None, "outcome": None, "hunger_at_close": None}
        self.eps.append(ep)
        self.open[eid] = ep
        if crossing:
            self.cross_n[group] += 1
            if self.day is not None:
                self.day["cross"][group] += 1
        return ep

    def _close_episode(self, eid, tick, outcome, hunger=None):
        ep = self.open.pop(eid, None)
        if ep is not None:
            ep["end_tick"], ep["outcome"], ep["hunger_at_close"] = tick, outcome, hunger
        return ep

    def _new_day(self, day):
        if self.day is not None:
            self.days.append(self.day)
        self.cur_day = day
        self.day = {"day": day, "start": dict(self.prev_alive), "starv": Counter(), "other": Counter(), "births": Counter(), "cross": Counter(), "weak": Counter(), "ticks": 0}

    def _seed(self, prior):
        self.t0 = Counter()
        for ent in prior.entities.values():
            if ent.combat.alive:
                grp = self.g(ent)
                self.t0[grp] += 1
        self.prev_alive = Counter(self.t0)
        self.t0_tick = prior.tick
        for ent in prior.entities.values():
            if ent.combat.alive and float(ent.biological.hunger) >= self.line:
                self._open_episode(ent.id, self.g(ent), prior.tick, float(ent.biological.hunger), "at_t0", crossing=False)  # an episode, not a crossing event

    # -- the tick ----------------------------------------------------------------------------------------------------------------------------
    def observe(self, prior, current, update):
        if self.t0 is None:
            self._seed(prior)
        self.apply_calls += 1
        tick = current.tick
        new_tick = tick != self.last_tick  # apply can run twice in one tick (the grief flush): the second call adds transitions but no body-ticks and no tick
        if new_tick:
            self.observed += 1
        self.last_tick = tick
        day = tick // self.tpd
        if day != self.cur_day:
            self._new_day(day)
        if new_tick:
            self.day["ticks"] += 1
        pe, ce = prior.entities, current.entities
        updates = getattr(update, "entity_updates", None) or {}
        added = {e.id for e in (getattr(update, "entities_add", None) or [])}
        for eid, upd in updates.items():  # the run ledger's own view of a hunger drop (every entity with an update, alive or not), for the cross-check only
            p0, e0 = pe.get(eid), ce.get(eid)
            res0 = getattr(upd, "intent_results", None) or []
            for r0 in res0:  # a priced service refused for want of a payee (ATOMIC no-payee refusal): expected 0
                if getattr(r0, "source_kind", "") == "TOWN_SERVICE" and str(getattr(getattr(r0, "reason", None), "value", getattr(r0, "reason", None))) == "PAYEE_MISSING":
                    self.c["no_payee_refusals"] += 1
            fr0 = getattr(getattr(upd, "navigation", None), "failure_reason", None)
            if str(getattr(fr0, "value", fr0)) == "INSUFFICIENT_GOLD":  # v3.3: an EAT a serving inn refused for the price (D73 ATOMIC); keyed by the subject's tile (the inn it stands beside), report-only
                pos0 = getattr(getattr(e0 if e0 is not None else p0, "navigation", None), "position", None)
                self.refused_by[(eid, None if pos0 is None else (int(pos0[0]), int(pos0[1])))] += 1
            if p0 is not None and e0 is not None and float(e0.biological.hunger) < float(p0.biological.hunger):
                ok0 = (inventory_moved(p0, e0) or corpse_moved(prior, current, res0)) and any(getattr(r, "accepted", False) for r in res0)
                self.c["ledger_view_backed" if ok0 else "ledger_view_unbacked"] += 1
        alive = Counter()
        for eid, ent in ce.items():
            grp = self.g(ent)
            now_alive = bool(ent.combat.alive)
            h = float(ent.biological.hunger)
            if now_alive:
                alive[grp] += 1
                if h >= self.weak and new_tick:
                    self.day["weak"][grp] += 1
            p = pe.get(eid)
            if p is None:
                if now_alive:
                    if eid in added:
                        self.births[grp] += 1
                        self.day["births"][grp] += 1
                    else:
                        self.other_arrivals[grp] += 1
                        self.c["arrivals_not_in_entities_add"] += 1
                    if h >= self.line:
                        self._open_episode(eid, grp, tick, h, "arrived_over_line", crossing=False)
                continue
            pa = bool(p.combat.alive)
            if pa and not now_alive:
                self._death(eid, ent, p, grp, tick)
                continue
            if not pa and now_alive:
                self.revivals[grp] += 1
                self.c["revivals"] += 1
                if h >= self.line:
                    self._open_episode(eid, grp, tick, h, "revived_over_line", crossing=False)
                continue
            if not (pa and now_alive):
                continue
            self._seek_track(eid, p, ent, tick)
            if new_tick:
                self._townreturn_hold(ent, current)
            if self.step_probe is not None and new_tick:
                try:
                    cls = self.step_probe(ent, current)
                except Exception:
                    cls = None
                    self.seek["step_probe_errors"] += 1
                if cls:
                    self.nostep[cls] += 1
            ph = float(p.biological.hunger)
            if ph < self.line <= h:
                if eid in self.open:
                    self._close_episode(eid, tick, "recrossed", h)
                self._open_episode(eid, grp, tick, h, "crossed")
                self.c["crossings"] += 1
            if h < ph:
                self._meal(prior, current, p, ent, grp, tick, updates.get(eid), ph, h)
        for eid in pe.keys() - ce.keys():
            p = pe[eid]
            if p.combat.alive:
                self._death(eid, None, p, self.g(p), tick, removed=True)
        self.prev_alive = alive

    def _seek_track(self, eid, p, ent, tick):
        """v3.4, report-only: SEEK_WORK projects (a hunger project whose objective target is the town centre, 'town_center') started, and how each ended: typed WAY_CLOSED, by a backed meal while live (see `_meal`), or otherwise."""
        now = getattr(getattr(ent, "strategic", None), "projects", None) or {}
        before = getattr(getattr(p, "strategic", None), "projects", None) or {}
        for pid, pr in now.items():
            if pid in before or str(getattr(getattr(pr, "kind", None), "value", getattr(pr, "kind", None))).lower() != "hunger":
                continue
            if any(getattr(o, "target", None) == "town_center" for o in (getattr(pr, "objectives", None) or [])):
                self.seek["seek_started"] += 1
                self.seek_open.setdefault(eid, {})[pid] = tick
                self.seek_subjects.setdefault(eid, {"start": tick, "fed": False})
        for pid in list(self.seek_open.get(eid, {})):
            pr = now.get(pid)
            if pr is None:  # the project is gone with no end recorded (evicted, trimmed or dropped): counted, so the accounting closes
                self.seek["seek_ended_removed"] += 1
                del self.seek_open[eid][pid]
                continue
            eb = getattr(pr, "ended_by", None)
            terminal = str(getattr(getattr(pr, "status", None), "value", getattr(pr, "status", None))) in ("COMPLETED", "ABANDONED")
            if eb is not None or terminal:
                self.seek["seek_ended_way_closed" if (eb is not None and str(getattr(eb, "value", eb)) == "WAY_CLOSED") else "seek_ended_other"] += 1
                del self.seek_open[eid][pid]

    def _townreturn_hold(self, ent, state):
        """v3.5, report-only: a subject-tick holding an ACTIVE town_return project at its reached target (within `arrival_radius` of the objective's target position, else the town centre): the possible never-exit hold."""
        strat = getattr(ent, "strategic", None)
        pr = (getattr(strat, "projects", None) or {}).get(getattr(strat, "current_project_id", None) or "")
        if pr is None or str(getattr(getattr(pr, "kind", None), "value", getattr(pr, "kind", None))).lower() != "town_return":
            return
        if str(getattr(getattr(pr, "status", None), "value", getattr(pr, "status", None))) != "ACTIVE":
            return
        obj = next((o for o in (getattr(pr, "objectives", None) or []) if getattr(o, "id", None) == getattr(pr, "active_objective_id", None)), None) or next(iter(getattr(pr, "objectives", None) or []), None)
        tpos = getattr(obj, "target_position", None) or getattr(state, "town_center", None) or (0.0, 0.0)
        pos = getattr(getattr(ent, "navigation", None), "position", None)
        if pos is not None and abs(float(tpos[0]) - float(pos[0])) + abs(float(tpos[1]) - float(pos[1])) <= self.arrival_radius:
            self.c["townreturn_held_at_target"] += 1

    def seek_summary(self):
        """v3.4 report-only numbers for this cell."""
        return {"nostep_non_coin": self.nostep["non_coin"], "seek_ended_removed": self.seek["seek_ended_removed"], "seek_open_at_end": sum(len(v) for v in self.seek_open.values()),
                "nostep_at_centre": self.nostep["at_centre"], "nostep_leash": self.nostep["leash"], "nostep_elsewhere": self.nostep["elsewhere"], "seek_started": self.seek["seek_started"],
                "seek_ended_way_closed": self.seek["seek_ended_way_closed"], "seek_ended_by_meal": self.seek["seek_ended_by_meal"], "seek_ended_other": self.seek["seek_ended_other"],
                "seek_subjects_fed": self.seek["seek_subjects_fed"], "seek_subjects_died_unfed": self.seek["seek_subjects_died_unfed"], "step_probe_errors": self.seek["step_probe_errors"]}

    def refused_eat_summary(self):
        """v3.3, report-only: refused EATs in this cell: total, distinct subjects, (subject, tile) pairs refused 2+ times (a possible refuse-retry loop) and the largest repeat count."""
        return {"total": sum(self.refused_by.values()), "subjects": len({k[0] for k in self.refused_by}), "repeat_pairs": sum(1 for n in self.refused_by.values() if n >= 2),
                "max_per_pair": max(self.refused_by.values(), default=0)}

    def _death(self, eid, ent, p, grp, tick, removed=False):
        cause = "REMOVED" if removed else self.cause_of(ent)
        sj = self.seek_subjects.get(eid)
        if sj is not None and not sj["fed"]:
            sj["fed"] = True  # closed: counted once, as died unfed
            self.seek["seek_subjects_died_unfed"] += 1
        self.seek["seek_ended_removed"] += len(self.seek_open.pop(eid, {}))  # a subject that died or was removed takes its open SEEK_WORK projects with it: counted as removed so the accounting closes
        self.deaths[grp][cause] += 1
        self.c["deaths"] += 1
        starv = cause == "STARVATION"
        (self.day["starv"] if starv else self.day["other"])[grp] += 1
        ep = self._close_episode(eid, tick, "removed" if removed else f"died_{cause}", float(p.biological.hunger))
        if len(self.death_rows) < self.cap and (starv or ep is not None):
            self.death_rows.append({"tick": tick, "eid": eid, "species": grp, "cause": cause, "hunger_prev": float(p.biological.hunger), "last_meal_tick": getattr(p.biological, "last_meal_tick", None),
                                    "crossing_tick": None if ep is None else ep["tick"], "episode_free_meals": None if ep is None else ep["free_meals"],
                                    "backed_meals_total": self.backed_by[eid], "free_meals_total": self.free_by[eid]})
        if eid in self.free_users:
            self.free_users[eid]["fate"] = f"died_{cause}"

    def _meal(self, prior, current, p, ent, grp, tick, upd, ph, h):
        eid = ent.id
        if upd is None:
            self.c["drops_without_update"] += 1
            if len(self.dwu_rows) < self.cap:
                self.dwu_rows.append({"tick": tick, "eid": eid, "species": grp, "hunger_before": ph, "hunger_after": h})
            backed, results = False, []
        else:
            results = getattr(upd, "intent_results", None) or []
            backed = (inventory_moved(p, ent) or corpse_moved(prior, current, results)) and any(getattr(r, "accepted", False) for r in results)
        if backed:
            self.c["drops_backed"] += 1
            self.backed_by[eid] += 1
            self.last_backed[eid] = tick
            for _pid in list(self.seek_open.pop(eid, {})):  # v3.4: a backed meal while a SEEK_WORK project is still live ends it by a meal
                self.seek["seek_ended_by_meal"] += 1
            sj = self.seek_subjects.get(eid)
            if sj is not None and not sj["fed"]:
                sj["fed"] = True
                self.seek["seek_subjects_fed"] += 1
            ep = self.open.get(eid)
            if ep is not None and not ep["resolved"]:
                ep["resolved"], ep["meal_tick"] = True, tick
                self._close_episode(eid, tick, "resolved_by_meal", h)
            return
        self.c["drops_unbacked" if upd is not None else "drops_unbacked_no_update"] += 1
        self.free_by[eid] += 1
        ep = self.open.get(eid)
        if ep is not None:
            ep["free_meals"] += 1
        if upd is None:
            return
        ways = None
        if self.ways_of is not None:
            try:
                ways = [getattr(w, "value", w) for w in self.ways_of(p, prior)]
            except Exception:
                self.c["ways_errors"] += 1
        alt = None if ways is None else bool(ways)
        u = self.free_users.setdefault(eid, {"eid": eid, "species": grp, "meals": 0, "with_alt": 0, "without_alt": 0, "unknown_alt": 0, "first_tick": tick, "fate": "alive_at_end"})
        u["meals"] += 1
        u["with_alt" if alt else ("without_alt" if alt is False else "unknown_alt")] += 1
        if len(self.free_rows) < self.cap:
            self.free_rows.append({"tick": tick, "eid": eid, "species": grp, "hunger_before": ph, "hunger_after": h, "ways_in_reach": ways, "alt_in_reach": alt,
                                   "source_kinds": [str(getattr(r, "source_kind", "")) for r in results], "accepted": [bool(getattr(r, "accepted", False)) for r in results],
                                   "gold_before": getattr(p.inventory, "gold", None), "in_open_crossing": ep is not None})

    # -- the end -----------------------------------------------------------------------------------------------------------------------------
    def finish(self, final_state, ledger_dropped=None):
        end = Counter()
        hung_end = {}
        for ent in final_state.entities.values():
            if ent.combat.alive:
                end[self.g(ent)] += 1
                hung_end[ent.id] = float(ent.biological.hunger)
        for eid in list(self.open):
            self._close_episode(eid, self.last_tick, "alive_at_end", hung_end.get(eid))
        if self.day is not None:
            self.days.append(self.day)
            self.day = None
        t0 = self.t0 or Counter()
        names = sorted(set(t0) | set(end) | set(self.deaths) | set(self.births) | set(self.other_arrivals) | set(self.revivals))
        cfg = self.cfg
        share_line, coll, near = float(cfg["starvation_share"]), float(cfg["collapse_fraction"]), float(cfg["near_fraction"])
        groups, flags, all_close, bearing_of_sp = [], [], True, {}
        for sp in names:
            d = self.deaths.get(sp, Counter())
            tot_d = sum(d.values())
            starv = d.get("STARVATION", 0)
            share = (starv / tot_d) if tot_d else None
            closes = end.get(sp, 0) == t0.get(sp, 0) + self.births[sp] + self.other_arrivals[sp] + self.revivals[sp] - tot_d
            all_close &= closes
            rates = sorted(self.species_rates.get(sp, ()))
            bearing = any(r > 0 for r in rates)
            bearing_of_sp[sp] = bearing
            assessed = bearing and t0.get(sp, 0) >= int(cfg["min_group_size"])
            n0, n1 = t0.get(sp, 0), end.get(sp, 0)
            sh_ok = share is not None and share >= share_line
            extinct = n0 > 0 and n1 == 0
            is_collapse = n0 > 0 and n1 <= round(coll * n0, 9) and sh_ok
            is_ext_flag = extinct and sh_ok
            is_near = n0 > 0 and n1 < round(near * n0, 9) and sh_ok
            unres = [e for e in self.eps if e["species"] == sp and not e["resolved"]]
            wb = sum(day["weak"].get(sp, 0) for day in self.days) / self.tpd
            groups.append({"species": sp, "kind_groups": sorted(self.species_kg.get(sp, ())), "hunger_rates": rates, "climb_ticks": sorted(c for c in self.species_climb.get(sp, ()) if c is not None), "hunger_bearing": bearing, "assessed": assessed, "t0": n0, "births": self.births[sp],
                           "other_arrivals": self.other_arrivals[sp], "revivals": self.revivals[sp], "end_living": n1, "deaths_by_cause": dict(sorted(d.items())), "starvation_deaths": starv,
                           "other_deaths": tot_d - starv, "starvation_share_of_deaths": share, "extinction": extinct, "collapse": is_collapse, "extinction_flag": is_ext_flag, "near": is_near,
                           "accounting_closes": closes, "crossings": self.cross_n[sp], "episodes": sum(1 for e in self.eps if e["species"] == sp), "unresolved_crossings": len(unres), "weakened_body_days": wb})
            if assessed:
                if is_collapse:
                    flags.append({"flag": "COLLAPSE", "species": sp, "t0": n0, "end_living": n1, "starvation_share_of_deaths": share})
                if is_ext_flag:
                    flags.append({"flag": "EXTINCTION", "species": sp, "t0": n0, "starvation_share_of_deaths": share})
                if is_near:
                    flags.append({"flag": "NEAR", "species": sp, "t0": n0, "end_living": n1, "starvation_share_of_deaths": share})
                if unres:
                    flags.append({"flag": "UNRESOLVED_CROSSING", "species": sp, "count": len(unres)})
        day_rows = []
        for day in self.days:
            for sp in names:
                start = day["start"].get(sp, 0)
                sd = day["starv"].get(sp, 0)
                over = start > 0 and sd > float(cfg["flag_day_fraction"]) * start
                row = {"day": day["day"], "species": sp, "ticks_observed": day["ticks"], "start_living": start, "starvation_deaths": sd, "other_deaths": day["other"].get(sp, 0), "births": day["births"].get(sp, 0),
                       "starvation_rate": (sd / start) if start else None, "crossings": day["cross"].get(sp, 0), "weakened_body_days": day["weak"].get(sp, 0) / self.tpd, "flag": bool(over)}
                if start or sd or row["crossings"] or row["births"] or row["other_deaths"] or row["weakened_body_days"]:
                    day_rows.append(row)
                if over and bearing_of_sp.get(sp) and t0.get(sp, 0) >= int(cfg["min_group_size"]):
                    flags.append({"flag": "DAY_STARVATION_OVER_FRACTION", "species": sp, "day": day["day"], "starvation_deaths": sd, "start_living": start})
        fu = sorted(self.free_users.values(), key=lambda u: u["eid"])
        fg = defaultdict(lambda: {"users": 0, "meals": 0, "with_alt": 0, "without_alt": 0, "unknown_alt": 0})
        for u in fu:
            s_ = fg[u["species"]]
            s_["users"] += 1
            for k in ("meals", "with_alt", "without_alt", "unknown_alt"):
                s_[k] += u[k]
        return {"groups": groups, "days": day_rows, "flags": flags, "all_accounting_closes": all_close,
                "crossings": {"episodes": len(self.eps), "episode_rows": self.eps, "unresolved": [e for e in self.eps if not e["resolved"]][: self.cap], "unresolved_count": sum(1 for e in self.eps if not e["resolved"]),
                              "resolved_count": sum(1 for e in self.eps if e["resolved"])},
                "free_meals": {"by_species": dict(fg), "users": fu, "user_count": len(fu), "rows": self.free_rows, "total_unbacked": self.c["drops_unbacked"], "total_backed": self.c["drops_backed"]},
                "drops_without_update_rows": self.dwu_rows, "apply_calls": self.apply_calls, "species_by_id": {str(k): v for k, v in sorted(self.gcache.items())},
                "starvation_death_rows": self.death_rows, "counts": dict(self.c), "observed": self.observed}


def inject_no_replay_if_recording_off():
    """Under SIM_OBS_MODE=OFF also inject the kernel flag `no_replay` (a wrapper over Kernel.__init__, no source file changes), because the observability variables alone keep the replay chunks. COPIED from the
    approved births kit (tools/rpg_measure/births_child.py at rpg-ubuntu-wild-births-impl 1f2ac1a7d). Applied in PLAIN mode too, so the twin and the spy run under the same conditions. Returns whether it was injected."""
    if os.environ.get("SIM_OBS_MODE") != "OFF":
        return False
    from src.engine import kernel as kernel_module

    original = kernel_module.Kernel.__init__

    def init(self, *args, **kwargs):
        flags = dict(kwargs.get("flags") or {})
        flags["no_replay"] = True
        kwargs["flags"] = flags
        return original(self, *args, **kwargs)

    kernel_module.Kernel.__init__ = init
    return True


WATCHDOG_LOGGER = "src.observability.alerts.sinks"
WATCHDOG_PREFIX = "[ALERT] type=WatchdogTrip"


def governor_pin(kernel):
    """v3.5: is the kernel's wall-clock reading pinned? `signals_zeroed` is the Kernel's own answer (`signal_source.signals_are_zeroed(audit_mode, governor)`: audit_mode, or a governor with `zeroes_signals`);
    pinned = signals zeroed AND (the governor is PinnedNormalGovernor OR audit_mode is on). Printed per cell; the WatchdogTrip exemption applies only when True."""
    gov = getattr(kernel, "_governor", None)
    name = type(gov).__name__ if gov is not None else None
    audit = bool(getattr(kernel, "_audit_mode", False))
    zeroed = bool(getattr(kernel, "_signals_zeroed", False))
    return {"governor": name, "governor_zeroes_signals": bool(getattr(gov, "zeroes_signals", False)), "audit_mode": audit, "signals_zeroed": zeroed, "pinned": bool(zeroed and (name == "PinnedNormalGovernor" or audit))}


class ErrCounter(logging.Handler):
    """v3.5: counts ERROR+ log records. A record whose logger is exactly `src.observability.alerts.sinks` AND whose message starts with `[ALERT] type=WatchdogTrip` is COUNTED SEPARATELY (watchdog trips) and is not
    a logging error, but ONLY when the kernel's wall-clock reading is pinned (`pinned`); otherwise it is a logging error like any other. Every other ERROR+ record is a logging error."""

    def __init__(self, cap, pinned, tick=lambda: None):
        super().__init__(level=logging.ERROR)
        self.cap, self.pinned, self.tick = cap, bool(pinned), tick
        self.errors, self.rows, self.trips, self.trip_rows = 0, [], 0, []

    def emit(self, record):
        msg = record.getMessage()
        row = {"logger": record.name, "level": record.levelname, "message": msg[:300], "tick": self.tick()}
        if self.pinned and record.name == WATCHDOG_LOGGER and msg.startswith(WATCHDOG_PREFIX):
            self.trips += 1
            if len(self.trip_rows) < self.cap:
                self.trip_rows.append(row)
            return
        self.errors += 1
        if len(self.rows) < self.cap:
            self.rows.append(row)


def build_step_probe():
    """v3.4, report-only: the (entity, state) -> None | "non_coin" | "at_centre" | "leash" | "elsewhere" probe built from the tree's own functions, or None on a tree without them (an older base): the column then
    stays None and the run never fails. Module level so the forced seek_work control uses the SAME definition. READ-ONLY by intent; see the kit notes on the state caches the engine's own spatial helpers fill."""
    try:
        from src.ai.goals.opening_steps import first_open_step
        from src.ai.goals.ways import inn_in_reach
        from src.core.combat_constants import RETREAT_ARRIVAL_RADIUS
        from src.engine.need_pull import need_is_pressing
        from src.engine.rpg_depth import LeashService
        from src.engine.serves import keeps_coin
        from src.engine.service_admission import admits
    except Exception:
        return None

    def step_probe(ent, state):
        """None unless the subject is an escalated-hunger subject with NO open way (an inn the payment law admits) and NO open opening step; then where it is: non_coin, at the centre, closed by the leash, elsewhere."""
        if not need_is_pressing(ent.biological.hunger, 0.0):
            return None
        if inn_in_reach(ent, state) is not None and admits(ent, "EAT"):
            return None
        if first_open_step(ent, state) is not None:
            return None
        if not keeps_coin(ent):
            return "non_coin"  # SEEK_WORK is for a coin-keeper only: checked BEFORE the centre, so "elsewhere" is only a coin-keeper away from the centre, inside its leash, with nothing open (the SEEK_WORK failure case)
        cx, cy = float(state.town_center[0]), float(state.town_center[1])
        px, py = ent.navigation.position
        if abs(cx - px) + abs(cy - py) <= RETREAT_ARRIVAL_RADIUS:
            return "at_centre"
        if not LeashService.way_in_range(ent, (cx, cy)):
            return "leash"
        return "elsewhere"

    return step_probe


def main(argv):
    world, seed, ticks, out = argv[0], int(argv[1]), int(argv[2]), argv[3]
    mode_arg = argv[4] if len(argv) > 4 else None
    plain = mode_arg == "PLAIN"
    want = None if plain else mode_arg
    import importlib.util
    import logging

    from src.observability.config import ObservabilityConfig, ObservabilityMode

    if ObservabilityConfig.get_mode() != ObservabilityMode.OFF:
        print("NOT_OFF hunger_spy runs only with SIM_OBS_MODE=OFF and RPG_OBS_MODE=OFF: with recording on the kernel feeds the same RunLedger counters a second time and the run is 2.9x slower")
        return 2
    no_replay = inject_no_replay_if_recording_off()
    from src.engine.checkpoint import CanonicalStateHasher
    from tools.test_architecture.rpg_gate_run import build_kernel

    run_id = f"rpghunger_{world}_{seed}_{os.getpid()}"
    kernel = build_kernel(world, seed, run_id)
    if getattr(kernel, "_audit_mode", None) is not True or getattr(kernel, "_no_frame_pacing", None) is not True:
        print("BAD_BUILD")
        return 2
    cur = {"tick": 0}
    pp_path = Path("tools") / "test_architecture" / "pinned_runner.py"
    spec = importlib.util.spec_from_file_location("_hunger_pinned_runner", pp_path)
    pinned_runner = importlib.util.module_from_spec(spec)
    sys.modules["_hunger_pinned_runner"] = pinned_runner  # a @dataclass in the module reads sys.modules[cls.__module__]; register BEFORE exec_module
    spec.loader.exec_module(pinned_runner)
    manifest_path = Path("data") / "runs" / run_id / "run_manifest.json"
    if manifest_path.exists():
        evidence = pinned_runner.read_manifest(manifest_path)
    else:  # recording OFF may write no manifest: derive the conditions from the kernel as the approved births kit does
        from tools.rpg_measure import arm_child

        evidence = {"run_conditions": arm_child._derived_conditions(kernel)}
    verdict = pinned_runner.classify_manifest(evidence)
    if not verdict.pinned:
        print("NOT_PINNED " + "; ".join(verdict.differences))
        return 2
    cfg = load_config()
    pin = governor_pin(kernel)
    err = ErrCounter(cfg["row_cap"], pin["pinned"], lambda: cur["tick"])
    logging.getLogger().addHandler(err)
    header = {"profile": getattr(kernel._profile, "name", None), "world": world, "seed": seed, "config_sha256": cfg["_sha256"], "citation": cfg["citation"], "obs_mode": "OFF", "no_replay_injected": no_replay}
    print("HEADER " + json.dumps(header))

    exc = Counter()
    exc_rows = defaultdict(list)

    def note(hook):
        exc[hook] += 1
        if len(exc_rows[hook]) < 20:
            et, ev, tb = sys.exc_info()
            while tb is not None and tb.tb_next is not None:
                tb = tb.tb_next
            fr = f"{os.path.basename(tb.tb_frame.f_code.co_filename)}:{tb.tb_lineno}:{tb.tb_frame.f_code.co_name}" if tb is not None else "unknown"
            exc_rows[hook].append({"type": et.__name__ if et else None, "message": str(ev)[:300], "frame": fr, "tick": cur["tick"]})

    obs = None
    mode_breaches = []
    RunLedger = None
    if not plain:
        # Same pattern as the approved births counter (coin_boss_spy 1f2ac1a7d): the kernel does not call RunLedger.observe under recording OFF, so THIS process resets and configures the ledger ONCE after the
        # build (the kernel's own reset runs at construction), wraps ApplyPath.apply_generation, and calls the REAL RunLedger.observe on every apply with the events DISCARDED.
        from src.ai.goals.kind_group import kind_group
        from src.ai.goals.ways import ways_in_reach
        from src.core.species import species_of
        from src.engine.apply import ApplyPath
        from src.engine.biological_needs import need_rates
        from src.observability.run_ledger import RunLedger

        RunLedger.reset_run_state()
        RunLedger.configure(True)
        step_probe = build_step_probe()
        try:
            from src.core.combat_constants import RETREAT_ARRIVAL_RADIUS as arrival_radius
        except Exception:
            arrival_radius = 1.0
        obs = Observer(cfg, species_of, lambda e: need_rates(e)[0], kind_group, ways_in_reach, step_probe=step_probe, arrival_radius=arrival_radius)
        original = ApplyPath.__dict__["apply_generation"].__func__

        def apply_generation(prior_state, update, *args, **kwargs):
            new_state = original(prior_state, update, *args, **kwargs)
            cur["tick"] = new_state.tick
            try:
                mode = ObservabilityConfig.get_mode()
                if mode != ObservabilityMode.OFF:
                    mode_breaches.append({"tick": new_state.tick, "mode": getattr(mode, "value", str(mode))})
            except Exception:
                note("mode_check")
            try:
                RunLedger.observe(prior_state, new_state, update)  # the REAL ledger on the kernel's own objects; the returned events are discarded
            except Exception:
                note("ledger_observe")
            try:
                obs.observe(prior_state, new_state, update)
            except Exception:
                note("observe")
            return new_state

        ApplyPath.apply_generation = staticmethod(apply_generation)

    try:
        for _ in range(ticks):
            cur["tick"] = kernel.state.tick
            kernel.tick_once()
    finally:
        if not plain:
            ApplyPath.apply_generation = staticmethod(original)
        state = kernel.state
        kernel.shutdown()
    final_hash = CanonicalStateHasher.get_hash(state)
    report, crosscheck, engine_match, ledger_payee_missing = None, None, None, None
    if not plain:
        try:
            if ObservabilityConfig.get_mode() != ObservabilityMode.OFF:
                mode_breaches.append({"tick": cur["tick"], "mode": "at finish"})
        except Exception:
            note("mode_check")
        try:
            report = obs.finish(state)
        except Exception:
            note("finish")
        try:
            from src.core.calendar import TICKS_PER_DAY
            from src.engine.starvation import STARVING_LINE, WEAKENED_LINE

            engine_match = {"ticks_per_day": [cfg["ticks_per_day"], TICKS_PER_DAY], "starving_line": [cfg["starving_line"], STARVING_LINE], "weakened_line": [cfg["weakened_line"], WEAKENED_LINE]}
            engine_match["agree"] = all(float(v[0]) == float(v[1]) for v in engine_match.values() if isinstance(v, list))
        except Exception:
            note("engine_match")
        try:
            payload = RunLedger.tally_event().payload  # the ledger's PUBLIC tally; no private field is read
            RunLedger.reset_run_state()  # nothing stays behind in the class-level counters
            drops, deaths = dict(payload["hunger_drops"]), dict(payload["deaths"])
            pm = payload.get("payee_missing")  # the coin fix's committed no-payee count; absent on older trees
            ledger_payee_missing = None if pm is None else int(sum(pm.values()))
            l_back = sum(n for k, n in drops.items() if k.endswith("|with_accepted_transfer"))
            l_free = sum(n for k, n in drops.items() if k.endswith("|without_transfer"))
            l_starv = sum(n for k, n in deaths.items() if k.endswith("|STARVATION"))
            mine_starv = sum(g["starvation_deaths"] for g in report["groups"]) if report else None
            crosscheck = {"ledger_backed": l_back, "ledger_unbacked": l_free, "ledger_starvation_deaths": l_starv, "spy_backed": obs.c["ledger_view_backed"], "spy_unbacked": obs.c["ledger_view_unbacked"],
                          "spy_starvation_deaths": mine_starv, "agree": bool(report) and l_back == obs.c["ledger_view_backed"] and l_free == obs.c["ledger_view_unbacked"] and l_starv == mine_starv}
        except Exception:
            note("ledger")
    bars = {"observed_ticks": obs.observed if obs else None, "apply_calls": obs.apply_calls if obs else None,
            "accounting_closes": None if report is None else report["all_accounting_closes"], "crosscheck_agrees": None if crosscheck is None else crosscheck["agree"],
            "config_matches_engine": None if engine_match is None else engine_match["agree"], "obs_mode_off_every_apply": None if obs is None else not mode_breaches,
            "groups_assessed": None if report is None else sum(1 for g in report["groups"] if g["assessed"]),
            "drops_without_update": None if obs is None else obs.c["drops_without_update"], "ways_errors": None if obs is None else obs.c["ways_errors"],
            "drops_unbacked": None if obs is None else obs.c["ledger_view_unbacked"],  # V1 free meals: hunger drops with an update and no accepted transfer that moved anything (the ledger's `without_transfer`)
            "no_payee_refusals": None if obs is None else obs.c["no_payee_refusals"], "ledger_payee_missing": ledger_payee_missing,
            "refused_eat_total": None if obs is None else obs.refused_eat_summary()["total"], "refused_eat_subjects": None if obs is None else obs.refused_eat_summary()["subjects"],
            "refused_eat_repeat_pairs": None if obs is None else obs.refused_eat_summary()["repeat_pairs"], "refused_eat_max_per_pair": None if obs is None else obs.refused_eat_summary()["max_per_pair"],
            "step_probe_active": None if obs is None else obs.step_probe is not None, "townreturn_held_at_target": None if obs is None else obs.c["townreturn_held_at_target"],
            "watchdog_trips": err.trips, "governor_pinned": pin["pinned"],
            **{k: (None if obs is None else obs.seek_summary()[k]) for k in ("nostep_non_coin", "seek_ended_removed", "seek_open_at_end", "nostep_at_centre", "nostep_leash", "nostep_elsewhere", "seek_started", "seek_ended_way_closed", "seek_ended_by_meal", "seek_ended_other",
                                                                           "seek_subjects_fed", "seek_subjects_died_unfed", "step_probe_errors")}}
    doc = {"world": world, "seed": seed, "ticks": ticks, "hashseed": os.environ.get("PYTHONHASHSEED"), "plain": plain, "final_hash": final_hash, "match": (None if (plain or want is None) else final_hash == want),
           "exceptions": dict(exc), "exception_rows": {k: v for k, v in exc_rows.items()}, "header": header, "config": {k: v for k, v in cfg.items() if k != "notes"}, "counts": ({} if report is None else report["counts"]),
           "bars": bars, "mode_breaches": mode_breaches[:50], "crosscheck": crosscheck, "engine_match": engine_match, "report": report, "rows_cap": cfg["row_cap"], "logging_errors": err.errors,
           "logging_error_rows": err.rows, "watchdog_trips": {"count": err.trips, "rows": err.trip_rows}, "governor_pin": {**pin, "exemption_applies": pin["pinned"]}, "run_dir": str(Path("data").resolve() / "runs" / run_id), "pinned": "PINNED"}
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(doc, sort_keys=True, default=str), encoding="utf-8")
    print(json.dumps({"final_hash": final_hash, "match": doc["match"], "exceptions": dict(exc), "bars": bars, "flags": None if report is None else report["flags"], "logging_errors": err.errors, "watchdog_trips": err.trips, "governor_pin": pin}))
    if want is not None and final_hash != want:
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
