"""Text timeline over a run's review record (docs/observability/review_record.md). Standard library only; it imports nothing from ``src``.

    python3 tools/rpg_measure/review_record_reader.py itinerary FILE --entity ID [--from T] [--to T]
    python3 tools/rpg_measure/review_record_reader.py route FILE --entity ID [--from T] [--to T] [--format jsonl|csv]
    python3 tools/rpg_measure/review_record_reader.py world FILE [--every N]

Exit code: 0 the record is whole; 3 it is not (a gap, no footer, the size cap, or a loss the footer counts) and what was read is printed; 1 it cannot be read; 2 a wrong command line.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

SCHEMA_VERSION = 1
QUIET_TICKS_THAT_END_A_FIGHT = 3
NOT_WHOLE = 3
UNKNOWN = "UNKNOWN"
ARRIVES = 2  # order within a tick; never read across a gap
ROUTE_COLUMNS = ("tick", "x", "y", "target", "mode", "lodged_in", "goal", "action", "gold", "hp", "level")
LOSS_COUNTS = ("dropped", "errors", "write_failures", "flush_failures")

Bodies = Dict[int, Dict[str, Any]]


class UnreadableRecord(ValueError):
    pass


@dataclass
class Record:
    header: Dict[str, Any]
    kinds: Dict[int, str] = field(default_factory=dict)
    states: Dict[int, Bodies] = field(default_factory=dict)  # recorded tick -> every followed body's fields
    marks: List[Dict[str, Any]] = field(default_factory=list)
    problems: List[str] = field(default_factory=list)
    first_tick: int = 0
    last_tick: int = 0

    def gaps(self) -> List[Tuple[int, int]]:
        out: List[Tuple[int, int]] = []
        if not self.states:
            return out
        for tick in range(self.first_tick, self.last_tick + 1):
            if tick in self.states:
                continue
            if out and out[-1][1] == tick - 1:
                out[-1] = (out[-1][0], tick)
            else:
                out.append((tick, tick))
        return out

    def name(self, body_id: Optional[int]) -> str:
        return "nobody" if body_id is None else f"{self.kinds.get(body_id, UNKNOWN)}#{body_id}"

    def people(self, faction_id: Optional[str]) -> Optional[str]:
        """The faction's name from the header, or its plain id; None where the record says none."""
        return None if faction_id is None else self.header.get("peoples", {}).get(faction_id, faction_id)

    def building(self, building_id: int) -> str:
        kinds = {b["id"]: b["kind"] for b in self.header.get("world", {}).get("buildings", [])}
        return f"{kinds.get(building_id, UNKNOWN)}#{building_id}"

    def place(self, tile: Optional[List[int]]) -> str:
        """A tile, named by the building on it or on one of its four neighbours."""
        if tile is None:
            return "nowhere"
        x, y = tile
        by_tile = {tuple(b["position"]): b["id"] for b in self.header.get("world", {}).get("buildings", [])}
        for near in ((x, y), (x, y - 1), (x + 1, y), (x, y + 1), (x - 1, y)):
            if near in by_tile:
                return f"{self.building(by_tile[near])} ({x},{y})"
        return f"({x},{y})"


def _usable(row: Any) -> bool:
    """A damaged line can still be valid JSON: a row without what its type needs is as unreadable as a cut one."""
    if not isinstance(row, dict):
        return False
    kind = row.get("type")
    if kind in ("key", "tick"):
        return isinstance(row.get("t"), int) and isinstance(row.get("bodies"), dict)
    if kind == "body":
        return "id" in row and "kind" in row
    return kind != "mark" or isinstance(row.get("t"), int)


def _rows(path: str) -> Tuple[List[Dict[str, Any]], int]:
    rows, bad = [], 0
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                bad += 1
                continue
            if _usable(row):
                rows.append(row)
            else:
                bad += 1
    return rows, bad


