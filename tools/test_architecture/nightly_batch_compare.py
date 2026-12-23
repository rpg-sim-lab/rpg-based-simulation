"""Compare two sides of the nightly batch with the trial's two stop rules (#634 comment 7952322902, sections 3 and 4). Standard library only.

A side is one or more batch summaries (``nightly-batch/v1``), so 8 seeds can be compared with 16. Per world: a species is lost in a share of
seeds at least 5/8 higher, or people's deaths are up / person-days down at the 1% level (one-sided, pooled-variance t-test, unpaired by seed).
A world with a cell that was not measured is not judged and the report is red; it is never read as zero deaths or a survivor.
"""
from __future__ import annotations

import math
import statistics
from fractions import Fraction
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

SCHEMA = "nightly-batch/v1"
LOST_SHARE = Fraction(5, 8)
LEVEL = 0.01
POWER = 0.8
REMOVED = "REMOVED"

Side = Sequence[Mapping[str, Any]]


def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction of the incomplete beta function (Lentz)."""
    tiny, c, d = 1e-300, 1.0, 1.0 - (a + b) * x / (a + 1.0)
    d = 1.0 / (d if abs(d) > tiny else tiny)
    out = d
    for m in range(1, 300):
        for num in (m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)), -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))):
            d = 1.0 + num * d
            d = 1.0 / (d if abs(d) > tiny else tiny)
            c = 1.0 + num / c
            c = c if abs(c) > tiny else tiny
            out *= d * c
        if abs(d * c - 1.0) < 1e-14:
            break
    return out


def t_upper_tail(t: float, df: int) -> float:
    """P(T > t) for Student's t with ``df`` degrees of freedom, ``t`` > 0."""
    x, a, b = df / (df + t * t), df / 2.0, 0.5
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1) / (a + b + 2):
        return 0.5 * front * _betacf(a, b, x) / a
    return 0.5 * (1.0 - front * _betacf(b, a, 1.0 - x) / b)


def t_critical(df: int, tail: float) -> float:
    """The t with P(T > t) = ``tail`` (< 0.5)."""
    low, high = 1e-9, 1e3
    for _ in range(100):
        middle = (low + high) / 2
        low, high = (middle, high) if t_upper_tail(middle, df) > tail else (low, middle)
    return low


def detectable_share(values: Sequence[float]) -> float:
    """The shift of the mean, as a share of it, that two sides of this size and spread catch 4 times in 5 at the alarm level."""
    seeds = len(values)
    df = 2 * seeds - 2
    return (t_critical(df, LEVEL) + t_critical(df, 1 - POWER)) * statistics.stdev(values) * math.sqrt(2 / seeds) / statistics.fmean(values)


def worse_at_level(new: Sequence[float], ref: Sequence[float], higher_is_worse: bool) -> bool:
    """One-sided test that ``new`` is worse than ``ref``. With no spread on either side, any worse mean counts."""
    gap = statistics.fmean(new) - statistics.fmean(ref)
    gap = gap if higher_is_worse else -gap
    if gap <= 0:
        return False
    df = len(new) + len(ref) - 2
    pooled = (statistics.variance(new) * (len(new) - 1) + statistics.variance(ref) * (len(ref) - 1)) / df
    if pooled == 0:
        return True
    return t_upper_tail(gap / math.sqrt(pooled * (1 / len(new) + 1 / len(ref))), df) < LEVEL


def cells_of(side: Side, world: str) -> List[Tuple[int, Mapping[str, Any]]]:
    return [(cell["seed"], cell) for summary in side for cell in summary["cells"] if cell["world"] == world]


def worlds_of(side: Side) -> List[str]:
    return sorted({cell["world"] for summary in side for cell in summary["cells"]})


def not_measured(side: Side, world: str) -> List[str]:
    cells = cells_of(side, world)
    if len(cells) < 2:
        return [f"{world}: fewer than 2 cells"]
    return [f"{world} seed {seed}: {cell['error']}" for seed, cell in cells if "error" in cell]


