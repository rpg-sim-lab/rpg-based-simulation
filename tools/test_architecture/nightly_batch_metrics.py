"""The nightly batch's per-cell numbers, computed in the rpg gate harness child (``--metrics-module``).

The counts come from the run's cause record and its hard-law file. Anything that would make a number wrong raises, so the harness writes a
``no-data`` document and the cell reads "not measured", never zero. The added checks (four hard rules, repeated moves, the state walk) each say
``not_read`` for themselves when their data cannot be read, so the cell's other numbers stay.
"""
from __future__ import annotations

import json
import os
import time
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Mapping, Tuple

from src.ai.goals.kind_group import is_person
from src.content_semantics.faction import get_faction_semantics_service
from src.core.calendar import TICKS_PER_DAY
from src.core.species import species_of
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.serves import TRADES_TRAIT
from src.observability.config import ObservabilityConfig, ObservabilityMode
from src.observability.rpg_gate_metrics import (
    GateDataMissingError,
    _channel,
    _check_food_source,
    _check_meat_books,
    _check_minted_coin,
    _check_unsourced_adds,
    _read_events,
)
from src.observability.run_ledger import LEDGER_LIVE_EVENT, LEDGER_TALLY_EVENT
from tools.rpg_measure import cause_record_reader
from tools.test_architecture import (
    cause_tally,
    nightly_batch_activity,
    nightly_batch_land_towns,
    nightly_batch_logic,
    nightly_batch_mending,
    nightly_batch_power,
    nightly_batch_quests,
    nightly_batch_record,
    nightly_batch_repeat,
    nightly_batch_restarts,
    nightly_batch_state,
)

VIOLATIONS_FILE = "hard_law_violations.jsonl"
EAT_PERSON_WAY = "CORPSE_FOOD"
RULE_EXAMPLES = 2


class NotMeasured(RuntimeError):
    """The cell's numbers cannot be trusted."""


def person_species() -> Dict[str, bool]:
    """Every species in the content -> whether it is a person (the trait ``is_person`` reads)."""
    species = get_faction_semantics_service().repo.species
    return {species_id: TRADES_TRAIT in definition.natural_traits for species_id, definition in species.items()}


def _record_path(run_dir: Path) -> Path:
    directory = ObservabilityConfig.cause_record_dir()
    if not directory:
        raise NotMeasured("no cause record directory is named (OBS_CAUSE_RECORD_DIR)")
    path = Path(directory) / f"cause_record_{run_dir.name}.jsonl"
    if not path.is_file():
        raise NotMeasured(f"the run wrote no cause record at {path}")
    return path


def _person(persons: Mapping[str, bool], species: str) -> bool:
    if species not in persons:
        raise NotMeasured(f"species {species!r} is not in the content, so whether it is a person is unknown")
    return persons[species]


def _check_persons(record: Any, state: Any, persons: Mapping[str, bool]) -> None:
    for entity in state.entities.values():
        if bool(is_person(entity)) != _person(persons, species_of(entity)):
            raise NotMeasured(f"entity {entity.id}: is_person disagrees with its species {species_of(entity)!r}")
    for row in record.of("attack"):
        for side in (row["attacker"], row["victim"]):
            if side["person"] != _person(persons, side["species"]):
                raise NotMeasured(f"attack at tick {row['tick']}: person flag of entity {side['eid']} disagrees with its species")


def _lifetimes(bodies: Mapping[int, Mapping[str, Any]], ends: Mapping[int, int], ticks: int, persons: Mapping[str, bool]) -> Tuple[Dict[str, Dict[str, int]], int]:
    """Per species: bodies present at the start, bodies left at the end and body-ticks; and the people's body-ticks together."""
    out: Dict[str, Dict[str, int]] = {}
    person_ticks = 0
    for eid, body in bodies.items():
        row = out.setdefault(body["species"], {"at_start": 0, "alive_end": 0, "body_ticks": 0})
        at_start = body["tick"] <= 1
        lived = ends.get(eid, ticks) - (0 if at_start else body["tick"])
        row["at_start"] += at_start
        row["alive_end"] += eid not in ends
        row["body_ticks"] += lived
        if _person(persons, body["species"]):
            person_ticks += lived
    return dict(sorted(out.items())), person_ticks


def _ate_and_looted(record: Any, bodies: Mapping[int, Mapping[str, Any]], persons: Mapping[str, bool]) -> Tuple[int, int]:
    """Meals a person took from a person's body, and food loot a person took from one."""
    def both_persons(eater: int, dead: Any) -> bool:
        return all(eid in bodies and _person(persons, bodies[eid]["species"]) for eid in (eater, dead))

    ate = sum(1 for row in record.of("meal") for part in row["ate"] if part["way"] == EAT_PERSON_WAY and both_persons(row["eid"], part.get("dead_eid")))
    looted = sum(1 for row in record.of("loot") if row["food"] and both_persons(row["eid"], row.get("dead_eid")))
    return ate, looted