def load(path: str) -> Record:
    rows, bad = _rows(path)
    if rows and rows[0].get("type") == "footer":
        raise UnreadableRecord(f"{path}: the run recorded no tick")
    if not rows or rows[0].get("type") != "header":
        raise UnreadableRecord(f"{path}: no header")
    if rows[0].get("schema") != SCHEMA_VERSION:
        raise UnreadableRecord(f"{path}: schema {rows[0].get('schema')}, this reader reads {SCHEMA_VERSION}")
    record = Record(header=rows[0])
    footer: Optional[Dict[str, Any]] = None
    seq, stale, current, ticks = rows[0].get("seq", 0), True, {}, []
    for row in rows[1:]:
        kind = row.get("type")
        if row.get("seq") != seq + 1:
            stale = True  # rows are lost: deltas mean nothing until the next full key
        seq = row.get("seq", seq + 1)
        if kind == "footer":
            footer = row
        elif kind == "body":
            record.kinds[row["id"]] = row["kind"]
        elif kind == "mark":
            record.marks.append(row)
        elif kind in ("key", "tick"):
            tick = row["t"]
            if ticks and tick != ticks[-1] + 1:
                stale = True
            ticks.append(tick)
            changed = {int(body_id): fields for body_id, fields in row["bodies"].items()}
            if kind == "key":
                current, stale = changed, False
            elif not stale:
                current = {i: f for i, f in current.items() if f.get("alive", True)}  # a body is not followed after its death tick
                for body_id, fields in changed.items():
                    current[body_id] = {**current.get(body_id, {}), **fields}
            if not stale:
                for mark in reversed(record.marks):
                    if mark["t"] != tick:
                        break
                    if mark.get("kind") == "gone":
                        current.pop(mark["body"], None)
                record.states[tick] = current
    if ticks:
        record.first_tick, record.last_tick = ticks[0], max(ticks[-1], footer["t"] if footer and footer.get("t") is not None else ticks[-1])
    record.problems = _problems(record, footer, bad)
    return record


def _problems(record: Record, footer: Optional[Dict[str, Any]], bad_lines: int) -> List[str]:
    found = [f"{bad_lines} unreadable line(s)"] if bad_lines else []
    if footer is None:
        found.append("the record is not closed: the run is still going or stopped badly")
    else:
        if footer.get("reason") == "size_cap":
            found.append(f"the record stopped at its size cap at tick {footer.get('t')}")
        found += [f"the footer counts {name} = {footer[name]}" for name in LOSS_COUNTS if footer.get(name)]
    return found + [_gap_line(a, b) for a, b in record.gaps()]


def _gap_line(first: int, last: int) -> str:
    return f"ticks {first} to {last} missing"


@dataclass
class Fight:
    pair: Tuple[int, int]
    first: int
    last: int
    hits: int = 0
    damage: Dict[int, int] = field(default_factory=dict)  # by the attacker
    cut_by_gap: bool = False


def fights(record: Record) -> List[Fight]:
    """Hits of one unordered pair; a fight ends when the pair lands no hit for ``QUIET_TICKS_THAT_END_A_FIGHT`` ticks, or at a gap."""
    out: List[Fight] = []
    open_fights: Dict[Tuple[int, int], Fight] = {}
    gaps = record.gaps()
    for mark in record.marks:
        if mark.get("kind") != "fight":
            continue
        a, b = mark["attacker"], mark["victim"]
        pair, tick = (min(a, b), max(a, b)), mark["t"]
        fight = open_fights.get(pair)
        if fight is None or tick - fight.last > QUIET_TICKS_THAT_END_A_FIGHT or any(fight.last < g <= tick for g, _ in gaps):
            fight = open_fights[pair] = Fight(pair, tick, tick)
            out.append(fight)
        fight.last, fight.hits = tick, fight.hits + 1
        fight.damage[a] = fight.damage.get(a, 0) + mark.get("damage", 0)
    for fight in out:
        fight.cut_by_gap = any(fight.last < g <= fight.last + QUIET_TICKS_THAT_END_A_FIGHT for g, _ in gaps)
    return out


@dataclass
class Moment:
    tick: int
    order: int
    text: str
    kind: str = ""  # consecutive moments of one non-empty kind fold into one line
    late: bool = False  # seen after a gap: it happened at this tick or earlier


def _goal(goal: Optional[Dict[str, Any]], record: Record) -> str:
    if goal is None:
        return "none"
    text = f"{goal.get('project_kind') or 'none'}/{goal.get('objective_kind') or 'none'}"
    return text if goal.get("target_body") is None else f"{text} on {record.name(goal['target_body'])}"