def lost_share(side: Side, world: str, species: str) -> Optional[Fraction]:
    """Share of the measured seeds that started with the species and ended without it; None when none started with it."""
    rows = [cell["species"][species] for _, cell in cells_of(side, world) if cell.get("species", {}).get(species, {}).get("at_start")]
    return Fraction(sum(1 for row in rows if not row["alive_end"]), len(rows)) if rows else None


def species_of_side(side: Side, world: str) -> List[str]:
    return sorted({name for _, cell in cells_of(side, world) for name in cell.get("species", {})})


def cannot_fire(ref: Side) -> List[str]:
    """Species the extinction rule can no longer catch against ``ref``: already lost in so many seeds that no new share is 5/8 higher."""
    out = []
    for world in worlds_of(ref):
        for species in species_of_side(ref, world):
            share = lost_share(ref, world, species)
            if share is not None and 1 - share < LOST_SHARE:
                out.append(f"{world}: {species} (lost in {share} of seeds)")
    return out


def judge_world(new: Side, ref: Side, world: str) -> List[str]:
    """The alarms of one world, both rules."""
    alarms = []
    for species in species_of_side(new, world):
        mine, theirs = lost_share(new, world, species), lost_share(ref, world, species)
        if mine is not None and theirs is not None and mine - theirs >= LOST_SHARE:
            alarms.append(f"{world}: {species} died out in {mine} of seeds, reference {theirs}")
    for key, higher_is_worse, name in (("people_deaths", True, "people's deaths up"), ("person_ticks", False, "person-days down")):
        mine_values = [cell[key] for _, cell in cells_of(new, world)]
        ref_values = [cell[key] for _, cell in cells_of(ref, world)]
        if worse_at_level(mine_values, ref_values, higher_is_worse):
            alarms.append(f"{world}: {name}, mean {_shown(key, new, mine_values)} against {_shown(key, ref, ref_values)}")
    return alarms


def _ticks_per_day(side: Side) -> int:
    return next(cell["ticks_per_day"] for summary in side for cell in summary["cells"] if "ticks_per_day" in cell)


def _shown(key: str, side: Side, values: Sequence[float]) -> str:
    mean = statistics.fmean(values)
    return f"{mean / _ticks_per_day(side):.1f} days" if key == "person_ticks" else f"{mean:.1f}"


def judge(new: Side, ref: Side) -> Tuple[List[str], List[str]]:
    """(alarms, not judged) of the new side against one reference side."""
    alarms: List[str] = []
    skipped: List[str] = []
    for world in sorted(set(worlds_of(new)) | set(worlds_of(ref))):
        bad = not_measured(new, world) + [f"reference {line}" for line in not_measured(ref, world)]
        if bad:
            skipped += bad
        else:
            alarms += judge_world(new, ref, world)
    return alarms, skipped


def pairs_of(side: Side) -> set:
    return {(row[0], row[1]) for summary in side for cell in summary["cells"] for row in cell.get("person_pairs", [])}


def defects(new: Side) -> List[str]:
    """What is an alarm without a comparison: people eating people and a hard-law ERROR."""
    out = []
    for summary in new:
        for cell in summary["cells"]:
            label = f"{cell['world']} seed {cell['seed']}"
            if cell.get("person_ate_person"):
                out.append(f"{label}: a person ate from a person's body {cell['person_ate_person']} time(s)")
            out += [f"{label}: hard law {law} ERROR x{count}, first at tick {tick}, entity {entity}"
                    for law, severity, count, tick, entity in cell.get("hard_law", []) if severity == "ERROR"]
    return out


def new_pair_lines(new: Side, references: Sequence[Side]) -> List[str]:
    """Person-on-person pairs on no reference side, one line per cell and cause. Read by hand, never an alarm (#1093 comment 7958564976).

    A ``person_pairs`` row is ``[killer, victim, count, cause, first tick]``; documents of the first batches have only the first three.
    """
    if not references:
        return []
    known = set().union(*(pairs_of(side) for side in references))
    lines = []
    for summary in new:
        for cell in summary["cells"]:
            for killer, victim, count, *more in cell.get("person_pairs", []):
                if (killer, victim) not in known:
                    cause, tick = more if more else ("not recorded", "not recorded")
                    lines.append(f"{cell['world']} seed {cell['seed']}: first tick {tick}, {killer} killed {victim}, cause {cause}, count {count}")
    return lines