def hard_law(run_dir: Path) -> List[List[Any]]:
    """``[law id, severity, count, first tick, first entity]`` rows. With the observability mode OFF no law is checked, so no file proves nothing."""
    if ObservabilityConfig.get_mode() == ObservabilityMode.OFF:
        raise NotMeasured("observability mode is OFF: the hard laws were not checked")
    path = run_dir / VIOLATIONS_FILE
    found: Dict[Tuple[str, str], List[Any]] = {}
    for line in path.read_text(encoding="utf-8").splitlines() if path.is_file() else []:
        row = json.loads(line)
        key = (row["law_id"], row["severity"])
        entry = found.setdefault(key, [*key, 0, row["tick"], row["entity_id"]])
        entry[2] += 1
    return [found[key] for key in sorted(found)]


def cell_from_record(record: Any, ticks: int, persons: Mapping[str, bool]) -> Dict[str, Any]:
    unknown = (record.footer or {}).get("unknown_deaths")
    if unknown:
        raise NotMeasured(f"{unknown} death(s) with an unknown cause or no death record")
    bodies = {row["eid"]: row for row in record.of("body")}
    death_rows = record.of("death")
    ends: Dict[int, int] = {}
    for row in death_rows:
        ends.setdefault(row["eid"], row["tick"])
    table = cause_tally.death_table(death_rows)
    problems = cause_tally.table_problems(table, cause_record_reader.deaths(record))
    if problems:
        raise NotMeasured("death tally disagrees with the reader: " + "; ".join(problems))
    species, person_ticks = _lifetimes(bodies, ends, ticks, persons)
    deaths = [row for row in death_rows if row["cause"] != cause_tally.REMOVED]
    pairs: Dict[Tuple[str, str, str], List[int]] = {}  # (killer, victim, cause) -> [count, first tick]
    for row in deaths:
        if row["killer"] and row["killer"]["species"] and _person(persons, row["killer"]["species"]) and _person(persons, row["species"]):
            entry = pairs.setdefault((cause_tally.who(row["killer"]), cause_tally.who(row), row["cause"]), [0, row["tick"]])
            entry[0] += 1
            entry[1] = min(entry[1], row["tick"])
    ate, looted = _ate_and_looted(record, bodies, persons)
    return {
        "deaths": table,
        "removed": len(death_rows) - len(deaths),
        "people_deaths": sum(1 for row in deaths if _person(persons, row["species"])),
        "person_ticks": person_ticks,
        "species": species,
        "townspeople": cause_tally.townspeople(bodies.values(), death_rows, TICKS_PER_DAY),
        "person_pairs": [[killer, victim, count, cause, first] for (killer, victim, cause), (count, first) in sorted(pairs.items())],
        "person_ate_person": ate,
        "person_looted_person_food": looted,
        "ticks_per_day": TICKS_PER_DAY,
    }


def hard_rules(run_artifacts: Any) -> Dict[str, Any]:
    """The rpg gate's V1, V2, V6 and V8 with the gate's own checks: ``{rule: {count, examples}}``, or ``{not_read}`` without the run ledger's tally."""
    try:
        ledger, _ = _channel(_read_events(run_artifacts), LEDGER_LIVE_EVENT, LEDGER_TALLY_EVENT, "run ledger")
        decayed = float(ledger["world_events"].get("meat_decayed_quantity", 0.0))
        found = {"V1": _check_food_source(ledger), "V2": _check_meat_books(ledger, run_artifacts.state, decayed),
                 "V6": _check_minted_coin(ledger), "V8": _check_unsourced_adds(ledger)}
    except (GateDataMissingError, OSError, KeyError, TypeError, ValueError) as exc:
        return {"not_read": f"{type(exc).__name__}: {exc}"}
    return {rule: {"count": count, "examples": examples[:RULE_EXAMPLES]} for rule, (count, examples) in found.items()}


def inheritances(run_artifacts: Any) -> Dict[str, Any]:
    """Accepted and rejected INHERIT transfers from the run ledger's tally, or ``{not_read}`` without it."""
    try:
        ledger, _ = _channel(_read_events(run_artifacts), LEDGER_LIVE_EVENT, LEDGER_TALLY_EVENT, "run ledger")
        return nightly_batch_logic.inheritances(ledger["transfers"])
    except (GateDataMissingError, OSError, KeyError, TypeError, ValueError) as exc:
        return {"not_read": f"{type(exc).__name__}: {exc}"}


