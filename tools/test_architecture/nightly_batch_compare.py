"""Compare a daily batch with the last good one and list what it shows (owner #1093 8024911069). Standard library only.

A side is one or more batch summaries (``nightly-batch/v1``). Deaths, extinctions and person-days are lists, read once per milestone; none of them
alarms. The alarms need no comparison: a cell that crashed, a person eating from a person's body, a hard-law ERROR, and those of
``nightly_batch_checks`` (a broken hard rule, a hash-seed difference). A cell that did not run reads "not run", never zero, and the report is red.
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from tools.test_architecture import (
    nightly_batch_checks,
    nightly_batch_logic,
    nightly_batch_record,
)

SCHEMA = "nightly-batch/v1"
REMOVED = "REMOVED"
NOT_COMPARED = ("wall_seconds", "compute_seconds", "events_lost", "review_record")  # the runner's time, queue and kept file (its size holds the run id), not what the simulation did

Side = Sequence[Mapping[str, Any]]


def cells_of(side: Side, world: str) -> List[Tuple[int, Mapping[str, Any]]]:
    return [(cell["seed"], cell) for summary in side for cell in summary["cells"] if cell["world"] == world]


def worlds_of(side: Side) -> List[str]:
    return sorted({cell["world"] for summary in side for cell in summary["cells"]})


def cell_keys(side: Side) -> set:
    return {(cell["world"], cell["seed"]) for summary in side for cell in summary["cells"]}


def cells_of_all(side: Side) -> List[Mapping[str, Any]]:
    return sorted((cell for summary in side for cell in summary["cells"]), key=lambda c: (c["world"], c["seed"]))


def _label(cell: Mapping[str, Any]) -> str:
    return f"{cell['world']} seed {cell['seed']}"


def not_run(new: Side) -> List[str]:
    """Cells with no numbers that did not crash: no document, or one of another commit."""
    return [f"{_label(cell)}: not run ({cell['error']})" for cell in cells_of_all(new) if "error" in cell and "crashed" not in cell]


def lost_species(cell: Mapping[str, Any]) -> List[str]:
    """Species the cell started with and ended without."""
    return sorted(name for name, row in cell.get("species", {}).items() if row.get("at_start") and not row.get("alive_end"))


def species_of_side(side: Side, world: str) -> List[str]:
    return sorted({name for _, cell in cells_of(side, world) for name in cell.get("species", {})})


def _ticks_per_day(side: Side) -> int:
    return next(cell["ticks_per_day"] for summary in side for cell in summary["cells"] if "ticks_per_day" in cell)


def pairs_of(side: Side) -> set:
    return {(row[0], row[1]) for summary in side for cell in summary["cells"] for row in cell.get("person_pairs", [])}


def defects(new: Side) -> List[str]:
    """The alarms: a crashed cell, people eating people and a hard-law ERROR."""
    out = []
    for cell in cells_of_all(new):
        label = _label(cell)
        if "crashed" in cell:
            out.append(f"{label}: the run failed ({cell['crashed']}): {cell['error']}")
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


def _results(cell: Mapping[str, Any]) -> Dict[str, Any]:
    return {k: v for k, v in cell.items() if k not in NOT_COMPARED}


def repeat_differences(first: Mapping[str, Any], second: Mapping[str, Any]) -> List[str]:
    """Every difference between two batches of the same commit, per cell."""
    a, b = ({(c["world"], c["seed"]): c for c in s["cells"]} for s in (first, second))
    out = []
    for key in sorted(set(a) | set(b)):
        left, right = a.get(key), b.get(key)
        label = f"{key[0]} seed {key[1]}"
        if left is None or right is None or "error" in left or "error" in right:
            out.append(f"{label}: not measured in both runs")
        elif _results(left) != _results(right):
            fields = sorted(k for k in set(left) | set(right) if k not in NOT_COMPARED and left.get(k) != right.get(k))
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


def cell_table(new: Side) -> List[str]:
    """One row per world and seed. A cell without numbers reads "not run" or "failed", never 0."""
    lines = ["| world | seed | people's deaths | all deaths | person-days | species with no body left | wall s |", "|---|---|---|---|---|---|---|"]
    for cell in cells_of_all(new):
        wall = f"{cell['wall_seconds']:.0f}" if "wall_seconds" in cell else "not recorded"
        if "error" in cell:
            state = "failed" if "crashed" in cell else "not run"
            lines.append(f"| {cell['world']} | {cell['seed']} | {state} | {state} | {state} | {state} | {wall if 'crashed' in cell else state} |")
            continue
        deaths = sum(row[3] for row in cell["deaths"] if row[0] != REMOVED)
        days = cell["person_ticks"] / cell["ticks_per_day"]
        lines.append(f"| {cell['world']} | {cell['seed']} | {cell['people_deaths']} | {deaths} | {days:.1f} | {', '.join(lost_species(cell)) or 'none'} | {wall} |")
    return lines


def known_loss_lines(known: Mapping[str, Mapping[str, Any]]) -> List[str]:
    """Losses already on record, listed beside their tickets; never flagged."""
    lines = []
    for world, entry in sorted(known.items()):
        tickets, note = ", ".join(entry.get("tickets") or []), entry.get("note") or ""
        lines.append(f"- {world}: " + (f"{tickets} ({note})" if tickets and note else tickets or note or "no ticket"))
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
    """What the batch shows on its own: townspeople, and food a person looted from a person's body."""
    lines = []
    for world in worlds_of(side):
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


def report(new: Side, references: Mapping[str, Side], problems: Sequence[str] = (), known: Optional[Mapping[str, Mapping[str, Any]]] = None,
           known_breaks: Optional[nightly_batch_checks.Known] = None) -> Dict[str, Any]:
    """``alarm``: a defect. ``red``: an alarm, a cell not run, a check not read or a reference that should be there and is not (``problems``)."""
    checks = nightly_batch_checks.evaluate(new, references, known_breaks or {})
    alarms = defects(new) + checks.alarms
    missing = not_run(new)
    red = bool(alarms or missing or checks.not_read or problems)
    compared = ", ".join(references) or ("nothing" if problems else "nothing to compare with yet")
    lines = [f"## Daily batch: {'RED' if red else 'green'} (head `{new[0]['sha']}`)", f"Compared against: {compared}"]
    for title, items in (("Alarms", alarms), ("Not run", missing), ("Not read", checks.not_read), ("Reference problems", problems)):
        lines += [f"### {title}"] + [f"- {item}" for item in items] if items else []
    lines += ["### Deaths, extinctions and person-days (listed; reviewed once per milestone)"] + cell_table(new)
    lines += (["### Known losses"] + known_loss_lines(known)) if known else []
    pairs = new_pair_lines(new, list(references.values()))
    lines += (["### New person pairs (read by hand)"] + [f"- {item}" for item in pairs]) if pairs else []
    lines += checks.lines
    last = next(iter(references.values()), None)
    lines += nightly_batch_logic.report_lines(cells_of_all(new), None if last is None else cells_of_all(last))
    lines += nightly_batch_record.report_lines(cells_of_all(new))
    lines += ["### This batch"] + side_facts(new)
    for name, ref in references.items():
        lines += detail_lines(new, name, ref)
        lines.append(f"- humans outside bandit_company under half, reference {name}: " + ", ".join(f"{world} {townspeople_halved(ref, world)}" for world in worlds_of(ref)))
    return {"alarm": bool(alarms), "red": red, "alarms": alarms, "not_run": missing, "not_read": checks.not_read, "markdown": "\n".join(lines) + "\n"}
