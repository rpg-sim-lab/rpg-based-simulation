"""The fit on made-up fights: known weights come back, kept-aside bodies stay out, a fight at the limit is no win."""
import math
import random
from pathlib import Path

import pytest
import yaml

from tools.rpg_measure.power_score import fit as fit_module
from tools.rpg_measure.power_score.fit import (
    STATS,
    circles,
    decided,
    fit,
    fit_weights,
    gap,
    kept_aside,
    wrong_winners,
)
from tools.rpg_measure.power_score.page import page, read_lines

pytestmark = [pytest.mark.domain("tooling"), pytest.mark.level("unit")]

TRUE_WEIGHTS = (3.0, 4.0, 1.0, 2.0, 2.0)


def _sheets() -> list[dict]:
    rng = random.Random(7)
    sheets = []
    for index in range(30):
        stats = {"health": rng.randint(40, 300), "attack": rng.uniform(8, 30), "defence": rng.uniform(0, 10),
                 "quickness": rng.uniform(9, 18), "graze": rng.uniform(0.0, 0.35)}
        sheets.append({"name": f"b{index}", **stats, "reach": 1, "stamina": 100.0, "true_power": stats["attack"] + 0.1 * stats["health"]})
    return sheets


def _inputs(body: dict) -> list[float]:
    return [math.log(body["health"]), math.log(body["attack"]), math.log(1 + body["defence"]), math.log(body["quickness"]),
            -math.log(1 - body["graze"])]


def _strength(body: dict) -> float:
    return sum(w * x for w, x in zip(TRUE_WEIGHTS, _inputs(body)))


def _rows(sheets: list[dict], fights: int = 400) -> list[dict]:
    rng = random.Random(11)
    rows = []
    for i, a in enumerate(sheets):
        for b in sheets[i + 1:]:
            chance = 1 / (1 + math.exp(_strength(b) - _strength(a)))
            for _ in range(fights):
                winner = a["name"] if rng.random() < chance else b["name"]
                rows.append({"a": a["name"], "b": b["name"], "winner": winner, "marks": []})
    return rows


def test_the_fit_finds_known_weights_again() -> None:
    """Fights drawn from known weights give those weights back."""
    sheets = _sheets()

    weights = fit_weights(_rows(sheets), {body["name"]: _inputs(body) for body in sheets})

    for stat, found, true in zip(STATS, weights, TRUE_WEIGHTS):
        assert found == pytest.approx(true, rel=0.1), stat


def test_the_kept_aside_bodies_are_not_in_the_fit() -> None:
    """Turning every result with a kept-aside body moves no weight."""
    sheets = _sheets()
    kept = kept_aside(sheets)
    rows = _rows(sheets, fights=4)
    turned = [{**row, "winner": row["b"] if row["winner"] == row["a"] else row["a"]} if {row["a"], row["b"]} & kept else row for row in rows]

    assert sorted(kept) == sorted(f"b{i}" for i in (4, 9, 14, 19, 24, 29))
    result = fit(rows, sheets)
    assert fit(turned, sheets)["formulas"]["product"]["weights"] == result["formulas"]["product"]["weights"]
    unseen = sum(1 for row in rows if {row["a"], row["b"]} & kept)
    assert (result["fitted_on"], result["checked_on"]) == (len(rows) - unseen, unseen)
    for formula in ("product", "sum", "true_power"):
        assert sum(cell["fights"] for cell in result["formulas"][formula]["wrong"].values()) == unseen, formula
        assert all({miss["winner"], miss["loser"]} & kept for miss in result["formulas"][formula]["worst"]), formula


def test_a_fight_at_the_limit_is_not_a_win() -> None:
    """It is counted and left out of the fit."""
    sheets = _sheets()
    rows = _rows(sheets, fights=4)
    limit = [{"a": "b0", "b": "b1", "winner": "limit", "marks": []}] * 50

    with_limit, without = fit(rows + limit, sheets), fit(rows, sheets)

    assert not decided(limit[0])
    assert with_limit["no_winner"] == 50
    assert with_limit["formulas"]["product"]["weights"] == without["formulas"]["product"]["weights"]


