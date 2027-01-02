"""
src/observability/cause_record.py
───────────────────────────────────────────────────────────────────────────────
TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES

The cause record: one JSONL file per run saying why each body died, ate or was refused, when its hunger crossed a line, and what food it knew of then
(docs/observability/cause_record.md; read by tools/rpg_measure/cause_record_reader.py).

A read-only observer of the two states and the update, on only when ``OBS_CAUSE_RECORD_DIR`` names a directory, in every observability mode. One
instance per ``EventRecorder`` (so per kernel). No simulation state is written; rows are serialised and written off the tick path. It is closed by a
footer of counts, so a partial record never reads as zero.
"""
from __future__ import annotations

import logging
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple, cast

import yaml

from src.ai.goals.food_observation import (
    FOOD_TABOO,
    PRESSING_HUNGER,
    UNEXPLAINED,
    carried_food,
    corpse_meal_refusal,
    distance_to,
    hunger_corpse_target,
    identity_of,
    known_food,
    loot_refusal,
    open_ways,
    refused_carcasses,
    true_food,
)
from src.ai.goals.kind_group import is_person, kind_group
from src.core import need_lines
from src.core.arrival import has_arrived
from src.core.death_cause import DeathCause
from src.core.dirty import get_relevant_entity_ids
from src.core.enums import ReasonCode
from src.core.items import food_class
from src.core.state import AuthoritativeState, EntityState
from src.observability.config import ObservabilityConfig
from src.observability.row_file import RowFile, open_next_free
from src.observability.starvation_watch import (
    EAT_SOURCES,
    WatchSettings,
    is_meal,
    load_watch_settings,
)
from src.observability.tick_facts import (
    KILLED,
    DeathFact,
    attacks,
    blows_of,
    death_fact,
    items_that_left,
    loot_food,
    removal_fact,
    struck_with,
)
from src.observability.xp_facts import xp_row

logger = logging.getLogger(__name__)

SCHEMA_VERSION = 1
SETTINGS_FILE = Path(__file__).resolve().parents[2] / "config" / "simulation_quality" / "cause_record.yaml"
QUEUE_SIZE = 100_000
NEED_HUNGER = "hunger"
# The order of the rows of one tick.
ROW_TYPES = ("header", "body", "death", "meal", "refusal", "line", "food_known", "food_true", "loot", "hunger", "attack", "xp", "level")
COUNTERS = ("errors", "unknown_killers", "unsourced_meals", "unresolved_eat_targets", "unexplained_refusals", "removed_alive")


@dataclass(frozen=True, slots=True)
class CauseSettings:
    """The sample interval and the reach radius, read from config/simulation_quality/cause_record.yaml."""

    hunger_sample_every: int
    food_reach_tiles: int