def changed_hashes(new: Side, ref: Side) -> List[str]:
    before = {(c["world"], c["seed"]): c.get("final_hash") for s in ref for c in s["cells"]}
    return [f"{c['world']} seed {c['seed']}" for s in new for c in s["cells"]
            if c.get("final_hash") and before.get((c["world"], c["seed"])) not in (None, c["final_hash"])]


def repeat_differences(first: Mapping[str, Any], second: Mapping[str, Any]) -> List[str]:
    """Every difference between two batches of the same commit, per cell."""
    a, b = ({(c["world"], c["seed"]): c for c in s["cells"]} for s in (first, second))
    out = []
    for key in sorted(set(a) | set(b)):
        left, right = a.get(key), b.get(key)
        label = f"{key[0]} seed {key[1]}"
        if left is None or right is None or "error" in left or "error" in right:
            out.append(f"{label}: not measured in both runs")
        elif left != right:
            fields = sorted(k for k in set(left) | set(right) if left.get(k) != right.get(k))
            out.append(f"{label}: {', '.join(fields)} differ; hashes {left['final_hash']} and {right['final_hash']}")
    return out


# ---------------------------------------------------------------- report


def _per_species(side: Side, world: str) -> Dict[str, Tuple[float, float]]:
    """species -> mean (deaths, body-days) per seed."""
    cells = [cell for _, cell in cells_of(side, world) if "error" not in cell]
    out: Dict[str, Tuple[float, float]] = {}
    for name in species_of_side(side, world):
        deaths = sum(row[3] for cell in cells for row in cell["deaths"] if row[0] != REMOVED and row[1].partition("/")[0] == name)
        ticks = sum(cell["species"].get(name, {}).get("body_ticks", 0) for cell in cells)
        out[name] = (deaths / len(cells), ticks / len(cells) / _ticks_per_day(side)) if cells else (0.0, 0.0)
    return out


def _causes(side: Side, world: str) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for _, cell in cells_of(side, world):
        for cause, _, _, count in cell.get("deaths", []):
            out[cause] = out.get(cause, 0) + count
    return dict(sorted(out.items()))


def spread_table(side: Side) -> List[str]:
    """Per world, the spread over seeds of people's deaths and person-days, and the shift each could show."""
    lines = ["| world | seeds | people's deaths mean / sd / min-max / caught 4 in 5 | person-days mean / sd / min-max / caught 4 in 5 |", "|---|---|---|---|"]
    for world in worlds_of(side):
        cells = [cell for _, cell in cells_of(side, world) if "error" not in cell]
        if len(cells) < 2:
            lines.append(f"| {world} | {len(cells)} | not measured | not measured |")
            continue
        columns = []
        for key, scale in (("people_deaths", 1), ("person_ticks", _ticks_per_day(side))):
            values = [cell[key] / scale for cell in cells]
            caught = f"{detectable_share(values):.0%}" if statistics.fmean(values) else "-"
            columns.append(f"{statistics.fmean(values):.1f} / {statistics.stdev(values):.1f} / {min(values):.1f}-{max(values):.1f} / {caught}")
        lines.append(f"| {world} | {len(cells)} | {columns[0]} | {columns[1]} |")
    return lines


def townspeople_halved(side: Side, world: str) -> str:
    """Seeds where humans outside the bandit company end below half their number at tick 1, as ``n of m``. Listed only, never an alarm."""
    rows = [cell.get("townspeople") for _, cell in cells_of(side, world) if "error" not in cell]
    if not rows or None in rows:
        return "not recorded"
    return f"{sum(1 for row in rows if 2 * row['end'] < row['start'])} of {len(rows)}"