def test_sides_swapped_give_the_same_winner_count() -> None:
    """Which body is written first does not change the count of wrong winners."""
    rows = [{"a": "x", "b": "y", "winner": "x"}, {"a": "x", "b": "y", "winner": "y"}, {"a": "x", "b": "y", "winner": "x"}]
    swapped = [{"a": row["b"], "b": row["a"], "winner": row["winner"]} for row in rows]
    scores = {"x": 100.0, "y": 50.0}

    assert wrong_winners(rows, scores) == wrong_winners(swapped, scores)
    assert wrong_winners(rows, scores)["over 20%"] == {"fights": 3, "wrong": 1.0}
    assert gap(100.0, 50.0) == gap(50.0, 100.0) == 0.5


def test_each_gap_has_its_own_count_and_a_tie_is_half_wrong() -> None:
    """Fights sorted by how far apart the two scores are."""
    scores = {"x": 100.0, "same": 100.0, "near": 97.0, "middle": 90.0}
    rows = [{"a": "x", "b": "same", "winner": "x"}, {"a": "x", "b": "near", "winner": "near"}, {"a": "x", "b": "middle", "winner": "middle"}]

    assert wrong_winners(rows, scores) == {"under 5%": {"fights": 2, "wrong": 1.5}, "5 to 20%": {"fights": 1, "wrong": 1.0},
                                           "over 20%": {"fights": 0, "wrong": 0.0}}


def test_a_circle_is_found_and_a_straight_order_is_none() -> None:
    """Three bodies that beat each other in a round are named once."""
    round_trip = [{"a": "x", "b": "y", "winner": "x"}, {"a": "y", "b": "z", "winner": "y"}, {"a": "x", "b": "z", "winner": "z"}]
    straight = round_trip[:2] + [{"a": "x", "b": "z", "winner": "x"}]

    assert circles(round_trip) == [("x", "y", "z")]
    assert circles(straight) == []


def test_twice_the_attack_is_twice_the_score() -> None:
    """The reported scores are measured in attack, and still say how strong the bodies the fights were drawn from are."""
    sheets = _sheets()
    product = fit(_rows(sheets), sheets)["formulas"]["product"]
    scores = product["scores"]
    by_name = {body["name"]: body for body in sheets}
    a, b = max(scores, key=scores.__getitem__), min(scores, key=scores.__getitem__)

    fitted_difference = math.log(scores[b] / scores[a]) * TRUE_WEIGHTS[STATS.index("attack")]

    assert product["weights"][STATS.index("attack")] == 1.0
    assert fitted_difference == pytest.approx(_strength(by_name[b]) - _strength(by_name[a]), rel=0.1)


def test_printed_lines_read_back_into_a_page() -> None:
    """The lines the parts print are what the page is made from."""
    lines = ['FIGHT {"a": "x", "b": "y", "winner": "x"}', 'SHEET {"name": "x"}', 'SHEET {"name": "x"}', "noise"]
    rows, sheets = read_lines(lines)
    full = _sheets()

    assert (rows, sheets) == ([{"a": "x", "b": "y", "winner": "x"}], [{"name": "x"}])
    text = page(fit(_rows(full, fights=2), full))
    assert "## Wrong winners" in text and "| all | " in text


def test_the_kept_result_names_the_stats_of_the_formula() -> None:
    """The kept weights belong to today's formula, and give a level-1 human its 100."""
    kept = yaml.safe_load((Path(fit_module.__file__).parent / "first_test_result.yaml").read_text(encoding="utf-8"))
    human = {"health": 100, "attack": 10.0, "defence": 0.0, "quickness": 10.0, "graze": 0.05}

    assert tuple(kept["weights"]) == STATS and kept["weights"]["attack"] == 1.0
    raw = math.exp(sum(w * x for w, x in zip(kept["weights"].values(), _inputs(human))))
    assert 100 * raw / kept["human_level_1"] == pytest.approx(kept["scores"]["human-1"], abs=0.5)
