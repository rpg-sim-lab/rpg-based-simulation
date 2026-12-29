"""The daily batch report's hard rules, hash seeds, repeated moves and tick time. Standard library only.

Only a hash-seed difference and a broken hard rule that is not in ``known_rule_breaks`` alarm; repeated moves and tick time are listed. A check with
no data reads "not read" and turns the report red; it is never shown as passed.
"""
from __future__ import annotations

import json
from typing import Any, List, Mapping, NamedTuple, Optional, Sequence

RULES = {"V1": "food source", "V2": "meat books", "V6": "minted coin", "V8": "undeclared spawns"}
NOT_READ = "not read"
QUEST_COUNTS = ("created", "taken", "finished")

Side = Sequence[Mapping[str, Any]]
Known = Mapping[str, Mapping[str, str]]  # world -> rule -> ticket


class Checks(NamedTuple):
    alarms: List[str]
    not_read: List[str]
    lines: List[str]


def _cells(side: Side) -> List[Mapping[str, Any]]:
    """The cells that ran; the others already read "not run" or "failed"."""
    return sorted((c for s in side for c in s["cells"] if "error" not in c), key=lambda c: (c["world"], c["seed"]))


def _find(side: Side, world: str, seed: int) -> Mapping[str, Any]:
    return next((c for c in _cells(side) if c["world"] == world and c["seed"] == seed), {})


def _label(cell: Mapping[str, Any]) -> str:
    return f"{cell['world']} seed {cell['seed']}"


def _why(data: Optional[Mapping[str, Any]]) -> Optional[str]:
    """Why ``data`` cannot be read, or None when it can."""
    if data is None:
        return "not in the cell's document"
    return data.get("not_read")


def _rule_count(cell: Mapping[str, Any], rule: str) -> Optional[int]:
    rules = cell.get("hard_rules")
    return None if rules is None or _why(rules) else rules[rule]["count"]


def _ms_per_tick(cell: Mapping[str, Any]) -> Optional[float]:
    if any(key not in cell for key in ("wall_seconds", "compute_seconds", "ticks")):
        return None
    return (cell["wall_seconds"] - cell["compute_seconds"]) / cell["ticks"] * 1000.0


def _ms(value: Optional[float], missing: str) -> str:
    return missing if value is None else f"{value:.1f}"


def _quest_counts(cell: Mapping[str, Any]) -> List[str]:
    quests = cell.get("quests")
    return [NOT_READ if quests is None or _why(quests) else str(quests[name]) for name in QUEST_COUNTS]


def _table(new: Side, reference: Side) -> List[str]:
    lines = ["| world | seed | " + " | ".join(f"{rule} {name}" for rule, name in RULES.items()) + " | repeated moves | ms per tick | ms per tick, reference | "
             + " | ".join(f"quests {name}" for name in QUEST_COUNTS) + " |",
             "|" + "---|" * (len(RULES) + 5 + len(QUEST_COUNTS))]
    for cell in _cells(new):
        counts = [_rule_count(cell, rule) for rule in RULES]
        moves = cell.get("repeated_moves")
        row = [cell["world"], str(cell["seed"]), *(NOT_READ if n is None else str(n) for n in counts),
               NOT_READ if moves is None or _why(moves) else str(moves["count"]),
               _ms(_ms_per_tick(cell), NOT_READ), _ms(_ms_per_tick(_find(reference, cell["world"], cell["seed"])), "not recorded"), *_quest_counts(cell)]
        lines.append("| " + " | ".join(row) + " |")
    return lines


def _unread_lines(new: Side) -> List[str]:
    out = []
    for cell in _cells(new):
        for name, data in (("hard rules", cell.get("hard_rules")), ("repeated moves", cell.get("repeated_moves")), ("quests", cell.get("quests"))):
            if _why(data):
                out.append(f"{_label(cell)}: {name} not read ({_why(data)})")
        if _ms_per_tick(cell) is None:
            out.append(f"{_label(cell)}: tick time not read (no wall time or compute time)")
    return out