def _changes(record: Record, before: Dict[str, Any], after: Dict[str, Any]) -> List[Tuple[int, str, str]]:
    """(order, kind, text) for what differs between two states of one body."""
    out: List[Tuple[int, str, str]] = []
    def differs(name: str) -> bool:
        return before.get(name, UNKNOWN) != after.get(name, UNKNOWN)
    if differs("target") and after.get("target") is not None:
        out.append((1, "target", f"heads to {record.place(after['target'])}"))
    position = after.get("position")
    if position != before.get("position") and position is not None and position in (before.get("target"), after.get("target")):
        out.append((ARRIVES, "", f"arrives at {record.place(position)}"))
    if differs("lodged_in"):
        if after.get("lodged_in") is not None:
            out.append((3, "", f"lodges at {record.building(after['lodged_in'])}"))
        else:
            out.append((3, "", f"leaves {record.building(before['lodged_in'])}" if before.get("lodged_in") is not None else "leaves its lodging"))
    if differs("movement_mode"):
        out.append((4, "", f"mode {after.get('movement_mode', UNKNOWN)}"))
    if differs("goal"):
        out.append((5, "", f"goal {_goal(after.get('goal'), record)}"))
    if differs("faction_id"):
        out.append((6, "", f"people {record.people(before.get('faction_id')) or 'unknown'} -> {record.people(after.get('faction_id')) or 'unknown'}"))
    if differs("level"):
        out.append((6, "", f"level {before.get('level', UNKNOWN)} -> {after.get('level', UNKNOWN)}"))
    if differs("gold"):
        out.append((6, "gold", f"gold {before.get('gold', UNKNOWN)} -> {after.get('gold', UNKNOWN)}"))
    return out


def _mark_moments(record: Record, body_id: int) -> List[Moment]:
    out: List[Moment] = []
    for mark in record.marks:
        if mark.get("body") != body_id:
            continue
        kind, tick = mark.get("kind"), mark["t"]
        if kind == "arrival":
            how = mark.get("how")
            source = how.get("kind", UNKNOWN) if isinstance(how, dict) else UNKNOWN
            parents = ", ".join(record.name(p) for p in how.get("parents", [])) if isinstance(how, dict) else ""
            out.append(Moment(tick, 0, f"born to {parents}" if source == "BIRTH" else f"joins the world ({source})"))
        elif kind == "death":
            killer = f", by {record.name(mark['killer'])}" if mark.get("killer") is not None else ""
            hazard = f", {mark['hazard_kind']}" if mark.get("hazard_kind") else ""
            out.append(Moment(tick, 9, f"dies ({mark.get('cause', UNKNOWN)}{hazard}{killer})"))
        elif kind == "gone":
            out.append(Moment(tick, 9, "is gone, with no death record"))
    for fight in fights(record):
        if body_id not in fight.pair:
            continue
        other = fight.pair[0] if fight.pair[1] == body_id else fight.pair[1]
        tally = f"{fight.hits} hit(s), {fight.damage.get(body_id, 0)} dealt, {fight.damage.get(other, 0)} taken"
        end = f"unknown after tick {fight.last}" if fight.cut_by_gap else "ends"
        if fight.first == fight.last and not fight.cut_by_gap:
            out.append(Moment(fight.first, 7, f"fights {record.name(other)}: {tally}"))
            continue
        out.append(Moment(fight.first, 7, f"fights {record.name(other)}"))
        out.append(Moment(fight.last, 8, f"fight with {record.name(other)} {end}: {tally}"))
    return out


def moments(record: Record, body_id: int) -> List[Moment]:
    out = _mark_moments(record, body_id)
    before: Optional[Tuple[int, Dict[str, Any]]] = None
    last_seen = None
    for tick in sorted(record.states):
        fields = record.states[tick].get(body_id)
        if fields is None:
            continue
        late = last_seen is not None and tick != last_seen + 1
        if before is None:
            if not any(m.tick == tick and m.order == 0 for m in out):
                out.append(Moment(tick, 0, f"first recorded at {record.place(fields.get('position'))}, goal {_goal(fields.get('goal'), record)}"))
        else:
            out += [Moment(tick, order, text, kind, late) for order, kind, text in _changes(record, before[1], fields) if not (late and order == ARRIVES)]
        before, last_seen = (tick, fields), tick
    return sorted(out, key=lambda m: (m.tick, m.order))


def _folded(found: List[Moment]) -> List[str]:
    lines: List[str] = []
    run: List[Moment] = []

    def flush() -> None:
        if not run:
            return
        first, last = run[0], run[-1]
        at = f"by t{first.tick}" if first.late else f"t{first.tick}"
        if len(run) == 1:
            lines.append(f"{at} {first.text}")
        elif first.kind == "gold":
            lines.append(f"{at}-t{last.tick} gold {first.text.split()[1]} -> {last.text.split()[-1]} ({len(run)} changes)")
        else:
            lines.append(f"{at}-t{last.tick} {last.text} (after {len(run) - 1} other target(s))")
        run.clear()

    for moment in found:
        if run and not (moment.kind and moment.kind == run[-1].kind and not moment.late):
            flush()
        run.append(moment)
    flush()
    return lines


