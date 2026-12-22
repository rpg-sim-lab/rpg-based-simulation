"""Predation pair counts, base against head, and the STOP for a new same-species or person-on-person predation pair on head. Stdlib only.

A cell's records are ``{"kills": [{"attacker", "victim", "relation", "feeding", "kills", "first_tick"}], "people": [species], "no_attacker": n, "ticks": n, "observed": n}``. A predation pair is a
kill row with ``feeding`` true. Every kill row is counted per world, pooled over seeds, whatever its relation.
"""
from __future__ import annotations

import re
from collections import Counter
from typing import Any, Dict, List, Mapping, Set, Tuple

_LABEL = re.compile(r"^cells_(base|head)_(.+)_s(\d+)$")


def summarise(cells: Mapping[str, Dict[str, Any]]) -> Dict[str, List[str]]:
    notes: List[str] = []
    stops: List[str] = []
    counts: Dict[str, Dict[str, Counter]] = {}
    pairs: Dict[str, Dict[str, Set[Tuple[str, str]]]] = {}
    people: Set[str] = set()
    for label, cell in sorted(cells.items()):
        match = _LABEL.match(label)
        if match is None:
            stops.append(f"unknown cell label {label}")
            continue
        arm, world = match.group(1), match.group(2)
        if cell["observed"] != cell["ticks"]:
            stops.append(f"{label}: the spy saw {cell['observed']} of {cell['ticks']} ticks")
        people |= set(cell["people"])
        table = counts.setdefault(world, {"base": Counter(), "head": Counter()})[arm]
        found = pairs.setdefault(world, {"base": set(), "head": set()})[arm]
        for row in cell["kills"]:
            table[(row["attacker"], row["victim"], row["relation"], row["feeding"])] += row["kills"]
            if row["feeding"]:
                found.add((row["attacker"], row["victim"]))
        if cell["no_attacker"]:
            notes.append(f"{label}: {cell['no_attacker']} combat death(s) with no attacker on record, in no pair")
    for world in sorted(counts):
        base, head = counts[world]["base"], counts[world]["head"]
        notes.append(f"===== {world}: kills by attacker and victim species (base -> head)")
        for key in sorted(set(base) | set(head)):
            notes.append(f"   {key[0]} kills {key[1]} relation={key[2]} feeding={key[3]}: {base.get(key, 0)} -> {head.get(key, 0)}")
        for attacker, victim in sorted(pairs[world]["head"] - pairs[world]["base"]):
            if attacker == victim:
                stops.append(f"{world}: new same-species predation pair on head: {attacker} eats {victim}")
            elif attacker in people and victim in people:
                stops.append(f"{world}: new person-on-person predation pair on head: {attacker} eats {victim}")
    return {"notes": notes, "stops": stops}
