"""Fit a score to the fight table and check it on bodies the fit never saw.

How the fit works. Each body has some inputs (for the product formula: the logarithms of its stats). Body A's chance to beat body B is
taken to be the logistic curve of ``weight x (A's input - B's input)``, summed over the inputs: equal bodies give one half, and the further
apart the sum, the nearer to 0 or 1. The fit looks for the weights under which the fights that happened are the most likely. A small
penalty on large weights (the ridge term) keeps a weight finite when one stat alone always decides.

Three scores are compared:

* ``product``: score = health^w1 x attack^w2 x (1 + defence)^w3 x quickness^w4 / (1 - graze)^w5
* ``sum``: score = w1 x health + w2 x attack + w3 x defence + w4 x quickness + w5 x graze
* ``true_power``: today's number, with one weight that only says how sharp its difference is

For ``product`` and ``true_power`` the weights are divided by one of them (attack's, or the only one), so that a score reads like a stat: with twice
the attack a body has twice the score. The order of the bodies does not change; how large a gap looks does, so compare formulas on the same fights.
"""
from __future__ import annotations

import math
from collections import Counter
from collections.abc import Callable, Sequence
from itertools import combinations
from typing import Any

#: Every fifth body of the sheets, in their written order, is kept aside before the fit.
KEPT_EVERY = 5
RIDGE = 0.01
STATS = ("health", "attack", "defence", "quickness", "graze")
GAP_BINS = (("under 5%", 0.0), ("5 to 20%", 0.05), ("over 20%", 0.2))
#: The input whose weight becomes 1 in the reported scores (``sum`` keeps its own).
_UNIT_INPUT = {"product": STATS.index("attack"), "true_power": 0}

_Inputs = Callable[[dict], list[float]]


def _product_inputs(body: dict) -> list[float]:
    return [math.log(body["health"]), math.log(body["attack"]), math.log(1.0 + body["defence"]), math.log(body["quickness"]),
            -math.log(1.0 - body["graze"])]


def _sum_inputs(body: dict) -> list[float]:
    return [float(body[stat]) for stat in STATS]


def _true_power_inputs(body: dict) -> list[float]:
    return [math.log(body["true_power"])]


FORMULAS: dict[str, _Inputs] = {"product": _product_inputs, "sum": _sum_inputs, "true_power": _true_power_inputs}


def kept_aside(sheets: Sequence[dict]) -> set[str]:
    """The names of the bodies the fit must not see."""
    return {body["name"] for index, body in enumerate(sheets) if index % KEPT_EVERY == KEPT_EVERY - 1}


def decided(row: dict) -> bool:
    """A fight at the tick limit, or with both dead, has no winner."""
    return row["winner"] in (row["a"], row["b"])


def _logistic(value: float) -> float:
    if value < 0:
        return math.exp(value) / (1.0 + math.exp(value))
    return 1.0 / (1.0 + math.exp(-value))


def _solve(matrix: list[list[float]], vector: list[float]) -> list[float]:
    """Gaussian elimination; the matrix is small and positive thanks to the ridge term."""
    rows = [[*line, value] for line, value in zip(matrix, vector)]
    size = len(rows)
    for column in range(size):
        pivot = max(range(column, size), key=lambda index: abs(rows[index][column]))
        rows[column], rows[pivot] = rows[pivot], rows[column]
        for index in range(size):
            if index != column:
                factor = rows[index][column] / rows[column][column]
                rows[index] = [x - factor * y for x, y in zip(rows[index], rows[column])]
    return [rows[index][size] / rows[index][index] for index in range(size)]


def _loss(weights: list[float], data: list[tuple[list[float], float, int]]) -> float:
    total = 0.5 * RIDGE * sum(w * w for w in weights)
    for difference, won, count in data:
        chance = min(1 - 1e-12, max(1e-12, _logistic(sum(w * x for w, x in zip(weights, difference)))))
        total -= count * (won * math.log(chance) + (1.0 - won) * math.log(1.0 - chance))
    return total


def _newton(data: list[tuple[list[float], float, int]], size: int) -> list[float]:
    """The weights with the smallest loss, by Newton steps; a step that would raise the loss is halved."""
    weights = [0.0] * size
    for _ in range(100):
        slope = [RIDGE * w for w in weights]
        curve = [[RIDGE if i == j else 0.0 for j in range(size)] for i in range(size)]
        for difference, won, count in data:
            chance = _logistic(sum(w * x for w, x in zip(weights, difference)))
            for i in range(size):
                slope[i] += count * (chance - won) * difference[i]
                for j in range(size):
                    curve[i][j] += count * chance * (1.0 - chance) * difference[i] * difference[j]
        step = _solve(curve, slope)
        length, before = 1.0, _loss(weights, data)
        while length > 1e-6 and _loss([w - length * s for w, s in zip(weights, step)], data) > before:
            length /= 2.0
        weights = [w - length * s for w, s in zip(weights, step)]
        if max(abs(length * s) for s in step) < 1e-9:
            break
    return weights