def load_cause_settings(path: Optional[os.PathLike] = None) -> CauseSettings:
    """The record's settings. Raises on a missing or invalid file: an explicitly requested record must not start half set up."""
    target = Path(path) if path is not None else SETTINGS_FILE
    with open(target, "r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)
    if not isinstance(raw, dict):
        raise ValueError(f"{target}: expected a mapping with hunger_sample_every and food_reach_tiles")
    values = {}
    for name in ("hunger_sample_every", "food_reach_tiles"):
        value = raw.get(name)
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValueError(f"{target}: {name} must be a positive integer, got {value!r}")
        values[name] = value
    return CauseSettings(**values)


class CauseRecord:
    """One run's observer. ``observe`` once per tick, ``close`` once."""

    def __init__(self, directory: str, run_id: str, settings: CauseSettings, watch: WatchSettings) -> None:
        self.run_id = run_id
        self.settings = settings
        self._meal_min_drop = watch.meal_min_drop
        self.lines = {"pressing": PRESSING_HUNGER, "weakened": need_lines.WEAKENED_LINE, "starving": need_lines.STARVING_LINE}
        self._header_sent = False
        self._last_tick = 0
        self._counts: Dict[str, int] = {}
        self._counters: Dict[str, int] = dict.fromkeys(COUNTERS, 0)
        self._bodies: Dict[int, Dict[str, str]] = {}  # identity of every body seen, so a killer that is gone still has its kind
        self._hunger: Dict[int, float] = {}
        self._dead: Set[int] = set()
        self._unrecorded: Set[int] = set()  # dead with no death record yet
        self._unknown_cause = 0
        self._loot_asked: Dict[Tuple[int, int], bool] = {}  # (body, corpse) -> the arrived row is written
        self.file = RowFile(lambda: open_next_free(directory, f"cause_record_{run_id}"), QUEUE_SIZE, "cause record")

    @classmethod
    def open_for(cls, run_id: str) -> Optional["CauseRecord"]:
        """The record for this run, or None when no directory is named. Raises when it is named and the record cannot start."""
        directory = ObservabilityConfig.cause_record_dir()
        if not directory:
            return None
        settings = load_cause_settings()
        watch = load_watch_settings()
        if watch is None:
            raise ValueError("cause record: the starvation watch settings (meal_min_drop) are unavailable")
        return cls(directory, run_id, settings, watch)

    def observe(self, prior: AuthoritativeState, current: AuthoritativeState, update: Any) -> None:
        """Record one tick. Never raises into the tick."""
        try:
            self._last_tick = current.tick
            self._send_header(current.seed)
            rows: List[Dict[str, Any]] = []
            self._bodies_and_deaths(prior, current, rows)
            self._meals_and_loot(prior, current, update, rows)
            self._refusals(prior, current, update, rows)
            self._loot_refusals(prior, current, update, rows)
            self._lines_and_food(prior, current, rows)
            self._samples_and_attacks(prior, current, update, rows)
            self._xp_and_levels(prior, current, update, rows)
            rows.sort(key=lambda r: (ROW_TYPES.index(r["type"]), r["eid"] if "eid" in r else r.get("attacker", {}).get("eid", -1)))
            self._send(rows)
        except Exception:
            if not self._counters["errors"]:
                logger.exception("cause record: observe failed; the tick is unaffected and the footer counts it")
            self._counters["errors"] += 1

    def close(self) -> None:
        """Write the footer and close the file. Never raises into the run's shutdown."""
        try:
            self._send_header(None)
            unrecorded = len(self._unrecorded)  # a later removal does not clear it: the body still died with no record
            footer: Dict[str, Any] = {"type": "footer", "tick": self._last_tick, "counts": dict(sorted(self._counts.items())),
                                      "unknown_deaths": unrecorded + self._unknown_cause, **self._counters}
            self.file.close(footer)
        except Exception:
            logger.exception("cause record: closing failed; the file may have no footer, which the reader refuses")

    def _send_header(self, seed: Optional[int]) -> None:
        if self._header_sent:
            return
        self._header_sent = True
        self._send([{"type": "header", "tick": self._last_tick, "schema_version": SCHEMA_VERSION, "run_id": self.run_id, "seed": seed,
                     "settings": {**asdict(self.settings), "meal_min_drop": self._meal_min_drop}, "lines": {NEED_HUNGER: self.lines}}])

    def _send(self, rows: Iterable[Dict[str, Any]]) -> None:
        for row in rows:
            if self.file.push(row):
                self._counts[row["type"]] = self._counts.get(row["type"], 0) + 1

    # ── bodies and deaths ────────────────────────────────────────────────

    def _identity(self, entity: EntityState) -> Dict[str, str]:
        species, culture = identity_of(entity)
        return {"species": species, "culture": culture}

    def _bodies_and_deaths(self, prior: AuthoritativeState, current: AuthoritativeState, rows: List[Dict[str, Any]]) -> None:
        tick = current.tick
        for eid, entity in current.entities.items():
            if eid not in self._bodies:
                self._bodies[eid] = self._identity(entity)
                rows.append({"type": "body", "tick": tick, "eid": eid, "kind_group": kind_group(entity), "hunger": entity.biological.hunger,
                             "level": entity.identity.evolution_level, **self._bodies[eid]})
            self._death(prior, current, eid, entity, rows)
        for eid, before in prior.entities.items():
            if eid not in current.entities:
                self._removal(prior, current, eid, before, rows)

    def _death(self, prior: AuthoritativeState, current: AuthoritativeState, eid: int, entity: EntityState, rows: List[Dict[str, Any]]) -> None:
        record = entity.lifecycle.death_record
        if record is None:
            before = prior.entities.get(eid)
            if not entity.combat.alive and before is not None and before.combat.alive:
                self._unrecorded.add(eid)
            elif entity.combat.alive:
                self._dead.discard(eid)
                self._unrecorded.discard(eid)
            return
        self._unrecorded.discard(eid)
        if eid in self._dead:
            return
        self._dead.add(eid)
        fact = death_fact(prior, current, eid)
        if fact is None:
            return  # died before the record saw it
        if record.cause is DeathCause.UNKNOWN:
            self._unknown_cause += 1
        row: Dict[str, Any] = {"type": "death", "tick": fact.tick, "eid": eid, "cause": fact.cause, "hazard_kind": fact.hazard_kind,
               "killer": None, "last_attacker": None, "hunger": entity.biological.hunger, **self._identity(entity)}
        if record.cause in KILLED:
            row["killer"] = self._killer(fact)
        else:
            row["last_attacker"] = fact.last_attacker_id
        rows.append(row)

    def _killer(self, fact: DeathFact) -> Optional[Dict[str, Any]]:
        """The fact's killer, else the identity of an attacker seen earlier and gone since; an attacker known to neither is counted."""
        if fact.killer is not None:
            return fact.killer
        attacker_id = fact.last_attacker_id
        identity = self._bodies.get(cast(int, attacker_id))
        if identity is None:
            self._counters["unknown_killers"] += 1
            return None if attacker_id is None else {"eid": attacker_id, "species": None, "culture": None}
        return {"eid": attacker_id, **identity}

    def _removal(self, prior: AuthoritativeState, current: AuthoritativeState, eid: int, before: EntityState, rows: List[Dict[str, Any]]) -> None:
        self._hunger.pop(eid, None)
        if eid in self._dead:
            return
        fact = removal_fact(prior, current, eid)
        if fact is None:
            return
        self._dead.add(eid)
        if before.combat.alive:
            self._counters["removed_alive"] += 1
        rows.append({"type": "death", "tick": fact.tick, "eid": eid, "cause": fact.cause, "hazard_kind": fact.hazard_kind, "killer": fact.killer,
                     "last_attacker": fact.last_attacker_id, "hunger": before.biological.hunger, **self._identity(before)})

    # ── meals and accepted loot ──────────────────────────────────────────

    def _meals_and_loot(self, prior: AuthoritativeState, current: AuthoritativeState, update: Any, rows: List[Dict[str, Any]]) -> None:
        food = self._loot_food(prior, current, update)
        for eid, upd in (update.entity_updates or {}).items():
            entity, before = current.entities.get(eid), prior.entities.get(eid)
            if entity is None or before is None:
                continue
            results = upd.intent_results or []
            if is_meal(before.biological.hunger, entity.biological.hunger, results, self._meal_min_drop):
                rows.append(self._meal_row(prior, current, entity, before, results))
            for result in results:
                if result.accepted and result.source_kind == "CORPSE":
                    rows.append(self._loot(prior, current, eid, result.source_id, food))

    def _ate(self, prior: AuthoritativeState, current: AuthoritativeState, entity: EntityState, results: List[Any]) -> List[Dict[str, Any]]:
        ate: List[Dict[str, Any]] = []
        for result in results:
            if result.accepted and result.source_kind in EAT_SOURCES:
                ate.extend(self._ate_by(prior, current, entity, result.source_kind, result.source_id))
        return ate

    def _ate_by(self, prior: AuthoritativeState, current: AuthoritativeState, entity: EntityState, way: str, source_id: Any) -> List[Dict[str, Any]]:
        """What one accepted meal took, as parts: one per item that left a carried stock or a corpse, one for a node, one for a building."""
        if way in ("CARRIED_FOOD", "CORPSE_FOOD"):
            items = [i for i in items_that_left(prior, current, entity, way, source_id) if food_class(i) is not None]
            source = self._corpse_source(prior, source_id) if way == "CORPSE_FOOD" else {}
            return [{"way": way, "item": item, **source} for item in items]
        if way == "NODE":
            node = prior.resource_nodes.get(cast(int, source_id))
            return [{"way": way, "item": getattr(node, "yields_item", None), "node": source_id, "node_kind": getattr(node, "kind", None)}]
        building = prior.buildings.get(cast(int, source_id))
        return [{"way": way, "item": None, "building": source_id, "building_kind": getattr(building, "kind", None)}]

    @staticmethod
    def _corpse_source(prior: AuthoritativeState, corpse_id: Any) -> Dict[str, Any]:
        corpse = (prior.corpses or {}).get(corpse_id)
        dead_eid = None if corpse is None else corpse.original_entity_id
        dead = prior.entities.get(cast(int, dead_eid)) if dead_eid is not None else None
        return {"corpse": corpse_id, "dead_eid": dead_eid, "species": None if dead is None else identity_of(dead)[0]}

    def _meal_row(self, prior: AuthoritativeState, current: AuthoritativeState, entity: EntityState, before: EntityState, results: List[Any]) -> Dict[str, Any]:
        ate = self._ate(prior, current, entity, results)
        if not ate:
            self._counters["unsourced_meals"] += 1
        return {"type": "meal", "tick": current.tick, "eid": entity.id, "hunger_before": before.biological.hunger, "hunger_after": entity.biological.hunger, "ate": ate}

    @staticmethod
    def _loot_food(prior: AuthoritativeState, current: AuthoritativeState, update: Any) -> Dict[Tuple[int, int], List[dict]]:
        takers = [eid for eid in update.entity_updates or {} if eid in prior.entities and eid in current.entities]
        before = {eid: prior.entities[eid].inventory.items for eid in takers}
        after = {eid: current.entities[eid].inventory.items for eid in takers}
        return loot_food(update, prior.corpses or {}, current.corpses or {}, before, after)

    def _loot(self, prior: AuthoritativeState, current: AuthoritativeState, eid: int, corpse_id: Any, food: Dict[Tuple[int, int], List[dict]]) -> Dict[str, Any]:
        return {"type": "loot", "tick": current.tick, "eid": eid, "food": food.get((eid, corpse_id), []), **self._corpse_source(prior, corpse_id)}

    # ── refusals ─────────────────────────────────────────────────────────

    def _refusals(self, prior: AuthoritativeState, current: AuthoritativeState, update: Any, rows: List[Dict[str, Any]]) -> None:
        derived: Set[int] = set()
        for rejection in update.rejection_events or []:
            eid, target = rejection.actor_id, rejection.target_id
            if rejection.action_kind == "EAT":
                verb = "eat"
            elif str(target).startswith("CORPSE:"):
                verb = "loot"
            else:
                continue
            row = self._emitted_refusal(current, eid, verb, target, getattr(rejection.reason, "value", rejection.reason))
            if verb == "eat" and row["reason"] == ReasonCode.SOURCE_DEPLETED.value:
                if eid in derived:
                    continue  # one failed EAT is one row
                if self._derive_eat(prior, eid, row):
                    derived.add(eid)
            rows.append(row)

    @staticmethod
    def _emitted_refusal(current: AuthoritativeState, eid: int, verb: str, target: Any, reason: Any) -> Dict[str, Any]:
        entity = current.entities.get(eid)
        return {"type": "refusal", "tick": current.tick, "eid": eid, "hunger": None if entity is None else entity.biological.hunger,
                "verb": verb, "target": target, "reason": reason, "basis": "emitted"}

    def _derive_eat(self, prior: AuthoritativeState, eid: int, row: Dict[str, Any]) -> bool:
        """Replace an emitted SOURCE_DEPLETED row by the observer's verdict. False (and the emitted row stands) when no corpse can be named."""
        body = prior.entities.get(eid)
        corpse = None if body is None else hunger_corpse_target(body, prior)
        if body is None or corpse is None:
            row["target"] = None
            self._counters["unresolved_eat_targets"] += 1
            return False
        verdict = corpse_meal_refusal(body, corpse, prior)
        if verdict == UNEXPLAINED:
            self._counters["unexplained_refusals"] += 1
        row.update(target=f"CORPSE:{corpse.id}", emitted_reason=row["reason"], reason=verdict, basis="derived")
        return True

    def _loot_refusals(self, prior: AuthoritativeState, current: AuthoritativeState, update: Any, rows: List[Dict[str, Any]]) -> None:
        for eid in sorted(get_relevant_entity_ids(prior, update, "interactions")):
            body = prior.entities.get(eid)
            if body is None or not body.lifecycle.active:
                continue
            found = loot_refusal(body, update, prior)
            if found is None:
                continue
            corpse, units = found
            arrived = has_arrived(body.navigation.position, corpse.position)
            asked = self._loot_asked.get((eid, corpse.id))
            if asked is not None and (asked or not arrived):
                continue
            self._loot_asked[(eid, corpse.id)] = arrived
            rows.append({"type": "refusal", "tick": current.tick, "eid": eid, "hunger": body.biological.hunger, "verb": "loot",
                         "target": f"CORPSE:{corpse.id}", "reason": FOOD_TABOO, "basis": "derived", "distance": distance_to(body, corpse.position),
                         "arrived": arrived, "units": units, **self._corpse_source(prior, corpse.id)})
        for key in [k for k in self._loot_asked if k[0] not in current.entities or k[1] not in (current.corpses or {})]:
            del self._loot_asked[key]

    # ── lines and food ───────────────────────────────────────────────────

    def _lines_and_food(self, prior: AuthoritativeState, current: AuthoritativeState, rows: List[Dict[str, Any]]) -> None:
        for eid, entity in current.entities.items():
            if not entity.combat.alive:
                continue
            last, now = self._hunger.get(eid, 0.0), entity.biological.hunger
            self._hunger[eid] = now
            if last != now:
                self._crossings(prior, current.tick, eid, (last, now), rows)

    def _crossings(self, prior: AuthoritativeState, tick: int, eid: int, moved: Tuple[float, float], rows: List[Dict[str, Any]]) -> None:
        """A line row per line this body's hunger crossed between two ticks; at the starving line going up, what it knew of to eat."""
        last, now = moved
        before = prior.entities.get(eid)
        for line_id, value in self.lines.items():
            up = last < value <= now
            if not up and not now < value <= last:
                continue
            rows.append({"type": "line", "tick": tick, "eid": eid, "need": NEED_HUNGER, "line": line_id, "direction": "up" if up else "down", "value": now})
            if up and line_id == "starving" and before is not None:
                self._food_rows(before, prior, tick, rows)

    def _food_rows(self, body: EntityState, prior: AuthoritativeState, tick: int, rows: List[Dict[str, Any]]) -> None:
        reach = self.settings.food_reach_tiles

        def place(p: Any) -> Dict[str, Any]:
            return {"id": p.place_id, "kind": p.place_kind, "distance": distance_to(body, p.position)}

        known = [{**place(p), "last_seen": p.last_seen_tick, "in_reach": distance_to(body, p.position) <= reach} for p in known_food(body, prior)]
        rows.append({"type": "food_known", "tick": tick, "eid": body.id, "ways": open_ways(body, prior), "carried": carried_food(body), "places": known,
                     "nearest_in_reach": next((p for p in known if p["in_reach"]), None),
                     "refused_carcasses": [place(p) for p in refused_carcasses(body, prior)]})
        ways, places = true_food(body, prior)
        rows.append({"type": "food_true", "tick": tick, "eid": body.id, "label": "TRUE", "ways": ways,
                     "places": [place(p) for p in places if distance_to(body, p.position) <= reach]})

    # ── samples and attacks ──────────────────────────────────────────────

    def _samples_and_attacks(self, prior: AuthoritativeState, current: AuthoritativeState, update: Any, rows: List[Dict[str, Any]]) -> None:
        if current.tick % self.settings.hunger_sample_every == 0:
            rows.append({"type": "hunger", "tick": current.tick,
                         "hunger": {str(eid): e.biological.hunger for eid, e in current.entities.items() if e.combat.alive}})

        def side(entity: EntityState) -> Dict[str, Any]:
            now = current.entities.get(entity.id, entity)
            return {"eid": entity.id, "species": identity_of(entity)[0], "person": bool(is_person(entity)), "level": now.identity.evolution_level}

        for attacker, victim, outcome, damage in attacks(prior, current, update):
            rows.append({"type": "attack", "tick": current.tick, "attacker": side(attacker), "victim": side(victim), "outcome": outcome, "damage": damage,
                         **struck_with(blows_of(update, attacker.id, victim.id))})

    # ── XP and levels ────────────────────────────────────────────────────

    def _xp_and_levels(self, prior: AuthoritativeState, current: AuthoritativeState, update: Any, rows: List[Dict[str, Any]]) -> None:
        """An xp row per body that was given or gained XP this tick, and a level row per body whose level changed."""
        updates = update.entity_updates or {}
        for eid, entity in current.entities.items():
            before = prior.entities.get(eid)
            if before is None:
                continue
            upd = updates.get(eid)
            row = xp_row(prior.tick, before, entity, () if upd is None else upd.xp_credits)
            if row is not None:
                rows.append({"type": "xp", "tick": current.tick, "eid": eid, **row})
            if before.identity.evolution_level != entity.identity.evolution_level:
                rows.append({"type": "level", "tick": current.tick, "eid": eid, "level": entity.identity.evolution_level, "xp": entity.identity.evolution_points,
                             "attack": entity.combat.atk, "strength": entity.attributes.strength, **self._identity(entity)})
