"""Hunger rows, base against head (owner hunger rule, #715 6999193768): the table lines of lane B's ``hunger_rows_table_v2.py``, so a kit run can be compared with that table line by line.

Stdlib only. A cell's records are ``{"ticks", "ticks_per_day", "flag_day_fraction", "days", "groups", "episodes", "first_diff"}``: ``days`` and ``groups`` are the hunger
observer's per species-day and per species rows, ``episodes`` its starving-line episodes, ``first_diff`` (head cells) the first hashed tick that differs from base.
Lines left out of lane B's table: the two per-arm lines (EntityGenerator calls, leash and kit flags), which belong to the leash kit. A FINDING is a head-only unresolved
crossing that starved, or is still unresolved and not censored. A species that goes extinct on head and not on base is returned as a finding for a person to read, not a STOP (owner #1093 7883066824) and not one of the numbered FINDINGS lines.
A STOP is a cell that did not see every tick, or one whose population accounting does not close.
"""
from __future__ import annotations

import re
from collections import Counter
from typing import Any, Dict, List, Mapping, Optional, Tuple

ARMS = ("base", "head")
_LABEL = re.compile(r"^cells_(base|head)_(.+)_s(\d+)$")
_SUMMED = ("start_living", "starvation_deaths", "other_deaths", "crossings", "weakened_body_days")

Cell = Dict[str, Any]


def day_totals(cell: Cell) -> Dict[int, Counter]:
    """day -> totals over the hunger-bearing species."""
    keep = {g["species"] for g in cell["groups"] if g["hunger_bearing"]}
    out: Dict[int, Counter] = {}
    for row in cell["days"]:
        if row["species"] in keep:
            total = out.setdefault(row["day"], Counter())
            for key in _SUMMED:
                total[key] += row[key]
            total["ticks_observed"] = row["ticks_observed"]
            total["flagged_species"] += int(row["flag"])
    return out


def total_text(total: Optional[Counter], flag_fraction: float) -> str:
    if total is None:
        return "absent"
    living, starved = total["start_living"], total["starvation_deaths"]
    rate = f"{100 * starved / living:.1f}%" if living else "-"
    flag = f" FLAG{round(100 * flag_fraction)}" if living and starved > flag_fraction * living else ""
    return (f"living {living} starv {starved} ({rate}) other {total['other_deaths']} x95 {total['crossings']} w85 {total['weakened_body_days']:.2f}"
            f" species_flagged {total['flagged_species']}{flag}")


def unresolved(cell: Cell) -> Dict[Tuple[str, int], Dict[str, Any]]:
    """(eid, crossing tick) -> episode, for every episode that never ended in a backed meal."""
    return {(str(e["eid"]), e["tick"]): e for e in cell["episodes"] if not e["resolved"]}


def label_episode(episode: Mapping[str, Any], ticks: int, ticks_per_day: int) -> Tuple[str, bool]:
    """(label, is a FINDING). Censored: alive at the window end with the crossing inside the last in-world day."""
    outcome = str(episode["outcome"])
    if outcome == "died_STARVATION":
        return "starved", True
    if outcome.startswith("died_") or outcome == "removed":
        return "died of another cause", False
    if outcome == "alive_at_end":
        if episode["tick"] > ticks - ticks_per_day:
            return "censored (crossed within the last day)", False
        return "still unresolved at window end", True
    return f"closed as {outcome} (a later episode carries it)", False


def _cell_lines(world: str, seed: int, cells: Mapping[str, Cell], notes: List[str], findings: List[str]) -> None:
    head = cells["head"]
    notes.append(f"===== {world} s{seed}")
    notes.append(f"   first tick where base and head state hashes differ: {head.get('first_diff')}")
    rows = {arm: day_totals(cells[arm]) for arm in ARMS}
    for day in sorted(set(rows["base"]) | set(rows["head"])):
        ticks = (rows["head"].get(day) or rows["base"].get(day))["ticks_observed"]
        title = f"day {day} ({ticks} ticks)"
        notes.append(f"   {title}: base {total_text(rows['base'].get(day), cells['base']['flag_day_fraction'])}")
        notes.append(f"   {'':{len(title)}}  head {total_text(rows['head'].get(day), head['flag_day_fraction'])}")
    base_u, head_u = unresolved(cells["base"]), unresolved(head)
    base_eids = {k[0] for k in base_u}
    new = [e for k, e in sorted(head_u.items()) if k not in base_u]
    notes.append(f"   unresolved crossings (no backed meal after 95): base {len(base_u)}, head {len(head_u)}; in head and not in base {len(new)}")
    for e in new:
        row = (f"{world} s{seed} eid {e['eid']} {e['species']} crossed tick {e['tick']} ({e['how']}) outcome {e['outcome']} end tick {e['end_tick']} free meals {e['free_meals']}"
               f"; this eid has another unresolved crossing in base: {str(e['eid']) in base_eids}")
        name, is_finding = label_episode(e, head["ticks"], head["ticks_per_day"])
        if is_finding:
            findings.append(f"[{name}] {row}")
        notes.append(f"      {'FINDING' if is_finding else 'info'} [{name}] {row}")