def fit_weights(rows: Sequence[dict], inputs: dict[str, list[float]]) -> list[float]:
    """The weights of ``inputs`` (name to numbers) that fit the decided fights of ``rows``. Each input is divided by its usual size for the
    fit, so that the ridge term weighs every stat alike, and the weight is given back in the input's own unit."""
    wins = Counter((row["a"], row["b"], 1.0 if row["winner"] == row["a"] else 0.0) for row in rows if decided(row))
    if not wins:
        raise ValueError("no decided fight to fit")
    size = len(next(iter(inputs.values())))
    scales = []
    for i in range(size):
        total = sum(count * (inputs[a][i] - inputs[b][i]) ** 2 for (a, b, _), count in wins.items())
        scales.append(math.sqrt(total / sum(wins.values())) or 1.0)
    data = [([(inputs[a][i] - inputs[b][i]) / scales[i] for i in range(size)], won, count) for (a, b, won), count in wins.items()]
    return [w / s for w, s in zip(_newton(data, size), scales)]


def _scores(formula: str, weights: list[float], inputs: dict[str, list[float]]) -> tuple[list[float], dict[str, float]]:
    """(the weights as reported, the score of each body)."""
    totals = {name: sum(w * x for w, x in zip(weights, values)) for name, values in inputs.items()}
    if formula == "sum":
        return weights, totals
    unit = weights[_UNIT_INPUT[formula]]
    if unit <= 0:
        raise ValueError(f"{formula}: the weight the score is measured in is {unit}, not above 0")
    return [w / unit for w in weights], {name: math.exp(total / unit) for name, total in totals.items()}


def gap(first: float, second: float) -> float:
    """How far apart two scores are, as a share of the larger one."""
    larger = max(first, second)
    return 0.0 if larger <= 0 else min(1.0, (larger - min(first, second)) / larger)


def _gap_bin(size: float) -> str:
    return [name for name, from_size in GAP_BINS if size >= from_size][-1]


def wrong_winners(rows: Sequence[dict], scores: dict[str, float]) -> dict[str, dict]:
    """For each size of gap: the fights, and how many the lower score won (an exact tie of scores counts half)."""
    table = {name: {"fights": 0, "wrong": 0.0} for name, _ in GAP_BINS}
    for row in rows:
        loser = row["b"] if row["winner"] == row["a"] else row["a"]
        cell = table[_gap_bin(gap(scores[row["a"]], scores[row["b"]]))]
        cell["fights"] += 1
        if scores[row["winner"]] == scores[loser]:
            cell["wrong"] += 0.5
        elif scores[row["winner"]] < scores[loser]:
            cell["wrong"] += 1.0
    return table


def worst_misses(rows: Sequence[dict], scores: dict[str, float], count: int = 10) -> list[dict]:
    """The pairs whose winner the score had furthest behind, with the number of fights won that way."""
    misses: Counter = Counter()
    for row in rows:
        loser = row["b"] if row["winner"] == row["a"] else row["a"]
        if scores[row["winner"]] < scores[loser]:
            misses[(row["winner"], loser)] += 1
    ordered = sorted(misses.items(), key=lambda item: (-gap(scores[item[0][0]], scores[item[0][1]]), item[0]))
    return [{"winner": w, "loser": l, "gap": gap(scores[w], scores[l]), "fights": n} for (w, l), n in ordered[:count]]


def circles(rows: Sequence[dict]) -> list[tuple[str, str, str]]:
    """Triples where the first mostly beats the second, the second the third and the third the first."""
    wins = Counter((row["winner"], row["b"] if row["winner"] == row["a"] else row["a"]) for row in rows if decided(row))
    beats = {pair for pair, count in wins.items() if count > wins[(pair[1], pair[0])]}
    names = sorted({name for pair in beats for name in pair})
    found = []
    for a, b, c in combinations(names, 3):
        for x, y, z in ((a, b, c), (a, c, b)):
            if (x, y) in beats and (y, z) in beats and (z, x) in beats:
                found.append((x, y, z))
    return found


def fit(rows: Sequence[dict], sheets: Sequence[dict]) -> dict:
    """The whole result: the three scores fitted without the kept-aside bodies and checked on the fights that hold one."""
    kept = kept_aside(sheets)
    seen = [row for row in rows if decided(row)]
    training = [row for row in seen if row["a"] not in kept and row["b"] not in kept]
    unseen = [row for row in seen if row["a"] in kept or row["b"] in kept]
    result: dict[str, Any] = {"fights": len(rows), "no_winner": len(rows) - len(seen), "fitted_on": len(training), "checked_on": len(unseen),
              "kept_aside": sorted(kept), "marked": sum(1 for row in rows if row.get("marks")), "formulas": {},
              "circles": circles(rows), "sheets": list(sheets)}
    for formula, make in FORMULAS.items():
        inputs = {body["name"]: make(body) for body in sheets}
        weights, scores = _scores(formula, fit_weights(training, inputs), inputs)
        result["formulas"][formula] = {"weights": weights, "scores": scores, "rank": sorted(scores, key=lambda n: (-scores[n], n)),
                                       "wrong": wrong_winners(unseen, scores), "worst": worst_misses(unseen, scores)}
    return result