def heading(record: Record, body_id: int) -> str:
    """The body's name, its people and the level it was first recorded with; a record from before these were written says unknown."""
    first = next((record.states[t][body_id] for t in sorted(record.states) if body_id in record.states[t]), {})
    people = record.people(first.get("faction_id"))
    return f"{record.name(body_id)}, {'people unknown' if people is None else people}, level {first.get('level', UNKNOWN)}"


def itinerary(record: Record, body_id: int, first: int, last: int) -> List[str]:
    found = [m for m in moments(record, body_id) if first <= m.tick <= last]
    lines: List[str] = []
    for start, end in [(a, b) for a, b in record.gaps() if b >= first and a <= last]:
        lines += _folded([m for m in found if m.tick < start])
        found = [m for m in found if m.tick >= start]
        lines.append(_gap_line(start, end))
    return lines + _folded(found)


def route(record: Record, body_id: int, first: int, last: int) -> List[Dict[str, Any]]:
    out = []
    for tick in sorted(record.states):
        fields = record.states[tick].get(body_id)
        if fields is None or not first <= tick <= last:
            continue
        x, y = fields.get("position") or (UNKNOWN, UNKNOWN)
        goal = fields.get("goal", UNKNOWN)
        out.append({"tick": tick, "x": x, "y": y, "target": fields.get("target", UNKNOWN), "mode": fields.get("movement_mode", UNKNOWN),
                    "lodged_in": fields.get("lodged_in", UNKNOWN), "goal": goal if goal == UNKNOWN else _goal(goal, record),
                    "action": fields.get("work_kind", UNKNOWN), "gold": fields.get("gold", UNKNOWN), "hp": fields.get("hp", UNKNOWN),
                    "level": fields.get("level", UNKNOWN)})
    return out


def world(record: Record, every: int) -> List[str]:
    found_fights = fights(record)
    gaps = record.gaps()
    lines: List[str] = []
    for start in range(record.first_tick, record.last_tick + 1, every):
        end = min(start + every - 1, record.last_tick)
        marks = [m for m in record.marks if start <= m["t"] <= end]
        recorded = [t for t in range(start, end + 1) if t in record.states]
        living = f"{sum(1 for f in record.states[recorded[-1]].values() if f.get('alive', True))} at t{recorded[-1]}" if recorded else UNKNOWN
        causes: Dict[str, int] = {}
        for mark in marks:
            if mark.get("kind") == "death":
                causes[mark.get("cause", UNKNOWN)] = causes.get(mark.get("cause", UNKNOWN), 0) + 1
        births = sum(1 for m in marks if m.get("kind") == "arrival" and isinstance(m.get("how"), dict) and m["how"].get("kind") == "BIRTH")
        by_cause = f" ({', '.join(f'{c} {n}' for c, n in sorted(causes.items()))})" if causes else ""
        lines.append(f"t{start}-{end}: living {living}, born {births}, died {sum(causes.values())}{by_cause}, "
                     f"fights begun {sum(1 for f in found_fights if start <= f.first <= end)}")
        lines += [_gap_line(a, b) for a, b in gaps if start <= a <= end]
    return lines


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("itinerary", "route", "world"):
        command = commands.add_parser(name)
        command.add_argument("file")
        if name == "world":
            command.add_argument("--every", type=int, default=100)
            continue
        command.add_argument("--entity", type=int, required=True)
        command.add_argument("--from", dest="first", type=int, default=0)
        command.add_argument("--to", dest="last", type=int, default=sys.maxsize)
        if name == "route":
            command.add_argument("--format", choices=("jsonl", "csv"), default="jsonl")
    args = parser.parse_args(argv)
    if args.command == "world" and args.every < 1:
        parser.error("--every must be 1 or more")
    try:
        record = load(args.file)
    except (OSError, UnreadableRecord) as error:
        print(error, file=sys.stderr)
        return 1
    if args.command != "world" and not any(args.entity in bodies for bodies in record.states.values()):
        print(f"body {args.entity} is not in {args.file}", file=sys.stderr)
        return 1
    for problem in record.problems:
        print(f"note: {problem}", file=sys.stderr)
    if args.command == "world":
        print("\n".join(world(record, args.every)))
    elif args.command == "itinerary":
        print(heading(record, args.entity))
        print("\n".join(itinerary(record, args.entity, args.first, args.last)))
    elif args.format == "jsonl":
        for row in route(record, args.entity, args.first, args.last):
            print(json.dumps(row))
    else:
        writer = csv.DictWriter(sys.stdout, fieldnames=ROUTE_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(route(record, args.entity, args.first, args.last))
    return NOT_WHOLE if record.problems else 0


if __name__ == "__main__":
    sys.exit(main())