def _pooled_lines(world: str, seeds: List[int], pooled: Mapping[str, List[Cell]], notes: List[str]) -> None:
    arms = [a for a in ARMS if a in pooled]
    notes.append(f"===== POOLED {world}, seeds {seeds}")
    for arm in arms:
        deaths: Counter = Counter()
        starved: Counter = Counter()
        for cell in pooled[arm]:
            for group in cell["groups"]:
                deaths.update(group["deaths_by_cause"])
                starved[group["species"]] += group["starvation_deaths"]
        notes.append(f"   {arm}: deaths by cause {dict(sorted(deaths.items()))}; starvation deaths {dict((k, v) for k, v in sorted(starved.items()) if v)}")
    rows: Dict[Tuple[int, str], Dict[str, Counter]] = {}
    for arm in arms:
        for cell in pooled[arm]:
            for r in cell["days"]:
                total = rows.setdefault((r["day"], r["species"]), {}).setdefault(arm, Counter())
                for key in _SUMMED:
                    total[key] += r[key]
    notes.append("   per day and species (living at start | starvation / other deaths | crossings of 95 | weakened body-days):")
    for key in sorted(rows):
        parts = []
        for arm in arms:
            r = rows[key].get(arm)
            parts.append(f"{arm} " + ("absent" if r is None else f"{r['start_living']} {r['starvation_deaths']}/{r['other_deaths']} x{r['crossings']} w{r['weakened_body_days']:.2f}"))
        notes.append(f"      day {key[0]} {key[1]}: " + " -> ".join(parts))


def _extinct(cell: Cell) -> set:
    return {g["species"] for g in cell["groups"] if g["extinction"]}


def summarise(cells: Mapping[str, Cell]) -> Dict[str, List[str]]:
    notes: List[str] = []
    findings: List[str] = []
    stops: List[str] = []
    extinct: List[str] = []
    matrix: Dict[Tuple[str, int], Dict[str, Cell]] = {}
    for label, cell in cells.items():
        match = _LABEL.match(label)
        if match is None:
            stops.append(f"unknown cell label {label}")
            continue
        arm, world, seed = match.group(1), match.group(2), int(match.group(3))
        matrix.setdefault((world, seed), {})[arm] = cell
        if cell["observed"] != cell["ticks"]:
            stops.append(f"{label}: the spy saw {cell['observed']} of {cell['ticks']} ticks")
        broken = sorted(g["species"] for g in cell["groups"] if not g["accounting_closes"])
        if broken:
            stops.append(f"{label}: population accounting does not close for {', '.join(broken)}")
    pooled: Dict[str, Dict[str, List[Cell]]] = {}
    seeds = sorted({s for _, s in matrix})
    for world, seed in sorted(matrix):
        pair = matrix[(world, seed)]
        if set(pair) != set(ARMS):
            stops.append(f"{world} s{seed}: no {' and '.join(a for a in ARMS if a not in pair)} cell")
            continue
        _cell_lines(world, seed, pair, notes, findings)
        for arm in ARMS:
            pooled.setdefault(world, {}).setdefault(arm, []).append(pair[arm])
        gone = sorted(_extinct(pair["head"]) - _extinct(pair["base"]))
        if gone:
            extinct.append(f"{world} s{seed}: extinct on head and not on base: {', '.join(gone)}")
    for world in sorted(pooled):
        _pooled_lines(world, seeds, pooled[world], notes)
    notes.append(f"===== FINDINGS (head-only unresolved crossings that starved or are still unresolved and not censored): {len(findings)}")
    notes += [f"   {row}" for row in findings]
    return {"notes": notes, "findings": findings + extinct, "stops": stops}