def townspeople_lines(side: Side, world: str) -> List[str]:
    """Per seed: townspeople at the end and at the start, their day-1 deaths, and the starting bandits alive at the end of day 1."""
    return [f"  - seed {seed}: {row['end']} of {row['start']} left, {row['day1_deaths']} died on day 1, {row['start_bandits_alive_day1']} starting bandit(s) alive after day 1"
            for seed, row in ((seed, cell.get("townspeople")) for seed, cell in cells_of(side, world)) if row]


def side_facts(side: Side) -> List[str]:
    """What the batch shows on its own: species gone by the last tick, and food a person looted from a person's body."""
    lines = []
    for world in worlds_of(side):
        lost = {name: lost_share(side, world, name) for name in species_of_side(side, world)}
        gone = [f"{name} in {share}" for name, share in lost.items() if share]
        lines.append(f"- {world}: species with no body left at the end (share of seeds): {', '.join(gone) or 'none'}")
        lines.append(f"- {world}: seeds where humans outside bandit_company end below half their starting number: {townspeople_halved(side, world)}")
        lines += townspeople_lines(side, world)
        looted = [f"seed {seed} x{cell['person_looted_person_food']}" for seed, cell in cells_of(side, world) if cell.get("person_looted_person_food")]
        if looted:
            lines.append(f"- {world}: a person looted food from a person's body (listed, not an alarm): {', '.join(looted)}")
    return lines


def detail_lines(new: Side, name: str, ref: Side) -> List[str]:
    lines = [f"### Per species against {name} (mean per seed: deaths, body-days)", "| world | species | new | reference |", "|---|---|---|---|"]
    for world in worlds_of(new):
        mine, theirs = _per_species(new, world), _per_species(ref, world)
        for species in sorted(set(mine) | set(theirs)):
            a, b = mine.get(species, (0.0, 0.0)), theirs.get(species, (0.0, 0.0))
            lines.append(f"| {world} | {species} | {a[0]:.1f}, {a[1]:.1f} | {b[0]:.1f}, {b[1]:.1f} |")
    lines += [f"- causes {world}: new {_causes(new, world)}; reference {_causes(ref, world)}" for world in worlds_of(new)]
    changed = changed_hashes(new, ref)
    lines.append(f"- changed final hashes ({len(changed)}): {', '.join(changed) or 'none'}")
    return lines


def report(new: Side, references: Mapping[str, Side], problems: Sequence[str] = (), figures: str = "") -> Dict[str, Any]:
    """``alarm``: a stop trigger fired. ``red``: an alarm, a cell not measured or a reference that should be there and is not (``problems``)."""
    alarms = defects(new)
    unjudged = [line for world in worlds_of(new) for line in not_measured(new, world)]
    sections: List[str] = []
    for name, ref in references.items():
        found, skipped = judge(new, ref)
        alarms += [f"against {name}: {line}" for line in found]
        unjudged += [f"against {name}: {line}" for line in skipped if line.startswith("reference ")]
        sections += detail_lines(new, name, ref)
        sections.append(f"- humans outside bandit_company under half, reference {name}: " + ", ".join(f"{world} {townspeople_halved(ref, world)}" for world in worlds_of(ref)))
        deaf = cannot_fire(ref)
        sections.append(f"- the extinction rule cannot fire for (against {name}): {', '.join(deaf) or 'no species'}")
    red = bool(alarms or unjudged or problems)
    lines = [f"## Nightly batch: {'RED' if red else 'green'} (head `{new[0]['sha']}`)", f"Compared against: {', '.join(references) or 'nothing'}"]
    for title, items in (("Alarms", alarms), ("Not measured", unjudged), ("Reference problems", problems)):
        lines += [f"### {title}"] + [f"- {item}" for item in items] if items else []
    lines += ["### Spread per world"] + spread_table(new) + ([figures.strip()] if figures else [])
    pairs = new_pair_lines(new, list(references.values()))
    lines += (["### New person pairs (read by hand)"] + [f"- {item}" for item in pairs]) if pairs else []
    lines += ["### This batch"] + side_facts(new) + sections
    return {"alarm": bool(alarms), "red": red, "alarms": alarms, "not_measured": unjudged, "markdown": "\n".join(lines) + "\n"}