def _fixed_breaks(new: Side, known: Known) -> List[str]:
    """Known entries whose world ran, was read in every cell and no longer breaks the rule."""
    out = []
    for world, entries in sorted(known.items()):
        cells = [cell for cell in _cells(new) if cell["world"] == world]
        out += [f"- {world}: {rule} no longer breaks; remove {ticket} from known_rule_breaks"
                for rule, ticket in sorted(entries.items()) if cells and all(_rule_count(cell, rule) == 0 for cell in cells)]
    return out


def _rules(new: Side, reference: Side, known: Known) -> Checks:
    alarms: List[str] = []
    listed: List[str] = []
    for cell in _cells(new):
        for rule, name in RULES.items():
            count = _rule_count(cell, rule)
            if not count:
                continue
            text = f"{_label(cell)}: {rule} {name} broken x{count}"
            ticket = known.get(cell["world"], {}).get(rule)
            if ticket is None:
                alarms.append(f"{text}, first: {json.dumps(cell['hard_rules'][rule]['examples'][:1], sort_keys=True)}")
                continue
            before = _rule_count(_find(reference, cell["world"], cell["seed"]), rule)
            listed.append(f"- known break, {text}, {ticket}; last batch: {'not recorded' if before is None else before}")
    return Checks(alarms, [], listed + _fixed_breaks(new, known))


def _move_examples(new: Side) -> List[str]:
    lines = []
    for cell in _cells(new):
        moves = cell.get("repeated_moves")
        if moves is not None and not _why(moves):
            lines += [f"- repeated move, {_label(cell)}: body {body}, tick {tick}, target {target}, reason {reason}"
                      for body, tick, target, reason in moves["examples"]]
    return lines


def _pair_problem(pair: Optional[Mapping[str, Any]], normal: Mapping[str, Any]) -> Optional[str]:
    """Why the two sides cannot be compared, or None."""
    if pair is None:
        return "the summary holds no second run"
    if "error" in pair:
        return f"the second run has no numbers: {pair['error']}"
    if not normal:
        return "the same cell did not run in this batch"
    for side in (normal, pair):
        digests = side.get("state_digests")
        if _why(digests) or "final_hash" not in side:
            return _why(digests) or "no final hash"
    if normal.get("hash_seed") == pair.get("hash_seed"):
        return f"both runs had hash seed {pair.get('hash_seed')!r}"
    return None


def _hash_pair(summary: Mapping[str, Any]) -> Checks:
    pair = summary.get("hash_pair")
    # A hand dispatch may leave out the pair's seed: it never counts as a batch, so there is nothing to miss. A batch without a side is red.
    if pair and not summary.get("batch") and pair["seed"] not in summary.get("seeds", [pair["seed"]]):
        return Checks([], [], [f"- hash seeds: not compared, seed {pair['seed']} is not in this run"])
    normal = _find([summary], pair["world"], pair["seed"]) if pair else {}
    problem = _pair_problem(pair, normal)
    if problem:
        where = f" of {_label(pair)}" if pair else ""
        return Checks([], [f"hash seeds{where}: not read ({problem})"], [])
    assert pair is not None  # _pair_problem names a missing pair
    first, second = normal["state_digests"], pair["state_digests"]
    differ = sorted(name for name in set(first) | set(second) if first.get(name) != second.get(name))
    if normal["final_hash"] != pair["final_hash"]:
        differ.append("canonical hash")
    seeds = f"{normal.get('hash_seed')} and {pair.get('hash_seed')}"
    if differ:
        return Checks([f"hash seeds: {_label(normal)} differs between hash seeds {seeds} in: {', '.join(differ)}"], [], [])
    return Checks([], [], [f"- hash seeds: {_label(normal)} equal under {seeds} ({len(first)} state fields and the canonical hash)"])


def evaluate(new: Side, references: Mapping[str, Side], known: Known) -> Checks:
    reference = next(iter(references.values()), [])
    rules = _rules(new, reference, known)
    pairs = [_hash_pair(summary) for summary in new]
    alarms = rules.alarms + [line for pair in pairs for line in pair.alarms]
    not_read = _unread_lines(new) + [line for pair in pairs for line in pair.not_read]
    lines = ["### Checks (hard rules and hash seeds alarm; repeated moves and tick time are listed)"] + _table(new, reference)
    lines += rules.lines + [line for pair in pairs for line in pair.lines] + _move_examples(new)
    return Checks(alarms, not_read, lines)