def power(run_artifacts: Any, record: Any) -> Dict[str, Any]:
    """The power score numbers (``nightly_batch_power``), or ``{not_read}``. An event file with fewer fight starts than the run counted is refused."""
    started = "combat_engagement_started"
    try:
        events = [event for event in _read_events(run_artifacts) if event.get("event_type") == started]
        stats = getattr(run_artifacts, "event_stats", None)
        counted = stats["by_type"].get(started, 0) if stats else 0
        if len(events) < counted:
            raise ValueError(f"the event file holds {len(events)} {started} row(s) of {counted}")
        living = [(species_of(entity), entity.identity.evolution_level,
                   {"health": entity.combat.max_hp, "attack": entity.combat.atk, "defence": entity.combat.def_stat,
                    "quickness": entity.combat.readiness_speed, "graze": entity.combat.evasion})
                  for _, entity in sorted(run_artifacts.state.entities.items()) if entity.combat.alive and entity.lifecycle.active]
        return nightly_batch_power.power_of(events, record.of("attack"), record.of("death"), living, nightly_batch_power.load_weights(),
                                            nightly_batch_activity.load_settings().power)
    except (GateDataMissingError, OSError, KeyError, TypeError, ValueError, AttributeError) as exc:
        return {"not_read": f"{type(exc).__name__}: {exc}"}


def mending(run_artifacts: Any, record: Any) -> Dict[str, Any]:
    """Mending by day and kind (``nightly_batch_mending``), or ``{not_read}``. An event file with fewer rows than the run counted is refused."""
    try:
        events = [event for event in _read_events(run_artifacts) if event.get("event_type") in nightly_batch_mending.EVENT_TYPES]
        stats = getattr(run_artifacts, "event_stats", None)
        counted = sum(stats["by_type"].get(kind, 0) for kind in nightly_batch_mending.EVENT_TYPES) if stats else 0
        if len(events) < counted:
            raise ValueError(f"the event file holds {len(events)} mending row(s) of {counted}")
        return nightly_batch_mending.count(events, record.of("attack"), record.of("death"), {row["eid"]: row["species"] for row in record.of("body")},
                                           run_artifacts.ticks, TICKS_PER_DAY)
    except (GateDataMissingError, OSError, KeyError, TypeError, ValueError, AttributeError) as exc:
        return {"not_read": f"{type(exc).__name__}: {exc}"}


def restarts(run_artifacts: Any) -> Dict[str, Any]:
    """Acts begun again and again (``nightly_batch_restarts``), or ``{not_read}``. An event file with fewer rows than the run counted is refused."""
    kind = nightly_batch_restarts.EVENT_TYPE
    try:
        events = [event for event in _read_events(run_artifacts) if event.get("event_type") == kind]
        stats = getattr(run_artifacts, "event_stats", None)
        counted = stats["by_type"].get(kind, 0) if stats else 0
        if len(events) < counted:
            raise ValueError(f"the event file holds {len(events)} {kind} row(s) of {counted}")
        record = Path(run_artifacts.run_dir) / nightly_batch_record.RECORD_NAME
        return nightly_batch_restarts.count(nightly_batch_restarts.read_rows(record), events)
    except (GateDataMissingError, OSError, KeyError, TypeError, ValueError, AttributeError) as exc:
        return {"not_read": f"{type(exc).__name__}: {exc}"}


def state_digests(state: Any) -> Dict[str, str]:
    try:
        return nightly_batch_state.field_digests(state)
    except (TypeError, ValueError, AttributeError, IndexError, RuntimeError) as exc:
        return {"not_read": f"{type(exc).__name__}: {exc}"}


def compute(run_artifacts: Any) -> List[Dict[str, Any]]:
    started = time.perf_counter()
    persons = person_species()
    record = cause_record_reader.load(str(_record_path(Path(run_artifacts.run_dir))))
    _check_persons(record, run_artifacts.state, persons)
    cell = cell_from_record(record, run_artifacts.ticks, persons)
    cell["hard_law"] = hard_law(Path(run_artifacts.run_dir))
    cell["final_hash"] = CanonicalStateHasher.get_hash(run_artifacts.state)
    cell["state_digests"] = state_digests(run_artifacts.state)
    cell["hash_seed"] = os.environ.get("PYTHONHASHSEED", "")
    cell["hard_rules"] = hard_rules(run_artifacts)
    cell["repeated_moves"] = nightly_batch_repeat.repeated_moves(run_artifacts)
    cell["quests"] = nightly_batch_quests.quests(run_artifacts)
    cell["land_towns"] = nightly_batch_land_towns.land_towns(run_artifacts)
    cell["power"] = power(run_artifacts, record)
    cell["mending"] = mending(run_artifacts, record)
    cell["restarts"] = restarts(run_artifacts)
    cell["ticks"] = run_artifacts.ticks
    cell["inheritances"] = inheritances(run_artifacts)
    cell["dead_acts"] = nightly_batch_logic.dead_acts(record, Path(run_artifacts.run_dir), run_artifacts.ticks, run_artifacts.state)
    stats = getattr(run_artifacts, "event_stats", None)
    if stats:  # without them the cell has no "events" and every watch line reads "not read" for it
        cell["events"] = dict(sorted(stats["by_type"].items()))
        cell["rows"] = dict(sorted(Counter(row["type"] for row in record.rows).items()))
        cell["events_lost"] = {"shed": stats["shed"], "queue": stats["queue"]}
    cell["compute_seconds"] = round(time.perf_counter() - started, 3)
    return [cell]


def pool(docs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """The batch is compared per cell (nightly_batch_compare), so a world has no pooled metric."""
    return []
