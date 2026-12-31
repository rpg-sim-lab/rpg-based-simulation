"""The page of results, from what ``fit.fit`` returns."""
from __future__ import annotations

import json
from collections.abc import Iterable

from tools.rpg_measure.power_score.arena import STAYS_ON
from tools.rpg_measure.power_score.fit import STATS

#: The goal set before the fit: at most this many wrong in 100 where scores differ by a fifth or more; near-equal scores win this range.
MOST_WRONG_FAR = 10.0
NEAR_EQUAL = (40.0, 60.0)


def read_lines(lines: Iterable[str]) -> tuple[list[dict], list[dict]]:
    """(fight rows, sheets) out of printed ``FIGHT`` and ``SHEET`` lines; other lines are skipped and a sheet printed twice counts once."""
    rows, sheets = [], {}
    for line in lines:
        kind, _, data = line.partition(" ")
        if kind == "FIGHT":
            rows.append(json.loads(data))
        elif kind == "SHEET":
            body = json.loads(data)
            sheets[body["name"]] = body
    return rows, list(sheets.values())


def _all(cells: dict) -> dict:
    """The cells of every gap together: the one line that compares the formulas on the same fights."""
    return {key: sum(cell[key] for cell in cells.values()) for key in ("fights", "wrong")}


def _per_hundred(cell: dict) -> str:
    if not cell["fights"]:
        return "no fight"
    return f"{100.0 * cell['wrong'] / cell['fights']:.1f} of 100 ({cell['fights']} fights)"


def _goal(result: dict) -> list[str]:
    wrong = result["formulas"]["product"]["wrong"]
    far, near = wrong["over 20%"], wrong["under 5%"]
    lines = []
    if far["fights"]:
        share = 100.0 * far["wrong"] / far["fights"]
        lines.append(f"- Gap over 20%: {share:.1f} wrong in 100, goal at most {MOST_WRONG_FAR:.0f}: {'met' if share <= MOST_WRONG_FAR else 'MISSED'}.")
    else:
        lines.append("- Gap over 20%: no fight, so the goal was not tried.")
    if near["fights"]:
        share = 100.0 * (near["fights"] - near["wrong"]) / near["fights"]
        met = NEAR_EQUAL[0] <= share <= NEAR_EQUAL[1]
        lines.append(f"- Gap under 5%: the higher score wins {share:.1f} in 100, goal {NEAR_EQUAL[0]:.0f} to {NEAR_EQUAL[1]:.0f}: {'met' if met else 'MISSED'}.")
    else:
        lines.append("- Gap under 5%: no fight, so the goal was not tried.")
    return lines


def page(result: dict) -> str:
    """The page as markdown."""
    formulas = result["formulas"]
    sheets = {body["name"]: body for body in result["sheets"]}
    lines = ["# A power score tried in arena fights", "",
             f"Fights: {result['fights']}; without a winner: {result['no_winner']}; marked (moved, stopped or levelled): {result['marked']}.",
             f"Fitted on {result['fitted_on']} fights, checked on {result['checked_on']} fights with a body kept aside: {', '.join(result['kept_aside'])}.",
             "", "## What stays switched on during a fight", "", *[f"- {item}" for item in STAYS_ON],
             "", "## Weights", ""]
    for name in ("product", "sum"):
        pairs = ", ".join(f"{stat} {weight:.4g}" for stat, weight in zip(STATS, formulas[name]["weights"]))
        lines.append(f"- {name}: {pairs}")
    lines += ["", "## Wrong winners on fights with a kept-aside body", "", "| gap between scores | product | sum | true_power |", "|---|---|---|---|"]
    for size in formulas["product"]["wrong"]:
        cells = " | ".join(_per_hundred(formulas[name]["wrong"][size]) for name in ("product", "sum", "true_power"))
        lines.append(f"| {size} | {cells} |")
    totals = " | ".join(_per_hundred(_all(formulas[name]["wrong"])) for name in ("product", "sum", "true_power"))
    lines.append(f"| all | {totals} |")
    lines += ["", "## The goal set before (product)", "", *_goal(result), "", "## Ten worst misses of the product", ""]
    for miss in formulas["product"]["worst"]:
        lines.append(f"- {miss['winner']} beat {miss['loser']} {miss['fights']} times with {100 * miss['gap']:.0f}% less score: "
                     f"{json.dumps(sheets[miss['winner']])} against {json.dumps(sheets[miss['loser']])}")
    lines += ["", f"## Circles (A beats B beats C beats A): {len(result['circles'])}", ""]
    lines += [f"- {' beats '.join(circle)} beats {circle[0]}" for circle in result["circles"][:10]]
    lines += ["", "## Bodies, by the product score", "", "| rank | body | score | health | attack | defence | quickness | graze | reach | stamina | true_power |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    for rank, name in enumerate(formulas["product"]["rank"], start=1):
        body = sheets[name]
        stats = " | ".join(f"{body[key]:.4g}" for key in (*STATS, "reach", "stamina", "true_power"))
        lines.append(f"| {rank} | {name} | {formulas['product']['scores'][name]:.4g} | {stats} |")
    return "\n".join(lines) + "\n"
