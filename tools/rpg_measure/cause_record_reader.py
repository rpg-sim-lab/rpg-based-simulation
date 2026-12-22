#!/usr/bin/env python3
"""Answer the usual behaviour-kit questions from one run's cause record (docs/observability/cause_record.md). Standard library only; reads, never writes.

    python3 tools/rpg_measure/cause_record_reader.py trail FILE --entity 30
    python3 tools/rpg_measure/cause_record_reader.py deaths FILE [--entities 3,5]
    python3 tools/rpg_measure/cause_record_reader.py meals FILE [--entity 6]
    python3 tools/rpg_measure/cause_record_reader.py refusals|starvers|need-harm FILE
    python3 tools/rpg_measure/cause_record_reader.py compare BASE NEW

A record with no footer, or whose footer says rows were lost, is refused (``--allow-incomplete`` reads it anyway), so a partial record never reads as zero.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Sequence

SCHEMA_VERSION = 1


class IncompleteRecord(ValueError):
    """The record is not whole."""


@dataclass
class Record:
    header: Dict[str, Any]
    rows: List[Dict[str, Any]]  # without the header and the footer
    footer: Optional[Dict[str, Any]]

    @property
    def last_tick(self) -> int:
        if self.footer is not None:
            return int(self.footer["tick"])
        return max((r["tick"] for r in self.rows), default=0)

    def of(self, row_type: str) -> List[Dict[str, Any]]:
        return [r for r in self.rows if r["type"] == row_type]


def _problems(rows: Sequence[Dict[str, Any]], footer: Optional[Dict[str, Any]], bad_lines: int) -> List[str]:
    found = [f"{bad_lines} unreadable line(s)"] if bad_lines else []
    if footer is None:
        return found + ["no footer (the run did not close the record)"]
    found += [f"{name} = {footer[name]}" for name in ("dropped", "errors", "write_failures") if footer.get(name)]
    if footer.get("rows_enqueued") != footer.get("rows_written"):
        found.append(f"rows_enqueued {footer.get('rows_enqueued')} != rows_written {footer.get('rows_written')}")
    if footer.get("rows_written") != len(rows):
        found.append(f"the file holds {len(rows)} rows, the footer counts {footer.get('rows_written')}")
    return found


def load(path: str, allow_incomplete: bool = False) -> Record:
    rows: List[Dict[str, Any]] = []
    footer: Optional[Dict[str, Any]] = None
    bad = 0
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                bad += 1
                continue
            if row.get("type") == "footer":
                footer = row
            else:
                rows.append(row)
    problems = _problems(rows, footer, bad)
    header = next((r for r in rows if r.get("type") == "header"), None)
    if header is None:
        problems.append("no header")
    elif header.get("schema_version") != SCHEMA_VERSION:
        raise IncompleteRecord(f"{path}: schema version {header.get('schema_version')}, this reader reads {SCHEMA_VERSION}")
    if problems and not allow_incomplete:
        raise IncompleteRecord(f"{path}: {'; '.join(problems)}")
    return Record(header or {}, [r for r in rows if r.get("type") != "header"], footer)


def _species(record: Record) -> Dict[int, str]:
    return {r["eid"]: r["species"] for r in record.of("body")}


def _who(side: Optional[Dict[str, Any]]) -> str:
    return "none" if side is None else f"{side.get('species')}/{side.get('culture')}"


def _tally(keys: Iterable[str]) -> Dict[str, int]:
    return dict(sorted(Counter(keys).items()))


def trail(record: Record, entity: int) -> List[Dict[str, Any]]:
    """Every row about one body, in tick order: its own, the attacks and kills it is a side of, and its hunger samples."""
    out: List[Dict[str, Any]] = []
    for row in record.rows:
        if row["type"] == "hunger":
            if str(entity) in row["hunger"]:
                out.append({"type": "hunger", "tick": row["tick"], "eid": entity, "hunger": row["hunger"][str(entity)]})
        elif row.get("eid") == entity or (row.get("killer") or {}).get("eid") == entity or any((row.get(side) or {}).get("eid") == entity for side in ("attacker", "victim")):
            out.append(row)
    return sorted(out, key=lambda r: r["tick"])


def deaths(record: Record, entities: Optional[Sequence[int]] = None) -> Dict[str, Any]:
    rows = [r for r in record.of("death") if entities is None or r["eid"] in entities]
    return {"total": len(rows), "by_cause": _tally(r["cause"] for r in rows), "by_victim": _tally(_who(r) for r in rows),
            "by_killer": _tally(_who(r["killer"]) for r in rows if r["killer"] is not None), "deaths": rows}


def _eaten(part: Dict[str, Any]) -> str:
    source = part.get("species") or part.get("node_kind") or part.get("building_kind")
    return f"{part['way']}:{part.get('item')}" + (f":{source}" if source else "")


def meals(record: Record, entity: Optional[int] = None) -> Dict[str, Any]:
    rows = [r for r in record.of("meal") if entity is None or r["eid"] == entity]
    parts = [p for r in rows for p in r["ate"]]
    out: Dict[str, Any] = {"total": len(rows), "unsourced": sum(not r["ate"] for r in rows), "by_way": _tally(p["way"] for p in parts),
                           "by_eaten": _tally(_eaten(p) for p in parts)}
    if entity is not None:
        out["meals"] = rows
    return out


def refusals(record: Record) -> List[Dict[str, Any]]:
    """By body, verb, reason and basis, with the first tick."""
    grouped: Dict[tuple, Dict[str, Any]] = {}
    for r in record.of("refusal"):
        key = (r["eid"], r["verb"], str(r["reason"]), r["basis"])
        entry = grouped.setdefault(key, {"eid": key[0], "verb": key[1], "reason": key[2], "basis": key[3], "count": 0, "first_tick": r["tick"]})
        entry["count"] += 1
        entry["first_tick"] = min(entry["first_tick"], r["tick"])
    return [grouped[k] for k in sorted(grouped)]


def starvers(record: Record) -> List[Dict[str, Any]]:
    """Every crossing up of the starving line, with what the body then knew of."""
    species = _species(record)
    known = {(r["eid"], r["tick"]): r for r in record.of("food_known")}
    out = []
    for r in record.of("line"):
        if r["line"] == "starving" and r["direction"] == "up":
            food = known.get((r["eid"], r["tick"]))
            out.append({"eid": r["eid"], "species": species.get(r["eid"]), "tick": r["tick"], "ways": None if food is None else food["ways"],
                        "nearest_in_reach": None if food is None else food["nearest_in_reach"]})
    return out


def need_harm(record: Record) -> Dict[str, Any]:
    """Per species and line: entity-ticks at or above it, and distinct bodies. A body still above at the end counts to the last tick; one that died counts to its death."""
    species = _species(record)
    open_since: Dict[tuple, int] = {}
    ticks: Counter = Counter()
    bodies: Dict[tuple, set] = {}

    def close(key: tuple, until: int) -> None:
        since = open_since.pop(key, None)
        if since is not None:
            ticks[(species.get(key[0]), key[1])] += until - since

    for r in record.rows:
        if r["type"] == "line":
            key = (r["eid"], r["line"])
            if r["direction"] == "up":
                open_since[key] = r["tick"]
                bodies.setdefault((species.get(r["eid"]), r["line"]), set()).add(r["eid"])
            else:
                close(key, r["tick"])
        elif r["type"] == "death":
            for key in [k for k in open_since if k[0] == r["eid"]]:
                close(key, r["tick"])
    for key in list(open_since):
        close(key, record.last_tick + 1)
    out: Dict[str, Any] = {}
    for (kind, line), members in sorted(bodies.items(), key=str):
        out.setdefault(str(kind), {})[line] = {"entity_ticks": ticks[(kind, line)], "bodies": len(members)}
    return out


def _summary(record: Record) -> Dict[str, Any]:
    return {"deaths": {k: v for k, v in deaths(record).items() if k != "deaths"}, "meals": meals(record), "need_harm": need_harm(record)}


def compare(base: Record, new: Record) -> Dict[str, Any]:
    left, right = _summary(base), _summary(new)
    return {name: {"base": left[name], "new": right[name]} for name in left}


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("trail", "deaths", "meals", "refusals", "starvers", "need-harm", "compare"))
    parser.add_argument("files", nargs="+")
    parser.add_argument("--entity", type=int)
    parser.add_argument("--entities", type=lambda s: [int(x) for x in s.split(",")])
    parser.add_argument("--allow-incomplete", action="store_true")
    args = parser.parse_args(argv)
    if len(args.files) != (2 if args.command == "compare" else 1):
        parser.error("compare takes BASE and NEW; every other command takes one file")
    if args.command == "trail" and args.entity is None:
        parser.error("trail needs --entity")
    try:
        records = [load(f, args.allow_incomplete) for f in args.files]
    except (OSError, IncompleteRecord) as exc:
        print(f"cause_record_reader: {exc}", file=sys.stderr)
        return 1
    first = records[0]
    answer = {
        "trail": lambda: trail(first, args.entity), "deaths": lambda: deaths(first, args.entities), "meals": lambda: meals(first, args.entity),
        "refusals": lambda: refusals(first), "starvers": lambda: starvers(first), "need-harm": lambda: need_harm(first),
        "compare": lambda: compare(first, records[1]),
    }[args.command]()
    print(json.dumps(answer, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
